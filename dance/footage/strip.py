#!/usr/bin/env python3
"""The rehearsal film as a practice video on the song's clock: the room held still, the dancers framed, mirrored; as stick figures, or as it is.

    python3 dance/footage/strip.py DANCE [--film] [--from 5:1] [--to 7:1]        -> DANCE/Stick figures, TITLE.mp4 (or Footage, TITLE.mp4)

Run sync.py, pose.py, stabilise.py and people.py first.  The film is laid on the SONG, sped up to it, so that the video's sound is the
good recording at its own speed; every output frame shows the film frame whose own time is nearest.
Camera ([[framing]] in film.toml): inside one framing the scale never changes, and is set by the space the people in it need over the
whole stretch; the middle follows them smoothly; changes between framings take 0.8 s.  A framing without everybody dims the rest of the
strip and does not zoom in: a wide strip that shows one person's feet is too wide for that.
Stick figures: only the people named in [seeds] who are not [crew], so nobody needs covering.  Joints are averaged over five frames and a
gap up to a second is crossed in a straight line, faint after the first few frames; a joint that is hidden is drawn faint, not left out.
Own left cyan, own right orange.  In the mirrored picture a figure's right arm is on the right of the screen, where the viewer's is.  Turned
sideways, the nearer side's limbs go over the body and the others under it.  Eyes show which way they face: two, one, none.
--film: the film itself, with [cover]'s person under a patch (cover.py).  Sheets of whole strips go to work/film/review_*.jpg either way: the
figures over the real picture, or the patched picture, once a second.  Look at them all."""
import argparse, pickle, subprocess
import cv2, numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from film import SURE, Film, Reader, run, sheet, warp
import cover
from late_audio import mp4out
from draw import DARK, LEFT, PANEL, RIGHT, WHITE, font, mix
from PIL import Image, ImageDraw
from table import ease

FPS, TRANS, DIM, EDGE, FADE = 30, .8, .22, 40, .6
SMOOTH, GLIDE, FAINT_AFTER = 2, 30, 5                    # film frames
FAINT = .28
TORSO, HEAD = (120, 118, 132), (215, 212, 224)
BONES = [(6, 8, RIGHT), (8, 10, RIGHT), (12, 14, RIGHT), (14, 16, RIGHT), (5, 7, LEFT), (7, 9, LEFT), (11, 13, LEFT), (13, 15, LEFT)]


def dancers(F):
    return [w for w in F.conf['seeds'] if w not in F.conf.get('crew', {}).get('who', [])]


def poses(F, P, stab, names):
    """{name: {film frame: (17 x 3 joints, crossed a gap?)}}"""
    N, out = F.people(), {}
    for w in names:
        raw = {m: P[m]['kp'][j].astype(float) for m, j in enumerate(N[w]) if j is not None and (P[m]['kp'][j][5:, 2] > SURE).sum() >= 4}
        sm = {}
        for m in raw:
            q = np.stack([raw[k] for k in range(m - SMOOTH, m + SMOOTH + 1) if k in raw])
            g = np.clip(q[:, :, 2], 1e-3, None)
            sm[m] = np.column_stack([(q[:, :, :2] * g[..., None]).sum(0) / g.sum(0)[:, None], raw[m][:, 2]])
        res, ms = {m: (v, False) for m, v in sm.items()}, sorted(sm)
        for a, b in zip(ms, ms[1:]):
            if 1 < b - a <= GLIDE + 1:
                A, B = warp(stab[a], sm[a]), warp(stab[b], sm[b])               # in the room, not in the shaking picture
                for m in range(a + 1, b):
                    u = (m - a) / (b - a)
                    q = np.linalg.inv(np.vstack([stab[m], [0, 0, 1]]))[:2]
                    res[m] = (np.column_stack([warp(q, (1 - u) * A + u * B), np.minimum(sm[a][:, 2], sm[b][:, 2]) * (b - a - 1 <= FAINT_AFTER)]), True)
        out[w] = res
    return out


def spring(x, omega=2 * np.pi / .5):
    """a critically damped follower"""
    y, v, out = x[0].copy(), np.zeros_like(x[0]), []
    for q in x:
        v = v + (omega * omega * (q - y) - 2 * omega * v) / FPS
        y = y + v / FPS
        out.append(y.copy())
    return np.array(out)


def plan(F, P, stab, t0, t1):
    """per output frame: song time, film frame, camera (scale, middle x, y, window width)"""
    d, N = F.dance, F.people()
    W, H = F.conf['strip']['size']
    sp, off = F.sync()
    pts = F.pts()
    t0, t1 = max(t0, (0 - off) * sp), min(t1, (pts[-1] - off) * sp)             # where the film has anything
    n = int((t1 - t0) * FPS)
    t = t0 + np.arange(n) / FPS
    m = F.nearest(F.to_film(t))
    box = {}
    for w in dancers(F):
        b = np.full((len(P), 4), np.nan)
        for k, j in enumerate(N[w]):
            if j is not None:
                x = P[k]['xyxy'][j]
                q = warp(stab[k], [[x[0], x[1]], [x[2], x[1]], [x[0], x[3]], [x[2], x[3]]])
                b[k] = [*q.min(0), *q.max(0)]
        for i in range(4):
            ok = ~np.isnan(b[:, i])
            ok[ok] &= np.abs(b[ok, i] - median_filter(b[ok, i], 15, mode='nearest')) < .4 * np.nanmedian(b[:, 3] - b[:, 1])
            b[:, i] = gaussian_filter1d(np.interp(pts, pts[ok], b[ok, i]), .15 * FPS)
        box[w] = b
    seg = [(d.at(*map(float, q['from'].split(':'))), q['who']) for q in F.conf['framing']]
    a = [-1e9 if i == 0 else s[0] for i, s in enumerate(seg)]
    cam = np.zeros((n, 4))
    for i, (_, who) in enumerate(seg):
        sel = np.nonzero((t >= a[i]) & (t < (a[i + 1] if i + 1 < len(a) else 1e9)))[0]
        if not len(sel):
            continue
        b = np.array([box[w][m[sel]] for w in who])
        lo, hi = b[..., :2].min(0), b[..., 2:].max(0)
        need, tall = np.percentile(hi - lo, 95, 0), np.median(b[..., 3] - b[..., 1])
        all_ = set(who) == set(dancers(F))
        s = H / (1.12 * need[1])
        if all_:
            s = min(s, W / (need[0] + .4 * tall))
        win = W if all_ else min(W, (need[0] + .5 * tall) * s)
        c = (lo + hi) / 2
        c = spring(c) if len(who) == 1 else np.column_stack([gaussian_filter1d(c[:, k], 1.2 * FPS, mode='nearest') for k in (0, 1)])
        cam[sel] = np.column_stack([np.full(len(sel), s), c, np.full(len(sel), win)])
        if i and sel[0]:
            z = sel[(t[sel] - a[i]) < TRANS]
            u = ease((t[z] - a[i]) / TRANS)[:, None]
            cam[z] = cam[sel[0] - 1] * (1 - u) + cam[z] * u
    return dict(t=t, m=m, cam=cam, seg=[(x, w) for x, (_, w) in zip(a, seg)], size=(W, H), mirrored=F.conf['strip'].get('mirrored', True))


def affine(pl, stab, k):
    """film px -> strip px"""
    (W, H), (s, cx, cy, _) = pl['size'], pl['cam'][k]
    A = (np.array([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy], [0, 0, 1]]) @ np.vstack([stab[pl['m'][k]], [0, 0, 1]]))[:2]
    return np.array([[-A[0, 0], -A[0, 1], W - 1 - A[0, 2]], A[1]]) if pl['mirrored'] else A


def picture(im, pl, stab, k):
    W, H = pl['size']
    o = cv2.warpAffine(im, affine(pl, stab, k), (W, H), flags=cv2.INTER_LINEAR, borderValue=DARK[::-1])
    return dim(o, pl, k)


def dim(o, pl, k):
    W, win = pl['size'][0], pl['cam'][k][3]
    if win < W - 1:
        f = 1 - (1 - DIM) * np.clip((np.abs(np.arange(W) - W / 2) - win / 2) / EDGE, 0, 1)
        o = (o * f[None, :, None] + np.array(DARK[::-1], np.float32) * (1 - f[None, :, None])).astype(np.uint8)
    return o


def figures(im, figs, mirrored):
    """figs: (name, 17 x 2 strip px, confidence); drawn into im (BGR), the ones further away first"""
    H = im.shape[0]
    P16 = lambda p: tuple(int(v) for v in np.round(p * 16))
    for name, p, c in sorted(figs, key=lambda f: f[1][[11, 12, 15, 16], 1].max()):
        ok = c > SURE
        sh, hp = p[[5, 6]].mean(0), p[[11, 12]].mean(0)
        tall = max(float(np.hypot(*(sh - hp))), 20)
        th = max(4, round(.12 * tall))
        ears, face = [j for j in (3, 4) if ok[j]], [j for j in range(5) if ok[j]]
        hc = p[ears or face].mean(0) if face else sh + [0, -.45 * tall]         # the head sits on the ears' middle, so the eyes are off-centre when it turns
        r = max(8, round(.26 * tall))
        eyes, near = [j for j in (0, 1, 2) if ok[j]], None
        if ears and eyes and abs(dx := p[eyes, 0].mean() - hc[0]) > .25 * r:    # turned sideways: which side is to the camera
            near = RIGHT if (dx < 0) == mirrored else LEFT

        def limbs(cols):
            for a, b, col in sorted((q for q in BONES if q[2] in cols), key=lambda q: q[0] < 11):          # legs, then arms
                col = mix(col, 1.0 if ok[a] and ok[b] else FAINT)[::-1]
                cv2.line(im, P16(p[a]), P16(p[b]), col, th, cv2.LINE_AA, 4)
                for j in (a, b):
                    cv2.circle(im, P16(p[j]), th // 2 * 16, col, -1, cv2.LINE_AA, 4)
        body = mix(TORSO, 1.0 if ok[[5, 6, 11, 12]].all() else FAINT)[::-1]
        limbs([LEFT if near == RIGHT else RIGHT] if near else [])
        cv2.fillPoly(im, [np.round(p[[5, 6, 12, 11]] * 16).astype(np.int32)], body, cv2.LINE_AA, 4)
        limbs([near] if near else [LEFT, RIGHT])
        cv2.line(im, P16(hc), P16(sh), body, th, cv2.LINE_AA, 4)
        cv2.circle(im, P16(hc), r * 16, mix(HEAD, 1.0 if face else FAINT)[::-1], -1, cv2.LINE_AA, 4)
        for j in (1, 2):
            if ok[j]:
                cv2.circle(im, P16(hc + np.clip(1.4 * (p[j] - hc), -.72 * r, .72 * r)), max(3, r // 6) * 16, (60, 60, 70), -1, cv2.LINE_AA, 4)
    pil = Image.fromarray(im[:, :, ::-1])
    d = ImageDraw.Draw(pil)
    for name, p, c in figs:
        y = p[[15, 16], 1].max() + 12
        d.text((p[[5, 6, 11, 12], 0].mean() - d.textlength(name, font=font(26)) / 2, min(H - 32, y)), name, font=font(26), fill=(190, 188, 202))
    im[:] = np.asarray(pil)[:, :, ::-1]


def label(im, F, stick):
    pil = Image.fromarray(im[:, :, ::-1])
    d = ImageDraw.Draw(pil)
    W, q = im.shape[1], F.conf['strip'].get('note', '')
    d.text((W - 20 - d.textlength(q, font=font(26)), 8), q, font=font(26), fill=WHITE, stroke_width=3, stroke_fill=PANEL)
    if stick:
        x = W - 20 - d.textlength('left   right', font=font(26))
        d.text((x, 40), 'left', font=font(26), fill=LEFT)
        d.text((W - 20 - d.textlength('right', font=font(26)), 40), 'right', font=font(26), fill=RIGHT)
    return np.array(pil)[:, :, ::-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dance'); ap.add_argument('--film', action='store_true'); ap.add_argument('--from', dest='a', metavar='BAR:BEAT'); ap.add_argument('--to', dest='b', metavar='BAR:BEAT')
    a = ap.parse_args()
    F = Film(a.dance)
    d, P, stab = F.dance, F.pose(), F.stab()
    at = lambda q, other: d.at(*map(float, q.split(':'))) if q else other
    pl = plan(F, P, stab, at(a.a, d.t0), at(a.b, d.t1))
    W, H = pl['size']
    n = len(pl['t'])
    if a.film and 'cover' in F.conf:
        pl['box'], pl['front'], pl['colour'], pl['sure'] = cover.plan(F, P, stab)
    out = d.dir / f"{'Footage' if a.film else 'Stick figures'}, {d.title}.mp4"
    pickle.dump(pl, open(F.work / f"plan {'film' if a.film else 'stick'}.pkl", 'wb'))
    fig = poses(F, P, stab, dancers(F))
    lead = max(0.0, -pl['t'][0])
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-ss', f"{max(pl['t'][0], 0):.4f}", '-i', str(d.sound),
                          '-map', '0:v', '-map', '1:a', '-af', f'aresample=48000,adelay={round(lead * 48000)}S:all=1,apad', '-t', f'{n / FPS:.4f}', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', *mp4out.FRAG, str(out)], stdin=subprocess.PIPE)
    rd, cells, last, jumps = Reader(F.path), [], {}, []
    for k in range(n):
        m = int(pl['m'][k])
        figs = [(w, warp(affine(pl, stab, k), fig[w][m][0]), fig[w][m][0][:, 2]) for w in fig if m in fig[w]]
        for w, q, c in figs:                                                    # a limb that changes its length at once: a wrong joint or a wrong name
            L = np.array([np.hypot(*(q[x] - q[y])) for x, y, _ in BONES]) / max(np.hypot(*(q[[5, 6]].mean(0) - q[[11, 12]].mean(0))), 20)
            if w in last and last[w][0] == k - 1 and (np.abs(L - last[w][1]) > .35).any():
                jumps.append(f"{w} {d.label(pl['t'][k])}")
            last[w] = (k, L)
        review = k % FPS == FPS // 2
        real = None
        if a.film or review:
            im = rd(m)
            if 'box' in pl and pl['box'][m] is not None:
                im = cover.patch(im, pl['box'][m], pl['front'][m], pl['colour'])
            real = picture(im, pl, stab, k)
        if a.film:
            o = real
        else:
            o = np.full((H, W, 3), DARK[::-1], np.uint8)
            figures(o, figs, pl['mirrored'])
            o = dim(o, pl, k)
        fade = np.clip((n - k) / (FADE * FPS), 0, 1)
        if fade < 1:
            o = (o * fade + np.array(DARK[::-1]) * (1 - fade)).astype(np.uint8)
        p.stdin.write(label(o, F, not a.film).tobytes())
        if review:
            q = real.copy()
            if not a.film:
                figures(q, figs, pl['mirrored'])
            q = cv2.resize(q, (960, 960 * H // W), interpolation=cv2.INTER_AREA)
            cv2.putText(q, f"{d.label(pl['t'][k])}   {k / FPS:.1f} s", (8, 26), 0, .8, (0, 0, 255), 2)
            cells.append(q)
    p.stdin.close()
    if p.wait():
        return 1
    mp4out.finalize(str(out))
    for i in range(0, len(cells), 12):
        sheet(cells[i:i + 12], 2, F.work / f"review_{'film' if a.film else 'stick'}_{i // 12}.jpg")
    lost = {w: [k for k in range(n) if int(pl['m'][k]) not in fig[w]] for w in fig}
    print(f"wrote {out.name}: {n} frames, song {pl['t'][0]:.2f} to {pl['t'][-1]:.2f} s; limbs that jump: {len(jumps)} {sorted(set(jumps))[:8]}; "
          'not in the picture: ' + (', '.join(f"{w} {len(v)} frames from {d.label(pl['t'][v[0]])}" for w, v in lost.items() if v) or 'nobody'))
    if 'box' in pl:
        bare = [k for k in range(n) if pl['box'][pl['m'][k]] is None]
        print(f"the patch is there in {n - len(bare)} of {n} frames" + (f", not in {len(bare)}, such as " + ', '.join(d.label(pl['t'][k]) for k in bare[::max(1, len(bare) // 5)]) + ': look whether they are in those' if bare else ''))
    return 0


if __name__ == '__main__':
    run(main)
