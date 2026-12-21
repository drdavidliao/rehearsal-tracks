#!/usr/bin/env python3
"""Does the print have the notes and accidentals that the MusicXML has? (run after columns.py)

    python3 engrave/against_scan.py engrave.json

Every notehead is looked for at its own height and one to three steps above and below: a better likeness elsewhere, where the file has
no note, is a wrong pitch or a misread one. Left of every head the print is searched for a sharp, flat or natural: one the file hasn't,
or one the print hasn't, is listed. Every line is a place to look at, not a verdict. It can't see: notes the file leaves out
altogether far from any column, and octave signs."""
import argparse, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E, musicxml as M                                             # noqa: E402
from columns import DPI, MID, ncc, template                                     # noqa: E402
from measure import page_image, rotate                                          # noqa: E402
ACC = {'sharp': 'accidentalSharp', 'flat': 'accidentalFlat', 'natural': 'accidentalNatural'}; NOTE = 'cdefgab'


def system(a):
    cfg, k = a; song = E.Song(cfg); s = song.systems[k]; pg = next(p for p in song.layout['pages'] if p['page'] == s['page']); q = DPI / 72; sp = song.ss * q; out = []
    img, _ = rotate(page_image(os.path.join(song.dir, song.c['pdf']), s['page'] + 1, DPI), pg['angle']); ink = (255 - img.clip(0, 255)) / 255
    for b in s['bars']:
        mi = song.index[str(b['num'])]; at = {p: x * q for p, x, _ in b.get('at', [])}
        for i, sid in enumerate(s['show']):
            st = next(t for t in song.staves if t['id'] == sid); mid = sum(s['staves'][i]) / 2 * q; here = {}
            for v in st['voices']:
                clefs = [c for c in song.parts[v[0]]['attrs'] if c[2] == 'clef' and c[3] == v[1]]
                for e in song.bars_of(v)[mi]:
                    if e.rest or e.hidden or e.grace or getattr(e, 'ghost', None) or str(e.pos) not in at: continue
                    m = MID[[c[4] for c in clefs if (c[0], c[1]) <= (mi, e.pos)][-1]]; l = M.TYPES[e.type]
                    for p in e.pitches: here.setdefault(str(e.pos), []).append((p['octave'] * 7 + NOTE.index(p['step']) - m, p, l, m))
            for pos, notes in here.items():
                X = at[pos]; taken = {n[0] for n in notes}
                for h, p, l, m in notes:
                    n = 'noteheadXBlack' if p['head'] == 'x' else 'noteheadWhole' if l == 1 else 'noteheadHalf' if l == 2 else 'noteheadBlack'
                    like = lambda hh: max(float(ncc(ink, template(n, hh, sp, True), mid - hh * sp / 2, max(8, int(X + d * sp - .3 * sp)), int(X + d * sp + .3 * sp)).max()) for d in ((0, 1.2, -1.2) if len(notes) > 1 else (0,)))
                    own = like(h); name = p['step'] + str(p['octave']); where = (song.numbers[mi], pos, sid, name)
                    best = max(((like(h + d), d) for d in (-3, -2, -1, 1, 2, 3) if h + d not in taken), default=(0, 0))
                    if best[0] > own + .1 and best[0] > .6: o = h + best[1] + m; out.append(where + (f"the print looks like {NOTE[o % 7]}{o // 7} ({best[0]:.2f} against {own:.2f})",))
                    elif own < .5: out.append(where + (f'no notehead found ({own:.2f})',))
                    sc = {}
                    for w, g in ACC.items(): sc[w] = float(ncc(ink, template(g, h, sp, True), mid - h * sp / 2, max(8, int(X - 3.6 * sp if len(notes) > 1 else X - 2.4 * sp)), int(X - .9 * sp)).max())
                    w = max(sc, key=sc.get); has = p['acc'] if p['acc'] in ACC else None
                    near = [x[1]['acc'] for x in notes if x[0] != h and abs(x[0] - h) < 2]
                    if has and sc[has] < .55: out.append(where + (f'the file has a {has} the print may not have ({sc[has]:.2f})',))
                    if not has and sc[w] > .78 and w not in near: out.append(where + (f'the print may have a {w} ({sc[w]:.2f})',))
                    elif has and w != has and sc[w] > sc[has] + .15: out.append(where + (f'the print looks like a {w} ({sc[w]:.2f} against {sc[has]:.2f} for {has})',))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); a = ap.parse_args(); cfg = os.path.abspath(a.config); song = E.Song(cfg)
    with ProcessPoolExecutor(5) as ex: res = [r for o in ex.map(system, [(cfg, k) for k in range(len(song.systems))]) for r in o]
    print(f'{len(res)} places to look at')
    for r in res: print(f'  bar {r[0]} at {r[1]}: {r[2]} {r[3]}: {r[4]}')


if __name__ == '__main__': main()
