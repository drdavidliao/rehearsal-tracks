#!/usr/bin/env python3
"""Does each beam lie where the print's does? Beams that stand off are measured on the scan -> beam_at.json (run after engrave.py; engrave.py reads it).

    python3 engrave/beams.py engrave.json [--write]

Every beam of ly/score.pdf is a filled four-cornered shape. Its middle line is moved, each end by itself, up to two staff spaces either way
over the scan; the best place is the one with ink along the line and paper beside it. More than `--off` spaces from where it is drawn, it is
listed as  staff|voice|bar|position: left end, right end  (staff spaces above the middle line). --write adds those to beam_at.json; engrave
again and run it again until none is left. What it can't see: a beam it has no shape for (missing, or of one voice too many): compare the pages."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pdfplumber
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E, musicxml as M                                                        # noqa: E402
from measure import page_image, rotate                                                    # noqa: E402
DPI = 216


def page(a):
    cfg, n, off = a; song = E.Song(cfg); pg = song.layout['pages'][n]; q = DPI / 72; ss = song.ss; out = []; first = song.systems[0]['page']
    with pdfplumber.open(os.path.join(song.dir, 'ly', 'score.pdf')) as d:
        pp = d.pages[pg['page'] - first]; H = float(pp.height)
        shapes = [[(x, y) for x, y in o['pts']] for o in pp.rects + pp.curves if o.get('fill') and len(o.get('pts', [])) in (4, 5) and o['width'] > 1.2 * ss and o['height'] > .3 * ss]
    img, _ = rotate(page_image(os.path.join(song.dir, song.c['pdf']), pg['page'] + 1, DPI), pg['angle']); dark = (img < 150).astype(float)
    for pts in shapes:
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); l = [p[1] for p in pts if p[0] - x0 < 1]; r = [p[1] for p in pts if x1 - p[0] < 1]
        if len(l) < 2 or len(r) < 2 or not .3 < (max(l) - min(l)) / ss < .65: continue
        yl, yr = (max(l) + min(l)) / 2, (max(r) + min(r)) / 2; mid = (yl + yr) / 2
        s, i = min(((s, i) for s in song.systems if s['page'] == pg['page'] for i in range(len(s['staves']))), key=lambda t: abs(sum(t[0]['staves'][t[1]]) / 2 - mid)); st = next(t for t in song.staves if t['id'] == s['show'][i]); c = sum(s['staves'][i]) / 2
        best = None
        for b in s['bars']:
            at = {p: x for p, x, _ in b.get('at', [])}
            for k, v in enumerate(st['voices']):
                for e in song.bars_of(v)[song.index[str(b['num'])]]:
                    if e.beam == 'begin' and not e.grace and str(e.pos) in at:
                        for side in (0, 1.22):
                            dx = abs(at[str(e.pos)] + side * ss - x0)
                            if dx < 1.2 * ss and (best is None or dx < best[0]): best = (dx, f"{st['id']}|{k}|{b['num']}|{E.frac(e.pos)}")
        if not best: continue
        f = np.linspace(.08, .92, max(40, int((x1 - x0) * q / 2))); xs = ((x0 + (x1 - x0) * f) * q).astype(int); G = np.arange(-2, 2.01, .1); ink = {}
        def look(a, b):
            ys = (yl + a * ss + (yr + b * ss - yl - a * ss) * f) * q; g = lambda o: dark[np.clip((ys + o * ss * q).astype(int), 0, dark.shape[0] - 1), np.clip(xs, 0, dark.shape[1] - 1)]
            return min(g(-.14).mean(), g(0).mean(), g(.14).mean()) - .5 * (g(-.48).mean() + g(.48).mean()) / 2
        sc = np.array([[look(a, b) for b in G] for a in G]); here = sc[18:23, 18:23].max(); u, w = np.unravel_index(sc.argmax(), sc.shape)
        if max(abs(G[u]), abs(G[w])) > off and sc[u, w] > here + .12: out.append((best[1], round((c - yl) / ss - G[u], 2), round((c - yr) / ss - G[w], 2), round((c - yl) / ss, 2), round((c - yr) / ss, 2), round(float(sc[u, w]), 2), pg['page'] + 1))
    return out, len(shapes)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--write', action='store_true'); ap.add_argument('--off', type=float, default=.35); a = ap.parse_args()
    cfg = os.path.abspath(a.config); song = E.Song(cfg); fp = os.path.join(song.dir, 'beam_at.json'); old = json.load(open(fp)) if os.path.exists(fp) else {}; new = {}; n = 0
    with ProcessPoolExecutor(min(6, os.cpu_count())) as ex:
        for r, k in ex.map(page, [(cfg, i, a.off) for i in range(len(song.layout['pages']))]):
            n += k
            for key, y0, y1, d0, d1, sc, p in r:
                if key not in new or sc > new[key][2]: new[key] = (y0, y1, sc)
                print(f'  page {p}: {key}: {y0:+.2f} {y1:+.2f}  (drawn {d0:+.2f} {d1:+.2f}; {sc})')
    print(f'{n} beams looked at, {len(new)} off their place')
    if a.write: old.update({k: v[:2] for k, v in new.items()}); json.dump(old, open(fp, 'w'), indent=1); print('beam_at.json written')


if __name__ == '__main__': main()
