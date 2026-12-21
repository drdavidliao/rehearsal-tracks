#!/usr/bin/env python3
"""Each movable object of the engraving (dynamics, words, boxes, bar numbers, articulations, syllables, hairpins) found on the scan -> fit.json.

    python3 engrave/fit.py engrave.json [--fresh]

The engraving is made once with only those objects inked and each one named (engrave.py --trace). Its picture is then looked for on
the scan near where LilyPond put it: ink under the shape counts for, ink right round it counts against. What is found is written as
a move in points, which engrave.py applies; what isn't is listed, left where LilyPond put it, and needs a look."""
import argparse, json, os, sys
from urllib.parse import unquote
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.ndimage import binary_dilation, map_coordinates, uniform_filter
from scipy.signal import fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E                                                             # noqa: E402
from measure import page_image, rotate                                          # noqa: E402
DPI = 300; Q = DPI / 72
#         how far to look: left, right, up, down (points)      what a point of distance costs
REACH = dict(dyn=(30, 45, 24, 24), word=(64, 60, 26, 30), box=(34, 30, 16, 14), num=(6, 10, 10, 8), art=(3, 3, 34, 34), lyr=(14, 14, 1.2, 1.2), ped=(32, 14, -8, 62), name=(34, 14, 10, 10), chord=(16, 16, 22, 22), line=(6, 6, 16, 26), breath=(10, 14, 14, 12), text=(12, 12, 8, 8), far=(40, 40, 26, 26))
COST = dict(dyn=.004, word=.004, box=.001, num=.002, art=.012, lyr=.002, ped=.001, name=.002, chord=.006, line=.004, breath=.006, text=.004, far=.002)


def found(uri, kind, x0, y0, x1, y1, scan, mine, out, lost, z=1, like={}):
    l, r, u, dn = (v * Q * z for v in REACH[kind]); m = 4 if kind == 'art' else 3
    X0, Y0, X1, Y1 = int(x0 * Q) - m, int(y0 * Q) - m, int(x1 * Q) + m + 1, int(y1 * Q) + m + 1; T = mine[max(0, Y0):Y1, max(0, X0):X1]; X0, Y0 = max(0, X0), max(0, Y0); ink = T > .4
    if ink.sum() < 12: lost.append((uri, 0)); return
    halo = binary_dilation(ink, iterations=4) & ~binary_dilation(ink, iterations=1); h, w = T.shape
    ay, ax = int(max(0, Y0 - u)), int(max(0, X0 - l)); A = scan[ay:int(Y0 + dn) + h, ax:int(X0 + r) + w]
    if A.shape[0] < h or A.shape[1] < w: lost.append((uri, 0)); return
    on = fftconvolve(A, ink[::-1, ::-1].astype(float), 'valid') / ink.sum(); near = fftconvolve(A, halo[::-1, ::-1].astype(float), 'valid') / max(1, halo.sum())
    gy, gx = np.mgrid[:on.shape[0], :on.shape[1]]; dx, dy = (gx + ax - X0) / Q, (gy + ay - Y0) / Q; s = on - .7 * near - COST[kind] / z * np.hypot(dx, dy)
    if kind == 'art':                                                         # clear on every side: a staff line, a ledger line or a beam's edge is ink on one side of the mark
        yy, xx = np.nonzero(ink); sides = [np.zeros_like(halo) for _ in range(4)]; y0_, y1_, x0_, x1_ = yy.min(), yy.max(), xx.min(), xx.max()
        sides[0][y0_:y1_ + 1, :max(1, x0_ - 1)] = 1; sides[1][y0_:y1_ + 1, x1_ + 2:] = 1; sides[2][:max(1, y0_ - 1), x0_:x1_ + 1] = 1; sides[3][y1_ + 2:, x0_:x1_ + 1] = 1
        for z in sides:
            if z.any(): s = s - .8 * np.clip(fftconvolve(A, z[::-1, ::-1].astype(float), 'valid') / z.sum() - .12, 0, 1)
    i = np.unravel_index(np.argmax(s), s.shape); good = float(on[i] - .7 * near[i])
    if kind == 'art' and like.get(kind, 1) <= good < .58 and 'fermata' not in uri:      # a weak match counts only beside the place the engraving gives it
        s[np.abs(dy) > 3.2] = -9; i = np.unravel_index(np.argmax(s), s.shape); good = float(on[i] - .7 * near[i])
    if good < like.get(kind, {'lyr': .45, 'line': .5, 'ped': .36, 'art': .45 if 'fermata' in uri else .58, 'text': .3, 'word': .4, 'chord': .4}.get(kind, .5)): lost.append((uri, round(good, 2))); return
    out[uri] = [float(dx[i]), float(dy[i]), round(good, 2)]


def size(song): return max(1, song.ss / 5)                                     # a large page: marks stand farther apart


def lines(args):
    """how far each system's lines of words lie from the height the config gives them: the median over their syllables"""
    cfg, n = args; import pdfplumber
    song = E.Song(cfg); p0 = song.systems[0]['page']; pg = next(p for p in song.layout['pages'] if p['page'] == n); by = {}
    scan = (255 - rotate(page_image(os.path.join(song.dir, song.c['pdf']), n + 1, DPI), pg['angle'])[0].clip(0, 255)) / 255; mine = (255 - page_image(os.path.join(song.dir, 'ly', 'trace.pdf'), n - p0 + 1, DPI).clip(0, 255)) / 255
    with pdfplumber.open(os.path.join(song.dir, 'ly', 'trace.pdf')) as d: links = [(unquote(a['uri']), a['x0'], a['top'], a['x1'], a['bottom']) for a in d.pages[n - p0].annots if (a.get('uri') or '').startswith('lyr')]
    for uri, *r in links:
        out = {}; _, staff, bar, *_ = uri.split('|'); s = next(s for s in song.systems if s['page'] == n and s['first'] <= song.index[bar] <= s['last']); found(uri, 'line', *r, scan, mine, out, [], size(song))
        if uri in out: by.setdefault(f"line|{song.numbers[s['first']]}|{staff}", []).append(out[uri][1])
    return {k: [round(float(np.median(v)), 2), len(v)] for k, v in by.items()}


def brackets(args):
    """{tup|staff|voice|bar|pos: [left height, right height]}: a printed tuplet bracket, in staff spaces from the middle line"""
    cfg, k = args; song = E.Song(cfg); s = song.systems[k]; pg = next(p for p in song.layout['pages'] if p['page'] == s['page']); out = {}
    scan = (255 - rotate(page_image(os.path.join(song.dir, song.c['pdf']), s['page'] + 1, DPI), pg['angle'])[0].clip(0, 255)) / 255; sm = uniform_filter(scan, (2, 1)); ss = song.ss
    for i, sid in enumerate(s['show']):
        st = next(t for t in song.staves if t['id'] == sid); top, bot = s['staves'][i]; mid = (top + bot) / 2
        for vi, v in enumerate(st['voices']):
            for b in s['bars']:
                mi = song.index[str(b['num'])]; at = {E.F(p): x for p, x, _ in b.get('at', [])}; evs = song.bars_of(v)[mi]; a = None
                for e in evs:
                    for ty, br, num, pl in e.tuplet:
                        if ty == 'start': a = (e, br)
                        elif ty == 'stop' and a and song.c.get('tuplet_bracket') and not (x := [y for y in evs if a[0].pos <= y.pos <= e.pos])[0].rest and x[0].beam and not x[-1].rest and not any(y.beam in (None, 'end') for y in x[:-1]): pass      # on a beam: no bracket
                        elif ty == 'stop' and a and a[1] == 'yes' and a[0].pos in at and e.pos in at:
                            x0, x1 = at[a[0].pos], at[e.pos] + 1.3 * ss; best = (-9,); f = np.concatenate([np.linspace(.02, .34, 24), np.linspace(.66, .98, 24)])
                            only = song.c.get('tuplet_side', {}).get(f"{sid}|{vi}|{song.numbers[mi]}|{E.frac(a[0].pos)}")
                            for side, lo, hi in ((1, 2.2, 8), (-1, -8, -2.2)):
                                if only and (only == 'above') != (side > 0): continue
                                Y = np.arange(lo, hi, .1)
                                for dx0 in (-.4, 0, .4):
                                    for dx1 in (-.4, 0, .4, .8):
                                        for tilt in np.arange(-2.4, 2.5, .2):
                                            xa, xb = x0 + dx0 * ss, x1 + dx1 * ss; ya = Y - tilt / 2; yb = Y + tilt / 2; yy = ya[:, None] + (yb - ya)[:, None] * f; xx = xa + (xb - xa) * f; g = lambda d: map_coordinates(sm, [(mid - (yy + d) * ss) * Q, np.broadcast_to(xx * Q, yy.shape)], order=1, mode='constant')
                                            line = g(0); sc = line.mean(1) + .3 * (line > .3).mean(1) - .5 * (g(.35).mean(1) + g(-.35).mean(1)) - .006 * np.abs(Y) - .01 * abs(tilt)
                                            q = int(np.argmax(sc))
                                            if sc[q] > best[0]: best = (float(sc[q]), float(ya[q]), float(yb[q]))
                            if best[0] > .55: out[f"tup|{sid}|{vi}|{song.numbers[mi]}|{E.frac(a[0].pos)}"] = [round(best[1], 2), round(best[2], 2), round(best[0], 2)]
                            else: print(f"  tuplet bracket not found: {sid} bar {song.numbers[mi]} at {a[0].pos} ({best[0]:.2f})")
    return out


def wedge(args):
    cfg, uri, pieces = args; song = E.Song(cfg); res = []; p0 = song.systems[0]['page']
    for n, y, r in sorted(pieces, key=lambda p: p[:2]):
        ang = next(p for p in song.layout['pages'] if p['page'] == n)['angle']; scan = (255 - rotate(page_image(os.path.join(song.dir, song.c['pdf']), n + 1, DPI), ang)[0].clip(0, 255)) / 255
        g = hairpin(scan, r, not uri.endswith('diminuendo'), not res, len(res) == len(pieces) - 1, [b for s in song.systems if s['page'] == n for b in s['staves']], size(song))
        if g is None: return uri, None
        res.append(g)
    return uri, res


def one_page(args):
    cfg, n = args; import pdfplumber
    song = E.Song(cfg); pdf = os.path.join(song.dir, 'ly', 'trace.pdf'); p0 = song.systems[0]['page']; pg = next(p for p in song.layout['pages'] if p['page'] == n)
    scan, _ = rotate(page_image(os.path.join(song.dir, song.c['pdf']), n + 1, DPI), pg['angle']); scan = (255 - scan.clip(0, 255)) / 255; mine = (255 - page_image(pdf, n - p0 + 1, DPI).clip(0, 255)) / 255
    out, lost, spans = {}, [], {}
    with pdfplumber.open(pdf) as d: links = [(unquote(a['uri']), a['x0'], a['top'], a['x1'], a['bottom']) for a in d.pages[n - p0].annots if a.get('uri')]
    for uri, x0, y0, x1, y1 in links:
        kind = uri.split('|')[0]
        if kind == 'wedge': spans.setdefault(uri, []).append((x0, y0, x1, y1)); continue
        if kind not in REACH: continue
        if kind == 'box':
            s = next(s for s in song.systems if s['page'] == n and s['first'] <= song.index[uri.split('|')[1]] <= s['last']); top = s['staves'][0][0]; z = size(song); g = box(scan, x0 - 24 * z, x0 + 24 * z, top - song.c.get('box_high', 64) * z, top - song.c.get('box_low', 16) * z, z)
            if g: out[uri] = [round(g[0] - x0, 2), round(g[1] + g[3] - y1, 2), round(g[4], 2), round(g[2], 2), round(g[3], 2)]
            else: lost.append((uri, 0))
            continue
        found(uri, kind, x0, y0, x1, y1, scan, mine, out, lost, size(song), song.c.get('like', {}))
    for uri, r in spans.items(): out[uri] = [(n, b[1]) + (b,) for b in r]                  # a hairpin over a line break has a piece on each line
    return out, lost


def hairpin(scan, r, cresc, first, last, bands=(), z=1):
    """[left end moved in by, down, right end moved in by, score, opening at the left, at the right]: two straight lines, clear on both sides"""
    x0, y0, x1, y1 = r; yc = (y0 + y1) / 2; best = (-9,); sm = uniform_filter(scan, (2, 1)); point = first if cresc else last                # does this piece have the closed end
    def score(a, b, y, hs, hb, f):                                                  # hs the narrower end's opening, hb the wider's
        o = hs[..., None] + (hb - hs)[..., None] * (f if cresc else 1 - f); xs = a[..., None] + (b - a)[..., None] * f; v = 0; bad = 0; least = None
        for sg in (-1, 1):
            ys = y[..., None] + sg * o / 2
            p = map_coordinates(sm, [ys * Q, xs * Q], order=1, mode='constant'); v = v + p.mean(-1); m = (p > .3).mean(-1); least = m if least is None else np.minimum(least, m)
            bad = bad + map_coordinates(sm, [(ys + sg * 1.1 * z) * Q, xs * Q], order=1, mode='constant').mean(-1)
        return v / 2 - .5 * bad / 2 + .25 * least + .003 / z * (b - a)
    whole = first and last; A = z * (np.arange(-32, 40, 2.) if first else np.arange(-4, 6, 2.)); B = z * (np.arange(-46, 14, 2.) if last else np.arange(-6, 6, 2.))
    H = [(0, h) for h in (np.arange(3.5, 8, 1) if whole else np.arange(1, 8, .75))] if point else [(h, h + d) for h in np.arange(1, 5.6, .75) for d in np.arange(0, 4.6, .75)]
    H = np.array(H, float) * z; few = np.linspace(.01, .99, 16); tops = []
    a, b, y, k = (v.ravel() for v in np.meshgrid(x0 + A, x1 + B, yc + np.arange(-26, 34, .4) * z, np.arange(len(H)), indexing='ij')); ok = (b - a > 8) & ~np.any([(y > t - 2.5) & (y < u + 2.5) for t, u in bands] + [np.zeros(len(y), bool)], axis=0);   # never on a staff
    a, b, y, k = a[ok], b[ok], y[ok], k[ok]
    s = np.concatenate([score(a[i:i + 40000], b[i:i + 40000], y[i:i + 40000], H[k[i:i + 40000], 0], H[k[i:i + 40000], 1], few) for i in range(0, len(a), 40000)]); f = np.linspace(.005, .995, 60)
    for i in np.argsort(s)[-10:]:
        dh = np.arange(-.5, .51, .25) * z; g = list(np.meshgrid(a[i] + np.arange(-2, 2.1, .5) * z, b[i] + np.arange(-2, 2.1, .5) * z, y[i] + np.arange(-.4, .41, .1), [0.] if point else H[k[i], 0] + dh, H[k[i], 1] + dh, indexing='ij')); g[3] = np.maximum(g[3], 0); t = score(*g, f); m = np.unravel_index(np.argmax(t), t.shape)
        if t[m] > best[0]: best = (float(t[m]),) + tuple(float(v[m]) for v in g)
    if best[0] < 0: return None
    s, a, b, y, hs, hb = best
    return None if s < .62 else [round(a - x0, 2), round(y - yc, 2), round(x1 - b, 2), round(s, 2)] + [round(h, 2) for h in ((hs, hb) if cresc else (hb, hs))]


def box(scan, x0, x1, y0, y1, z=1):
    """a printed frame with its left top corner in x0..x1, y0..y1: (x, y, width, height, score)"""
    ox, oy = int(x0 * Q), int(max(0, y0) * Q); A = scan[oy:int((y1 + 27 * z) * Q), ox:int((x1 + 45 * z) * Q)]; A = np.maximum(A, 0); best = (-9,)
    row = np.maximum(A[:-1], A[1:]); col = np.maximum(A[:, :-1], A[:, 1:]); R = np.pad(np.cumsum(row, 1), ((0, 0), (1, 0))); C = np.pad(np.cumsum(col, 0), ((1, 0), (0, 0)))
    ny, nx = int(y1 * Q) - oy, int((x1 - x0) * Q)
    sizes = [(w, h) for w in range(int(10 * z * Q), int(36 * z * Q), 2) for h in range(int(11 * z * Q), int(26 * z * Q), 2)]
    for turn in range(2):
        if turn: sizes = [(best[3] + i, best[4] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)] if best[0] > 0 else []
        for w, h in sizes:
            if ny + h + 1 > R.shape[0] or nx + w + 1 > C.shape[1] or ny + h >= C.shape[0]: continue
            hor = lambda dy: (R[dy:dy + ny, w:w + nx] - R[dy:dy + ny, :nx]) / w
            ver = lambda dx: (C[h:h + ny, dx:dx + nx] - C[:ny, dx:dx + nx]) / h
            t, b, l, r = hor(0), hor(h), ver(0), ver(w); s = np.minimum(np.minimum(t, b), np.minimum(l, r)) - .5 * (hor(5) + hor(h - 5) + ver(5) + ver(w - 5)) / 4; m = s.max()
            if m > best[0]: i = np.unravel_index(np.argmax(s), s.shape); best = (float(m), i[1], i[0], w, h)
    if len(best) < 5: return None
    s, x, y, w, h = best
    return ((x + ox + .5) / Q, (y + oy + .5) / Q, w / Q, h / Q, s) if s > .5 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); a = ap.parse_args()
    cfg = os.path.abspath(a.config); fp = os.path.join(os.path.dirname(cfg), 'fit.json')
    if os.path.exists(fp): os.remove(fp)                                         # measured afresh from LilyPond's own places
    song = E.Song(cfg); code, warn, bad = E.run(song, os.path.join(song.dir, 'ly', 'trace'), True)
    if code: sys.exit('\n'.join(bad))
    fit, lost = {}, []
    with ProcessPoolExecutor(5) as ex:
        for o in ex.map(lines, [(cfg, p['page']) for p in song.layout['pages']]): fit.update(o)
        for o in ex.map(brackets, [(cfg, k) for k in range(len(song.systems))]): fit.update(o)
    print('lines of words moved ' + ', '.join(f'{k[5:]} {v[0]:+.1f}' for k, v in fit.items() if k.startswith('line') and abs(v[0]) > 1)); json.dump(fit, open(fp, 'w')); song = E.Song(cfg); code, warn, bad = E.run(song, os.path.join(song.dir, 'ly', 'trace'), True)
    if code: sys.exit('\n'.join(bad))
    with ProcessPoolExecutor(5) as ex:
        spans = {}
        for o, l in ex.map(one_page, [(cfg, p['page']) for p in song.layout['pages']]):
            lost += l
            for k, v in o.items():
                if k.startswith('wedge'): spans.setdefault(k, []).extend(v)
                else: fit[k] = v
        for k, v in ex.map(wedge, [(cfg, k, v) for k, v in spans.items()]):
            if v: fit[k] = v
            else: lost.append((k, 0))
    box = [v for k, v in fit.items() if k.startswith('box')]
    for u, s in lost:                                                            # a box that isn't found goes where the others went
        if u.startswith('box') and box: fit[u] = [float(np.median([v[0] for v in box])), float(np.median([v[1] for v in box])), 0]
    ch = {}                                                                      # a line's chord symbols stand on one height
    for u, v in fit.items():
        if u.startswith('chord'): mi = song.index[u.split('|')[2]]; ch.setdefault(next(s['first'] for s in song.systems if s['first'] <= mi <= s['last']), []).append(v)
    for l in ch.values():
        y = float(np.median([v[1] for v in l]))
        for v in l: v[1] = y
    for u, s in lost:
        if u.startswith('chord'):
            mi = song.index[u.split('|')[2]]; l = ch.get(next(s['first'] for s in song.systems if s['first'] <= mi <= s['last']))
            if l: fit[u] = [float(np.median([v[0] for v in l])), l[0][1], 0]
    tx = {}                                                                      # page texts that share an edge or a centre keep it
    for u, v in fit.items():
        if u.startswith('text|'): _, pg, i, _ = u.split('|'); t = song.c['texts'][int(i)]; tx.setdefault((pg, t.get('align', 'l')), []).append((t['x'] + v[0], t['x'], v))
    for l in tx.values():
        l.sort(key=lambda a: a[0]); g = [[l[0]]]
        for a in l[1:]: (g[-1].append(a) if a[0] - g[-1][-1][0] < 2.5 else g.append([a]))
        for c in g:
            for a in c: a[2][0] = float(np.median([b[0] for b in c])) - a[1]
    json.dump(fit, open(fp, 'w'), indent=0, ensure_ascii=False); n = {}
    for k, v in fit.items(): n.setdefault(k.split('|')[0], []).append(v[0][3] if k.startswith('wedge') else v[-1 if k[:3] in ('tup', 'lin') else 2])
    print('found ' + ', '.join(f'{len(v)} {k} (median {np.median(v):.2f})' for k, v in sorted(n.items()))); print(f'{len(lost)} not found'); print('\n'.join(f'  {u}  {s}' for u, s in lost[:60]))


if __name__ == '__main__': main()
