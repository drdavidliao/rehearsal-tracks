#!/usr/bin/env python3
"""Where a scanned score puts its music: pages, systems, staves, barlines, note columns, lyric baselines -> layout.json.

    python3 engrave/measure.py "song folder/player map.json" --pdf scan.pdf -o layout.json [--pages 1-19] [--dpi 300] [--show DIR]

The player map (make_map_scan.py) says which bars are on which system and where the sung heads are; this script straightens
each page, finds every five-line staff in each system, and puts the numbers in one frame for the whole song: every system
runs from the same left edge to the same right edge, as on the publisher's page, whatever the scanner did.
All numbers are PDF points from the page's top left. engrave.py reads the file.
--show writes each page with what was found drawn on it."""
import argparse, json, os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import affine_transform, maximum_filter1d, uniform_filter1d


def page_image(pdf, n, dpi):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['pdftoppm', '-r', str(dpi), '-gray', '-cropbox', '-f', str(n), '-l', str(n), pdf, t + '/p'], check=True)
        return np.asarray(Image.open(os.path.join(t, os.listdir(t)[0])).convert('L')).astype(np.float32)


def rotate(a, deg, order=1):
    """the page turned about its centre (deg may be [degrees, shear]: uprights that lean are set straight too, x moved per y); returns the image and the point map (x, y) -> (x, y)"""
    deg, sh = deg if isinstance(deg, (list, tuple)) else (deg, 0); t = np.radians(deg); c, s = np.cos(t), np.sin(t)
    cy, cx = (a.shape[0] - 1) / 2, (a.shape[1] - 1) / 2
    M = np.array([[c, s], [-s, c]]) @ np.array([[1, 0], [sh, 1]])                      # output (y, x) -> input (y, x)
    off = np.array([cy, cx]) - M @ np.array([cy, cx])
    Mi = np.linalg.inv(M)

    def fwd(x, y):
        v = Mi @ (np.array([y, x]) - off)
        return float(v[1]), float(v[0])
    return (a if deg == 0 and not sh else affine_transform(a, M, off, order=order, cval=255)), fwd


def skew(ink, spans):
    """the turn (degrees) that makes staff lines level: sharpest row profile over the systems"""
    best, small = (None, -1), uniform_filter1d(ink, 5, axis=0)[::2, ::2]               # softened: a sharp pixel edge would win at 0
    for step, width in ((0.1, 2.0), (0.02, 0.1)):
        c0 = best[0] or 0.0
        for d in np.arange(c0 - width, c0 + width + 1e-6, step):
            r = affine(small, d)
            p = np.diff(r.sum(1))
            v = float((p ** 2).sum())
            if v > best[1]: best = (float(d), v)
    return best[0]


def lean(ink):
    """how far uprights (stems, barlines) lean, in x per y: the shear that makes the column profile sharpest"""
    run = ink.copy()
    for d in (1, 2, 4, 8): run[:-d] = np.minimum(run[:-d], run[d:])                # ink with 15 more rows of it below
    ys, xs = np.nonzero(run > 0); n = ink.shape[1] + 400; cy = ink.shape[0] / 2
    f = lambda sh: float((np.bincount(np.round(xs - sh * (ys - cy)).astype(int).clip(-200, n - 201) + 200, minlength=n).astype(float) ** 2).sum())
    b = max(np.arange(-.02, .0201, .001), key=f); return float(max(np.arange(b - .001, b + .0011, .0002), key=f))


def affine(a, deg):
    t = np.tan(np.radians(deg))
    xs = np.arange(0, a.shape[1], 8)                     # a shear is enough to score the angle
    out = np.zeros((a.shape[0], len(xs)), np.float32)
    for i, x in enumerate(xs):
        v = -(x - a.shape[1] / 2) * t; n = int(np.floor(v)); f = v - n; out[:, i] = (1 - f) * np.roll(a[:, x], n) + f * np.roll(a[:, x], n + 1)      # the same way round as rotate()
    return out


def staves(ink, x0, x1, y0, y1, sp_guess=None, bowed=False):
    """five-line staves between rows y0 and y1: [(top line, bottom line)], rows as floats, and the staff space.
    The strip is cut in slices so a bowed page still gives sharp lines; a staff's lines are the slices' median."""
    y0, y1 = max(0, int(y0)), min(ink.shape[0] - 1, int(y1))
    cols = np.linspace(x0, x1, 17).astype(int)
    prof = np.stack([ink[y0:y1, a:b].mean(1) for a, b in zip(cols[:-1], cols[1:])])
    sps = [sp_guess] if sp_guess else np.arange(10, 32, 0.25)
    whole = np.percentile(maximum_filter1d(prof, 5, axis=1) if bowed else prof, 30, axis=0)              # a staff line runs the whole way; a beam doesn't

    def comb(p, s):
        n = len(p); ys = np.arange(n - int(4 * s) - 2)
        on = sum(np.interp(ys + k * s, np.arange(n), p) for k in range(5))
        mn = np.min([np.interp(ys + k * s, np.arange(n), p) for k in range(5)], axis=0)
        off = sum(np.interp(ys + (k + .5) * s, np.arange(n), p) for k in range(4)) + p[np.maximum(0, (ys - s / 2).astype(int))] + p[np.minimum(n - 1, (ys + 4.5 * s).astype(int))]
        return on - off * 5 / 6 + 2 * mn
    sm = uniform_filter1d(whole, 3)
    s = max(sps, key=lambda v: np.sort(comb(sm, v))[-8:].mean())
    if not sp_guess: s = max(np.arange(s - .3, s + .31, .05), key=lambda v: np.sort(comb(sm, v))[-8:].mean())
    if bowed and not sp_guess:                             # the found rows first, then the space the slices themselves like best
        c = comb(sm, s); rows = []
        for _ in range(12):
            i = int(np.argmax(c))
            if c[i] < .45 * np.sort(comb(sm, s))[-3:].mean(): break
            rows.append(i); c[max(0, i - int(5 * s)):i + int(5 * s)] = -9
        s = float(max(np.arange(s - .6, s + .61, .05), key=lambda v: sum(comb(uniform_filter1d(p, 3)[max(0, i - 8):i + int(4 * s) + 14], v).max() for i in rows for p in prof)))
    c = comb(sm, s); out = []
    top = np.sort(c)[-3:].mean()
    c = c.copy()
    while True:
        i = int(np.argmax(c))
        if c[i] < 0.45 * top: break
        tops, bots = [], []
        for p in prof:
            ps = uniform_filter1d(p, 3); lo = max(0, i - int(s * .4)); hi = min(len(ps) - int(4 * s) - 3, i + int(s * .4) + 1)
            if hi <= lo: continue
            cc = comb(ps[lo:hi + int(4 * s) + 2], s); j = int(np.argmax(cc))
            if 0 < j < len(cc) - 1:
                d = cc[j - 1] - 2 * cc[j] + cc[j + 1]
                tops.append(lo + j + (0.5 * (cc[j - 1] - cc[j + 1]) / d if d else 0))
        t = float(np.median(tops)) if tops else i
        out.append((y0 + t, y0 + t + 4 * s))
        c[max(0, i - int(5 * s)):i + int(5 * s)] = -9
    return sorted(out), float(s)


def baseline(ink, x0, x1, lo, hi, sp):
    """the row a line of words stands on between rows lo and hi (None: no words seen)"""
    lo, hi = int(lo), int(hi)
    if hi - lo < sp * 1.2: return None
    p = ink[lo:hi, int(x0):int(x1)].mean(1)
    xh = sp * 0.95                                       # x-height of words at half the staff's height
    best = (0, None)
    for y in range(int(xh), len(p) - 2):
        v = p[int(y - xh):y].mean() - p[y + 1:y + 1 + max(2, int(sp * .2))].mean() * 1.5
        if v > best[0]: best = (v, y)
    return None if best[1] is None or best[0] < 0.01 else lo + best[1] + 0.0


def edges(ink, sts, x0, x1, bars, k, joined=True):
    """from the ink itself (pixels): where the staff lines start and end, and every bar's barline (the middle of the stroke through all
    the staves' heights that is nearest the map's place, the right-hand one of a double, repeat or last barline)"""
    W = ink.shape[1]; soft = maximum_filter1d(ink, 5, axis=0); L, R = [], []
    for t, b in sts:
        rows = [int(round(t + (b - t) * q / 4)) for q in range(5)]; on = uniform_filter1d(np.mean([soft[r] for r in rows], 0), 9) > .7; m = int((x0 + x1) / 2); gap = int(8 * k / 4.17)
        l = m
        while l > 0 and on[max(0, l - gap):l + 1].any(): l -= 1
        r = m
        while r < W - 1 and on[r:r + gap].any(): r += 1
        L.append(l); R.append(r)
    wide = lambda n: np.min([np.max([ink[int(t + 2):int(b - 2), np.clip(np.arange(W) + d, 0, W - 1)].mean(0) for d in range(-n, n + 1)], 0) for t, b in sts], 0); v, v4 = wide(1), wide(5); out = []; t, b = sts[-2][1] if len(sts) > 1 else 0, sts[-1][0]      # the keyboard's barlines run on between its two staves; a digit doesn't
    through = np.max([ink[int(t + 3):int(b - 3), np.clip(np.arange(W) + d, 0, W - 1)].mean(0) for d in (-1, 0, 1)], 0) if joined and len(sts) > 1 else None
    for xb in bars:
        a, z = int(xb - 11 * k), int(xb + 8 * k); c = [x for x in range(max(0, a), min(W, z)) if v[x] > .8] or [x for x in range(max(0, a), min(W, z)) if v4[x] > .8]; g = []      # one that leans a little doesn't stand on one column through all the staves
        for x in c:
            if g and x - g[-1][-1] <= 2: g[-1].append(x)
            else: g.append([x])
        if through is not None: g = [h for h in g if max(through[x] for x in h) > .6] or g
        mid = [(h[0] + h[-1]) / 2 for h in g]; near = min(mid, key=lambda x: abs(x - xb)) if mid else None
        out.append(near if near is None else max(x for x in mid if x - near < 3.6 * k))
    return float(np.median(L)), float(np.median(R)), out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('map'); ap.add_argument('--pdf', required=True); ap.add_argument('-o', required=True)
    ap.add_argument('--dpi', type=int, default=300); ap.add_argument('--show'); ap.add_argument('--beat', type=float, default=1, help='quarters in one of the map\'s beats (1.5 in 12/8)')
    ap.add_argument('--shift', type=float, nargs=2, default=(0, 0), help='points to add to the map\'s x and y (a map made on the media box of a cropped PDF)')
    ap.add_argument('--refine', action='store_true', help='system edges and barlines read from the scan, staves found on a bowed page')
    a = ap.parse_args()
    m = json.load(open(a.map)); k = a.dpi / 72; sx, sy = a.shift
    for s in m['systems']: s['top'] += sy; s['bottom'] += sy
    for b in m['bars']: b['xa'] += sx; b['xb'] += sx; b['beat_x'] = [x + sx for x in b['beat_x']]
    for n in m['notes']:
        for h in n['heads']: h['x'] += sx; h['y'] += sy
    seen, bars = set(), []
    for b in m['bars']:                                  # a repeat's later passes list a bar again
        key = (b['page'], b['sys'], round(b['xa']))
        if key not in seen: seen.add(key); bars.append(b)
    heads = {}
    for n in m['notes']:
        for i, h in enumerate(n['heads']): heads.setdefault(h['page'], []).append((h['x'], h['y'], n['midi'], n['bar'], float(n['id'].split('.', 2)[2].rstrip("'")) if i == 0 else None, h.get('t')))
    def quarter(h, b):
        """a head's place in its bar, in quarters: its note's own, or for a held note's later heads read off the bar's beats"""
        if h[4] is not None and h[3] == b['num']: return h[4]
        if h[5] is None: return None
        ts = b['beat_t'] + [b['end_t']]; q = b.get('quarters') or m.get('beat_quarters', a.beat)
        i = max(0, min(len(ts) - 2, sum(v <= h[5] + .01 for v in ts) - 1)); return round(((i + (h[5] - ts[i]) / (ts[i + 1] - ts[i])) * q) * 12) / 12
    pages = sorted({b['page'] for b in bars}); raw = []
    for pg in pages:
        img = page_image(a.pdf, pg + 1, a.dpi)
        dark = (img < 140).astype(np.float32)
        if a.refine:                                     # only where the music is: a scanner's black page edge lies level whatever the page does
            q = [b for b in bars if b['page'] == pg]; z = [s for s in m['systems'] if s['page'] == pg]; keep = np.zeros_like(dark)
            r = (int(max(0, min(s['top'] for s in z) - 10) * k), int((max(s['bottom'] for s in z) + 10) * k), int(max(0, min(b['xa'] for b in q)) * k), int(max(b['xb'] for b in q) * k)); keep[r[0]:r[1], r[2]:r[3]] = dark[r[0]:r[1], r[2]:r[3]]; dark = keep
        ang = skew(dark, None)
        if a.refine: ang = [ang, round(lean((rotate(img, ang)[0] < 140).astype(np.float32)), 4)]
        rot, fwd = rotate(img, ang); ink = (rot < 140).astype(np.float32)
        P = lambda x, y: tuple(v / k for v in fwd(x * k, y * k))
        systems, sp = [], None
        ss = sorted({b['sys'] for b in bars if b['page'] == pg})
        box = {s['sys']: s for s in m['systems'] if s['page'] == pg}
        for s in ss:
            bb = sorted((b for b in bars if b['page'] == pg and b['sys'] == s), key=lambda b: b['xa'])
            top, bot = box[s]['top'], box[s]['bottom']
            x0, x1 = P(bb[0]['xa'], top)[0], P(bb[-1]['xb'], top)[0]
            lo = max([P(0, box[t]['bottom'])[1] for t in ss if t < s] + [0]); hi = min([P(0, box[t]['top'])[1] for t in ss if t > s] + [1e4])
            st, sp = staves(ink, x0 * k + 4, x1 * k - 4, max(lo * k - 2, (P(0, top)[1] - 30) * k), min(hi * k + 2, (P(0, bot)[1] + 30) * k), bowed=a.refine)
            base = []
            for i, (t, b) in enumerate(st):
                nx = st[i + 1][0] if i + 1 < len(st) else b + sp * 8
                base.append(baseline(ink, x0 * k, x1 * k, b + sp * 1.2, nx - sp * .8, sp))
            systems.append(dict(x0=x0, x1=x1, space=sp / k, staves=[[t / k, b / k] for t, b in st], words=[v and v / k for v in base],
                                bars=[dict(num=b['num'], xa=P(b['xa'], top)[0], xb=P(b['xb'], top)[0], beat_x=[P(v, top)[0] for v in b['beat_x']],
                                           cols=sorted({(quarter(h, b), round(P(h[0], h[1])[0], 2), h[2]) for h in heads.get(pg, []) if b['xa'] - 1 <= h[0] <= b['xb'] + 1 and top - 60 < h[1] < bot + 60 and quarter(h, b) is not None}),
                                           heads=sorted({(round(P(h[0], h[1])[0], 2), round(P(h[0], h[1])[1], 2)) for h in heads.get(pg, []) if b['xa'] - 1 <= h[0] <= b['xb'] + 1 and top - 60 < h[1] < bot + 60})) for b in bb]))
            if a.refine:
                S = systems[-1]; l, r, xs = edges(ink, st, x0 * k, x1 * k, [b['xb'] * k for b in S['bars']], k); lost = [b['num'] for b, x in zip(S['bars'], xs) if x is None]
                if lost: print(f'  page {pg + 1}: no barline found at the end of bars {lost}')
                S['x0'] = l / k; S['x1'] = r / k
                if xs[-1] is None: xs[-1] = r                   # a punched hole took the last barline: where the staff lines end
                for i, (b, x) in enumerate(zip(S['bars'], xs)):
                    if x is not None: b['xb'] = x / k
                    b['xa'] = S['x0'] if not i else S['bars'][i - 1]['xb']
        if a.refine:                                     # lines of one page start at one x, unless one is indented
            md = float(np.median([s['x0'] for s in systems]))
            for s in systems: s['x0'] = md if abs(s['x0'] - md) < 4 else s['x0']
        raw.append(dict(page=pg, angle=ang, systems=systems))
        print(f"page {pg + 1}: turned {ang[0] if a.refine else ang:+.2f} deg{f', leaning {ang[1]:+.4f}' if a.refine else ''}; " + '; '.join(f"{len(s['staves'])} staves space {s['space']:.3f} x {s['x0']:.1f}-{s['x1']:.1f} bars {s['bars'][0]['num']}-{s['bars'][-1]['num']}" for s in systems), flush=True)
        if a.show:
            os.makedirs(a.show, exist_ok=True)
            im = Image.fromarray(rot.clip(0, 255).astype(np.uint8)).convert('RGB'); d = ImageDraw.Draw(im)
            for s in systems:
                for i, (t, b) in enumerate(s['staves']):
                    for q in range(5): y = (t + (b - t) * q / 4) * k; d.line((s['x0'] * k, y, s['x1'] * k, y), fill=(255, 0, 0))
                    if s['words'][i]: d.line((s['x0'] * k, s['words'][i] * k, s['x1'] * k, s['words'][i] * k), fill=(0, 140, 0), width=2)
                for b in s['bars']:
                    d.line((b['xb'] * k, s['staves'][0][0] * k, b['xb'] * k, s['staves'][-1][1] * k), fill=(0, 0, 255), width=3)
                    for x in b['beat_x']: d.line((x * k, s['staves'][0][0] * k - 40, x * k, s['staves'][0][0] * k - 10), fill=(255, 0, 255), width=3)
                    for x, y in b['heads']: d.ellipse((x * k - 5, y * k - 5, x * k + 5, y * k + 5), outline=(0, 160, 255), width=3)
            im.save(os.path.join(a.show, f'page-{pg + 1:02d}.png'))
    json.dump(dict(pdf=os.path.basename(a.pdf), pages=raw), open(a.o, 'w'), indent=0)


if __name__ == '__main__':
    main()
