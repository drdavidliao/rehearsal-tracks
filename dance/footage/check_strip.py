#!/usr/bin/env python3
"""Reads strip.py's video back.

    python3 dance/footage/check_strip.py DANCE [--film]

Both: length and sound; no change of scale outside the planned ones; everybody a framing is for is inside its lit part.
Stick figures: at sampled moments, on every forearm and shin whose two ends the film clearly shows, the pixel in the middle has the colour of
that side (the joints come straight from pose.pkl and the names, not from strip.py's smoothed ones).  Frames must also fit their own
moment better than the film two frames earlier or later, which catches a wrong clock.
--film: the picture is the film frame that belongs there, better than its neighbours; and wherever somebody's shirt is surely that of [cover]'s
person, their box is flat patch, apart from the dancers in front of them.  That test is this script's own, not cover.py's linking."""
import argparse, pickle
import cv2, numpy as np
import cover, late_audio, strip
from film import SURE, Film, Reader, run, warp

bad = 0


def say(ok, s):
    global bad
    bad += not ok
    print('ok  ' if ok else 'BAD ', s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dance'); ap.add_argument('--film', action='store_true')
    a = ap.parse_args()
    F = Film(a.dance)
    d, P, N, stab, pts = F.dance, F.pose(), F.people(), F.stab(), F.pts()
    pl = pickle.load(open(F.need(f"plan {'film' if a.film else 'stick'}.pkl", 'strip.py'), 'rb'))
    W, H = pl['size']
    out = d.dir / f"{'Footage' if a.film else 'Stick figures'}, {d.title}.mp4"
    n, cap = len(pl['t']), cv2.VideoCapture(str(out))
    say(int(cap.get(7)) == n, f'{int(cap.get(7))} frames, {n} wanted')
    sp, off = F.sync()
    t = pl['t'][0] + np.arange(n) / strip.FPS
    e = np.abs(pts[pl['m']] - (t / sp + off))
    say(e.max() <= .5 * np.diff(pts).max() + 1e-6, f'every frame shows the film at its own moment: at most {1000 * e.max():.0f} ms off')
    step = np.abs(np.diff(pl['cam'][:, 0])) / pl['cam'][1:, 0]
    zoom = np.any([(t[1:] >= x - .05) & (t[1:] <= x + strip.TRANS + .05) for x, _ in pl['seg']], 0)
    say((step[~zoom] < 1e-6).all(), 'the scale changes only where the framing does')
    miss, seen = [], 0
    for k in range(0, n, 5):
        x0, who = [q for q in pl['seg'] if q[0] <= t[k] + 1e-6][-1]
        if t[k] < x0 + strip.TRANS:
            continue
        m, win = int(pl['m'][k]), pl['cam'][k][3]
        for w in who:
            if N[w][m] is not None:
                q = warp(strip.affine(pl, stab, k), P[m]['xyxy'][N[w][m]].reshape(2, 2))
                lo, hi = q.min(0), q.max(0)
                area = np.clip(np.minimum(hi, [min(W, W / 2 + win / 2), H]) - np.maximum(lo, [max(0, W / 2 - win / 2), 0]), 0, None).prod() / (hi - lo).prod()
                seen += 1
                miss += [f'{w} {d.label(t[k])}'] if area < .85 else []
    say(len(miss) <= .02 * seen, f'inside the lit part: {seen - len(miss)} of {seen} {sorted(set(miss))[:6]}')
    rd, hit, best, flat, score = Reader(F.path), [0, 0], [], [], {q: 0 for q in (-2, 0, 2)}
    names = strip.dancers(F)
    for k in range(n):
        ok, im = cap.read()
        if not ok:
            say(False, f'frame {k} does not decode')
            break
        m = int(pl['m'][k])
        if k % 3 or k > n - strip.FADE * strip.FPS - 1:
            continue
        A = strip.affine(pl, stab, k)
        if not a.film:
            boxes = {w: warp(A, P[m]['xyxy'][N[w][m]].reshape(2, 2)) for w in names if N[w][m] is not None}
            for w in boxes:
                for q in score:
                    z = m + q
                    if not 0 <= z < len(P) or N[w][z] is None:
                        continue
                    kp = P[z]['kp'][N[w][z]]
                    j = warp((np.vstack([A, [0, 0, 1]]) @ np.linalg.inv(np.vstack([stab[m], [0, 0, 1]])) @ np.vstack([stab[z], [0, 0, 1]]))[:2], kp)
                    for x, y, col in strip.BONES:
                        c = (j[x] + j[y]) / 2
                        if x not in (7, 8, 13, 14) or min(kp[[x, y], 2]) < .6 or abs(c[0] - W / 2) > pl['cam'][k][3] / 2 or not (4 < c[0] < W - 5 and 4 < c[1] < H - 40):
                            continue
                        if any(b[:, 0].min() < c[0] < b[:, 0].max() for v, b in boxes.items() if v != w):
                            continue                                            # another figure may lie over it
                        got = (np.abs(im[int(c[1]) - 3:int(c[1]) + 4, int(c[0]) - 3:int(c[0]) + 4, ::-1].reshape(-1, 3).astype(int) - col).sum(1) < 90).mean() > .3
                        score[q] += int(got)
                        if q == 0:
                            hit[0] += int(got); hit[1] += 1
        else:
            if k % 15 == 0:
                err = {}
                for z in range(max(m - 2, 0), min(m + 3, len(P))):
                    g = warp_frame(rd, z, A, (W, H))
                    c = slice(int(W / 2 - min(W, pl['cam'][k][3]) / 2) + 60, int(W / 2 + min(W, pl['cam'][k][3]) / 2) - 60)
                    err[z] = np.abs(g[80:, c].astype(float) - im[80:, c])
                    err[z] = np.minimum(err[z], 60).mean()
                best.append(min(err, key=err.get) - m)
            if 'sure' in pl and pl['sure'][m] is not None:
                q = warp(A, pl['sure'][m].reshape(2, 2))
                lo, hi = q.min(0), q.max(0)
                x0, y0 = np.clip(lo + .15 * (hi - lo), 0, [W, H]).astype(int)
                x1, y1 = np.clip(hi - .15 * (hi - lo), 0, [W, H]).astype(int)
                keep = np.zeros((H, W), bool)
                keep[max(y0, 70):y1, x0:x1] = True
                keep[:, np.abs(np.arange(W) - W / 2) > pl['cam'][k][3] / 2 - 4] = False
                for _, _, b in pl['front'][m]:
                    v = warp(A, b.reshape(2, 2))
                    (u0, v0), (u1, v1) = np.clip(v.min(0), 0, None).astype(int), np.clip(v.max(0), 0, None).astype(int)
                    keep[v0:v1, u0:u1] = False
                if keep.sum() > 200:
                    flat.append(((np.abs(im[keep].astype(int) - pl['colour'].astype(int)).max(1) < 28).mean(), d.label(t[k])))
    if not a.film:
        say(hit[1] > 50 and hit[0] > .93 * hit[1], f'forearms and shins in the right colour where the film shows them: {hit[0]} of {hit[1]}')
        say(score[0] >= max(score.values()), f'the figures fit their own moment best: hits for the film two frames early, on time, late {list(score.values())}')
    else:
        say(best and np.mean([q == 0 for q in best]) > .95, f'the right film frame: {sum(q == 0 for q in best)} of {len(best)} looked at')
        if 'sure' in pl:
            low = [q for q in flat if q[0] < .9]
            say(flat and not low, f"{F.conf['cover']['who']} is under the patch in {len(flat) - len(low)} of {len(flat)} frames looked at {low[:5]}")
    i = [late_audio.lag(late_audio.pcm(d.sound, max(t[0], 0) + q, 3), late_audio.pcm(out, max(0, -t[0]) + q, 3)) for q in (2, n / strip.FPS / 2, n / strip.FPS - 8)]
    say(max(abs(q) for q in i) < 3, f'the sound is the song on its own clock: {np.round(i, 1).tolist()} ms')
    print('problems:', bad)
    return bad > 0


def warp_frame(rd, z, A, size):
    if not hasattr(rd, 'keep'):
        rd.keep = {}
    if z not in rd.keep:
        rd.keep[z] = rd(z).copy()
        for q in [q for q in rd.keep if q < z - 6]:
            del rd.keep[q]
    return cv2.warpAffine(rd.keep[z], A, size, flags=cv2.INTER_LINEAR)


if __name__ == '__main__':
    run(main)
