#!/usr/bin/env python3
"""A scan whose pages are bowed, tilted or of different sizes (a phone's), laid flat before it is measured -> flat.pdf, flat map.json.

    python3 engrave/flat.py "song folder/player map.json" --pdf scan.pdf -o DIR [--shift dx dy] [--page W H] [--space S] [--staves 4,4,2]

Every staff is followed from slice to slice across the page. The page is then bent back so that each staff lies level, all have one staff
space, and every system runs between one pair of margins. What lies between staves goes with them. flat.pdf is only for measuring (it takes
the scan's place as "pdf" in engrave.json, where every other tool looks); the pages are looked at against the scan itself as well.
"flat map.json" is the player map with its places moved the same way; engrave/map.py starts from it (config "map": {"from": "flat map.json"}).
--staves: how many staves the systems must have, in order, as runs "2*4" or single numbers; what isn't found is said.
--show DIR draws the followed lines on the scan."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, uniform_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import measure                                                                  # noqa: E402
from measure import staves                                                      # noqa: E402
def page_image(*a): g = float(os.environ.get('FLAT_GAMMA', 1)); img = measure.page_image(*a); return img if g == 1 else 255 * (np.asarray(img, np.float32) / 255) ** g      # a pale photograph made darker


DPI = 300; Q = DPI / 72; N = 60


def comb(p, t, s):
    g = lambda y: np.interp(y, np.arange(len(p)), p); on = [g(t + k * s) for k in range(5)]
    return sum(on) + 2 * np.min(on, 0) - 5 / 6 * sum(g(t + (k + .5) * s) for k in range(-1, 5))


def follow(ink, t, s, x0, x1, c, guide=None):
    """a staff's top line and space across the page (pixels), followed both ways from column c, as smooth curves over -1..1; guide: a neighbour already followed, whose bends it shares"""
    X = np.linspace(x0, x1, N + 1); i = int(np.clip((c - x0) / (x1 - x0) * N, 2, N - 3)); mid = (X[1:] + X[:-1]) / 2
    lo = int(max(0, t - 9 * s)); hi = int(min(ink.shape[0], t + 13 * s)); prof = [uniform_filter1d(ink[lo:hi, int(max(0, a - 6)):int(b + 6)].mean(1), 3) for a, b in zip(X[:-1], X[1:])]
    T, S, W = np.zeros(N), np.zeros(N), np.zeros(N); way = guide(np.linspace(-1, 1, N)) if guide else np.zeros(N)
    for rng in (range(i, N), range(i - 1, -1, -1)):
        hist = [(t - lo, s)] if rng.step > 0 else [(T[i], S[i])]
        for k in rng:
            tp, sp = hist[-1]; old = k - rng.step if k != i else i; turn = way[k] - way[old]; n = min(len(hist) - 1, 6); v = (hist[-1][0] - hist[-1 - n][0]) / n if n > 1 and not guide else turn if guide else 0; wide = .5 * s if len(hist) < 3 else .22 * s
            tt = tp + v + np.arange(-wide, wide + .01, .25); best = (-9, tp + v, sp)
            for ss in sp * np.array([.985, .99, .995, 1, 1.005, 1.01, 1.015]):
                q = comb(prof[k], tt, ss) - .02 * np.abs(tt - tp - v); j = int(np.argmax(q))
                if q[j] > best[0]: best = (float(q[j]), float(tt[j]), float(ss))
            q, tn, sn = best
            if q < 1.2: tn, sn = tp + v, sp
            T[k], S[k], W[k] = tn, sp + .4 * (sn - sp), max(q, 0); hist.append((tn, S[k]))
    T = T + lo; good = W > 1.2
    if good.sum() < N * .35: return None
    u = (mid - (mid[0] + mid[-1]) / 2) / (mid[-1] - mid[0]) * 2
    def smooth(v, deg, least):
        ok = good.copy()
        for _ in range(5):
            f = np.polynomial.Polynomial.fit(u[ok], v[ok], deg, w=W[ok], domain=[-1, 1], window=[-1, 1]); r = np.abs(f(u) - v); ok = good & (r < max(least, 2.5 * np.median(r[good])))
            if ok.sum() < 10: return f, 9.
        return f, float(np.percentile(r[good], 80))
    f, r = smooth(T, 5, 1.0); g, _ = smooth(S, 2, .15)
    return mid, f, g, r, float(W.mean())


def ends(ink, fT, fS, x0, x1, span):
    """where a staff's lines start and end: they are followed past the map's edges"""
    u = lambda x: (x - (span[0] + span[1]) / 2) / (span[1] - span[0]) * 2; out = []
    for x, d in ((x0, -1), (x1, 1)):
        xs = np.arange(x - d * 60, x + d * 130, d); uu = np.clip(u(xs), -1.06, 1.06); rows = [fT(uu) + k * fS(uu) for k in range(5)]
        on = np.min([np.max([map_coordinates(ink, [r + e, xs], order=1, mode='constant') for e in (-4.5, -3, -1.5, 0, 1.5, 3, 4.5)], 0) for r in (rows[1], rows[2], rows[3])], 0) > .5
        last = x - d * 60; runs = []
        for p, o in zip(xs, on):
            if o and runs and abs(p - runs[-1][1]) <= 2: runs[-1][1] = p
            elif o: runs.append([p, p])
        for a, b in runs:                                                           # across a small gap, or a wide one when a good piece of line follows (a bracket is too thin to be one)
            if abs(a - last) <= 14 or (abs(a - last) <= 90 and abs(b - a) >= 14): last = b
        out.append(float(last))
    return out


def page(args):
    pdf, pg, sysm, want, space = args; img = page_image(pdf, pg + 1, DPI); ink = (img < 140).astype(np.float32); H, W = img.shape; out = []; said = []
    for n, (top, bot, xa, xb) in enumerate(sysm):
        m = (xa + xb) / 2 * Q; hw = (xb - xa) * .13 * Q; best = None
        prev = sysm[n - 1][1] if n else 0; nxt = sysm[n + 1][0] if n + 1 < len(sysm) else 1e9
        for c in (m, m - 2 * hw, m + 2 * hw, m - hw, m + hw):
            st, sp = staves(ink, c - hw, c + hw, max((prev + 4) * Q, (top - 34) * Q), min((nxt - 4) * Q, (bot + 34) * Q), bowed=True)
            fol = []
            for t, b in st:
                f = follow(ink, t, sp, xa * Q, xb * Q, c)
                if f and not any(abs(f[1](0.) - g[1](0.)) < 3 * sp for g in fol): fol.append(f)
            fol = sorted((f for f in fol if np.ptp(f[1](np.linspace(-1, 1, 21))) < .06 * (xb - xa) * Q), key=lambda f: f[1](0.))     # one that wandered off its staff is none
            if best is None or (want and abs(len(fol) - want[n]) < abs(len(best) - want[n])) or (not want and len(fol) > len(best)): best = fol
            if want and len(best) == want[n]: break
        if want and len(best) < want[n]:                                             # a tilted staff blurs in a wide slice, and no one slice need show them all: thin slices right across, taken together
            for c in np.linspace(xa * Q + hw * .5, xb * Q - hw * .5, 14):
                st, sp = staves(ink, c - hw * .3, c + hw * .3, max((prev + 4) * Q, (top - 34) * Q), min((nxt - 4) * Q, (bot + 34) * Q), bowed=True)
                for t, b in st:
                    f = follow(ink, t, sp, xa * Q, xb * Q, c, min(best, key=lambda g: abs(g[1](0.) - t))[1] if best else None)
                    if f and np.ptp(f[1](np.linspace(-1, 1, 21))) < .06 * (xb - xa) * Q and not any(abs(f[1](q) - g[1](q)) < 5 * sp for g in best for q in (-1., 0., 1.)): best = sorted(best + [f], key=lambda g: g[1](0.))
                if len(best) >= want[n]: break
            for at in (-1, 0):                                                       # a staff nearer the lens than the rest has a space of its own: the ground below the last one, or above the first, searched by itself
                if len(best) >= want[n] or not best: break
                g = best[at]; far = max if at else min; y = far(float(g[1](q)) + (5 * float(g[2](q)) if at else -float(g[2](q))) for q in (-1., 0., 1.)); lo, hi = (y, min((nxt - 4) * Q, (bot + 34) * Q)) if at else (max((prev + 4) * Q, (top - 34) * Q), y)
                for c in np.linspace(xa * Q + hw * .5, xb * Q - hw * .5, 14):
                    st, sp = staves(ink, c - hw * .3, c + hw * .3, lo, hi, bowed=True)
                    for t, b in st:
                        f = follow(ink, t, sp, xa * Q, xb * Q, c, g[1])
                        if len(best) < want[n] and f and np.ptp(f[1](np.linspace(-1, 1, 21))) < .06 * (xb - xa) * Q and not any(abs(f[1](q) - k[1](q)) < 5 * sp for k in best for q in (-1., 0., 1.)): best = sorted(best + [f], key=lambda k: k[1](0.))
        if want and len(best) != want[n]: said.append(f'  page {pg + 1} system {n + 1}: {len(best)} staves, {want[n]} wanted')
        e = [ends(ink, f[1], f[2], xa * Q, xb * Q, (f[0][0], f[0][-1])) for f in best]; out.append(dict(staves=best, ends=e, left=float(np.median([a for a, _ in e])) if e else xa * Q, right=float(np.median([b for _, b in e])) if e else xb * Q))
    return pg, (H, W), out, said


class Edge:
    """a smooth edge (x for a row y) through the staves' ends; one lost in a hole doesn't pull it. Straight beyond the staves"""
    def __init__(self, v, most=3):
        y, x = np.array(v).T; ok = np.ones(len(y), bool)
        for d in (1, 1, 2, 3, 3, 3):
            d = min(d, most); self.f = np.polynomial.Polynomial.fit(y[ok], x[ok], max(0, min(d, ok.sum() - 2)), domain=[y.min(), y.max() + 1]); r = np.abs(self.f(y) - x); ok = r < max(5 if d > 1 else 14, 2.5 * np.median(r))
        self.lo, self.hi = y[ok].min(), y[ok].max(); self.slope = (self.f(self.hi) - self.f(self.lo)) / max(1, self.hi - self.lo)

    def __call__(self, q): c = np.clip(q, self.lo, self.hi); return self.f(c) + (q - c) * self.slope


class Bend:
    """a page's way from the scan to the flat page (points in, points out) and back"""
    def __init__(self, systems, size, scale, space, margins, top):
        self.k = scale; self.up = []; self.size = size; self.mar = margins; self.sys = systems; L = [(f[1](-1.) + 2 * f[2](-1.), x) for s in systems if not s.get('indent') for f, (x, _) in zip(s['staves'], s['ends'])]; R = [(f[1](1.) + 2 * f[2](1.), x) for s in systems for f, (_, x) in zip(s['staves'], s['ends'])]
        self.f = [(f, g, m[0], m[-1]) for s in systems for m, f, g, *_ in s['staves']]
        if any(s.get('indent') for s in systems):                                   # an indented line says nothing about the left edge: it runs as the right one does
            self.R = Edge(R, 1); c = float(np.median([x - self.R(y) for y, x in L])); self.L = Edge([(y, float(self.R(y)) + c) for y, _ in R], 1)
        else: self.L, self.R = Edge(L), Edge(R)
        self.top = top; self.Y = []; first = None
        for f, g, a, b in self.f:
            y = np.mean(f(np.linspace(-1, 1, 21)) + 2 * g(np.linspace(-1, 1, 21)))
            if first is None: first = y; Y = y * scale / Q + top
            else: Y = Y + (y - last) * scale / Q
            last = y; self.Y += [Y - 2 * space, Y + 2 * space]
        self.Y = np.array(self.Y); self.gap = scale / Q

    def shift(self, X, Y):
        """how far points at (X, Y) of the page laid out so far still go sideways, so that each barline stands upright through its system"""
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        if not self.up: return np.zeros(X.shape)
        ys = np.array([y for y, _ in self.up]); r = np.array([np.interp(X, [a for a, _ in k], [b for _, b in k]) for _, k in self.up]); j = np.clip(np.searchsorted(ys, Y) - 1, 0, max(0, len(ys) - 2)); n = np.minimum(j + 1, len(ys) - 1)
        w = np.clip((Y - ys[j]) / np.maximum(ys[n] - ys[j], 1), 0, 1); return np.take_along_axis(r, j[None], 0)[0] * (1 - w) + np.take_along_axis(r, n[None], 0)[0] * w

    def lines(self, x):
        """the anchors' rows (pixels) at columns x: [2 x staves, len(x)]"""
        out = []
        for f, g, a, b in self.f:
            u = (x - (a + b) / 2) / (b - a) * 2; c = np.clip(u, -1.03, 1.03); df = f.deriv()(c); t = f(c) + (u - c) * df; s = g(np.clip(u, -1, 1)); out += [t, t + 4 * s]
        return np.array(out)

    def out(self, x, y):
        """a point of the scan (pixels) on the flat page (points)"""
        X = self.mar[0] + (x - self.L(y)) / (self.R(y) - self.L(y)) * (self.mar[1] - self.mar[0]); a = self.lines(np.array([x]))[:, 0]
        Y = self.Y[0] + (y - a[0]) * self.gap if y < a[0] else self.Y[-1] + (y - a[-1]) * self.gap if y > a[-1] else float(np.interp(y, a, self.Y)); return float(X) + float(self.shift(X, Y)), float(Y)

    def back(self, X, Y):
        """the scan's pixels for a grid of flat points: X a row of columns, Y a column of rows"""
        XX = np.broadcast_to(X, (len(Y), len(X))).astype(np.float32)
        if self.up: g = self.shift(X[::20][None], Y[::20][:, None]); XX = XX - map_coordinates(g, np.meshgrid(np.arange(len(Y)) / 20, np.arange(len(X)) / 20, indexing='ij'), order=1, mode='nearest').astype(np.float32)
        y = np.broadcast_to((Y / self.gap)[:, None], XX.shape).astype(np.float32)
        for _ in range(4):
            x = self.L(y) + (XX - self.mar[0]) / (self.mar[1] - self.mar[0]) * (self.R(y) - self.L(y)); cx = x[::40, ::20]
            ys = np.zeros((len(Y), cx.shape[1]), np.float32)
            for j in range(cx.shape[1]):
                a = self.lines(np.array([cx[:, j].mean()]))[:, 0]; v = np.interp(Y, self.Y, a); v = np.where(Y < self.Y[0], a[0] + (Y - self.Y[0]) / self.gap, np.where(Y > self.Y[-1], a[-1] + (Y - self.Y[-1]) / self.gap, v)); ys[:, j] = v
            J = np.arange(len(X)) / 20; j0 = np.clip(J.astype(int), 0, cx.shape[1] - 2); w = (J - j0).astype(np.float32); y = ys[:, j0] * (1 - w) + ys[:, j0 + 1] * w
        return x, y


def upright(args):
    """the page laid flat once: where each staff has its barlines (and the system's left edge), at its top line and at its bottom line, however they lean there, so that they can be stood upright"""
    pdf, pg, b, size, bars = args; A = (np.asarray(lay((pdf, pg, b, size, None))) < 140).astype(np.float32); A = np.max([np.roll(A, d, 1) for d in (-2, -1, 0, 1, 2)], 0); W = A.shape[1]; up = []; worst = 0; i = 0
    for s, xs in zip(b.sys, bars):
        n = len(s['staves']); top = b.Y[2 * i:2 * (i + n):2]; bot = b.Y[2 * i + 1:2 * (i + n):2]; i += n; leans = np.arange(-int(16 * Q), int(16 * Q) + 1, 2); ink = []
        for t, u in zip(top, bot):                                                  # ink[staff][lean, column of the middle]: how whole a stroke from the top line to the bottom line is
            r = np.arange(int(t * Q) + 3, int(u * Q) - 2); f = (r - (t + u) / 2 * Q) / ((u - t) * Q); C = np.arange(W); ink.append(np.array([A[r[:, None], np.clip(C[None] + np.round(f * l).astype(int)[:, None], 0, W - 1)].mean(0) for l in leans]))
        got = []
        for X in xs:
            cand = []; lo, hi = max(0, int((X - 18) * Q)), min(W, int((X + 18) * Q))
            for k in range(n):
                v = ink[k][:, lo:hi]; best = v - .0012 * np.abs(leans)[:, None]; j = best.argmax(0); w = v[j, np.arange(hi - lo)]; g = []
                for x in np.flatnonzero(w > .86): (g[-1].append(x) if g and x - g[-1][-1] <= 2 else g.append([x]))
                c = []
                for h in g:
                    x = h[int(np.argmax(best[j[h], h]))]; tie = [q for q in h if best[j[q], q] >= best[j[x], x] - 1e-4]; x = tie[len(tie) // 2]; c.append(((lo + x - leans[j[x]] / 2) / Q, (lo + x + leans[j[x]] / 2) / Q, float(v[j[x], x])))
                cand.append(c + [None])
            way = [(0., [], None)]                                                  # down the staves: each barline goes on where the one above it stopped
            for k, c in enumerate(cand):
                new = []
                for q in c:
                    if q is None: new += [(p + 5, l + [None], e) for p, l, e in way]; continue
                    cost = 12 * (1 - min(1, q[2])) + .08 * abs((q[0] + q[1]) / 2 - X) + .12 * abs(q[0] - q[1]); p, l, e = min(way, key=lambda m: m[0] + (.6 * abs(q[0] - m[2]) if m[2] is not None else 0)); new.append((p + cost + (.6 * abs(q[0] - e) if e is not None else 0), l + [q], q[1]))
                way = sorted(new, key=lambda m: m[0])[:40]
            pick = way[0][1]; has = [k for k, p in enumerate(pick) if p]
            if len(has) < max(2, n - 2): continue
            ref = float(np.median([x for k in has for x in pick[k][:2]])); got.append((ref, [tuple(float(np.interp(y, [v for k in has for v in (top[k], bot[k])], [v for k in has for v in pick[k][:2]])) for y in (top[m], bot[m])) if pick[m] is None else pick[m] for m in range(n)])); worst = max(worst, np.ptp([x for k in has for x in pick[k][:2]]))
        for k in range(n):
            for e, y in enumerate((top[k], bot[k])): up.append((y, sorted((p[k][e], ref - p[k][e]) for ref, p in got) or [(0, 0.)]))
    return pg, up, worst


def lay(args):
    pdf, pg, b, size, show = args; img = page_image(pdf, pg + 1, DPI); w, h = int(size[0] * Q), int(size[1] * Q); X = (np.arange(w) + .5) / Q; Y = (np.arange(h) + .5) / Q
    x, y = b.back(X, Y); a = map_coordinates(img, [y, x], order=1, cval=255).clip(0, 255).astype(np.uint8)
    if show:
        im = Image.fromarray(img.astype(np.uint8)).convert('RGB'); d = ImageDraw.Draw(im)
        for f, g, p, q in b.f:
            xs = np.linspace(p, q, 80); u = (xs - (p + q) / 2) / (q - p) * 2
            for k in range(5): d.line(list(zip(xs, f(u) + k * g(u))), fill=(255, 0, 0))
        im.resize((im.width // 2, im.height // 2)).save(os.path.join(show, f'lines-{pg + 1:02d}.png'))
    return Image.fromarray(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('map'); ap.add_argument('--pdf', required=True); ap.add_argument('-o', required=True); ap.add_argument('--shift', type=float, nargs=2, default=(0, 0))
    ap.add_argument('--page', type=float, nargs=2); ap.add_argument('--space', type=float); ap.add_argument('--margins', type=float, nargs=2); ap.add_argument('--staves'); ap.add_argument('--gamma', type=float, default=1, help='above 1 darkens a pale photograph (2.2: grey 120 becomes 48)'); ap.add_argument('--show'); ap.add_argument('--down', default='', help='pages photographed higher or lower than the rest, moved: "3:-14,9:-21" (points)'); a = ap.parse_args(); os.environ['FLAT_GAMMA'] = str(a.gamma); sx, sy = a.shift; m = json.load(open(a.map)); sysm = {}
    for s in m['systems']:
        bb = [b for b in m['bars'] if b['page'] == s['page'] and b['sys'] == s['sys']]; sysm.setdefault(s['page'], []).append((s['top'] + sy, s['bottom'] + sy, min(b['xa'] for b in bb) + sx, max(b['xb'] for b in bb) + sx))
    want = None
    if a.staves: want = [int(x) for w in a.staves.split(',') for x in ([w.split('*')[1]] * int(w.split('*')[0]) if '*' in w else [w])]; assert len(want) == sum(map(len, sysm.values())), f'{len(want)} systems in --staves, {sum(map(len, sysm.values()))} in the map'
    jobs, i = [], 0
    for pg in sorted(sysm): l = sysm[pg]; jobs.append((a.pdf, pg, l, want[i:i + len(l)] if want else None, None)); i += len(l)
    with ProcessPoolExecutor(5) as ex: got = list(ex.map(page, jobs))
    sp = {pg: float(np.median([np.mean(f[2](np.linspace(-1, 1, 9))) for s in l for f in s['staves']])) / Q for pg, _, l, _ in got}; space = a.space or round(float(np.median(list(sp.values()))), 3); wid = {}
    for pg, (H, W), l, said in got:
        print('\n'.join(said)) if said else None; k = space / sp[pg]; r = float(np.median([s['right'] for s in l])); lf = float(np.median([s['left'] for s in l])); wid[pg] = ((r - lf) / Q * k, lf / Q * k, H / Q * k, W / Q * k)
        for s in l: s['indent'] = s['left'] - lf > 9 * Q / k and len(l) > 1
        print(f"page {pg + 1}: {W / Q:.0f} x {H / Q:.0f} pt, space {sp[pg]:.3f}, systems of {'+'.join(str(len(s['staves'])) for s in l)} staves, {wid[pg][0]:.1f} pt wide at one size; bow {max(np.ptp(f[1](np.linspace(-1, 1, 21))) for s in l for f in s['staves']) / Q:.1f} pt; lines within {max(f[3] for s in l for f in s['staves']) / Q:.2f} pt" + (' (first line indented)' if l[0]['indent'] else ''))
    size = a.page or [round(float(np.median([v[3] for v in wid.values()])), 1), round(float(np.median([v[2] for v in wid.values()])), 1)]; width = float(np.median([v[0] for v in wid.values()]))
    bends = {}; down = {int(x.split(':')[0]): float(x.split(':')[1]) for x in a.down.split(',') if x}
    for pg, (H, W), l, _ in got:
        left = a.margins[0] if a.margins else (size[0] - width) / 2; mar = (left, a.margins[1] if a.margins else left + width); bends[pg] = Bend(l, size, space / sp[pg], space, mar, ((size[1] - H / Q * space / sp[pg]) / 2 if a.page else 0) + down.get(pg + 1, 0))
    print(f'flat pages {size[0]} x {size[1]} pt, staff space {space}, staves {width:.1f} pt wide')
    P = lambda pg, x, y: bends[pg].out((x + sx) * Q, (y + sy) * Q); side = {(s['page'], s['sys']): (s['top'] + s['bottom']) / 2 for s in m['systems']}; jobs = []
    for pg, (H, W), l, _ in got:
        bx = [sorted({round(P(pg, b[q], side[(pg, s['sys'])])[0], 1) for b in m['bars'] if (b['page'], b['sys']) == (pg, s['sys']) for q in ('xa', 'xb')}) for s in sorted((s for s in m['systems'] if s['page'] == pg), key=lambda s: s['top'])]
        jobs.append((a.pdf, pg, bends[pg], size, [[x for i, x in enumerate(v) if not i or x - v[i - 1] > 4] for v in bx]))
    with ProcessPoolExecutor(4) as ex:
        for pg, up, w in ex.map(upright, jobs): bends[pg].up = up; print(f'  page {pg + 1}: barlines leaned up to {w:.1f} pt in a system; set upright')
    if a.show: os.makedirs(a.show, exist_ok=True)
    with ProcessPoolExecutor(4) as ex: ims = list(ex.map(lay, [(a.pdf, pg, bends[pg], size, a.show) for pg in sorted(bends)]))
    allp = m.get('pages') or max(bends) + 1; plain = lambda pg: Image.fromarray(page_image(a.pdf, pg + 1, DPI).clip(0, 255).astype(np.uint8)).resize((int(size[0] * Q), int(size[1] * Q))); seq = []      # a page without staves (a title page, prose): only brought to size
    for pg in range(max(bends) + 1): seq.append(ims[sorted(bends).index(pg)] if pg in bends else plain(pg))
    fp = os.path.join(a.o, 'flat.pdf'); seq[0].save(fp, save_all=True, append_images=seq[1:], resolution=DPI, quality=88)
    for b in m['bars']:
        y = side[(b['page'], b['sys'])]; b['xa'], b['xb'] = (round(P(b['page'], b[q], y)[0], 2) for q in ('xa', 'xb')); b['beat_x'] = [round(P(b['page'], x, y)[0], 2) for x in b['beat_x']]
    for n in m['notes']:
        for h in n['heads']: h['x'], h['y'] = (round(v, 2) for v in P(h['page'], h['x'], h['y']))
    for s in m['systems']: x = next(l for l in [sysm[s['page']][s['sys']]])[2] - sx + 30; s['top'], s['bottom'] = (round(P(s['page'], x, s[q])[1], 2) for q in ('top', 'bottom'))
    m['page_height'] = size[1]; json.dump(m, open(os.path.join(a.o, 'flat map.json'), 'w'), indent=0)


if __name__ == '__main__': main()
