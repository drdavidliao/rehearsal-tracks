#!/usr/bin/env python3
"""How a line opens: the room before and after clef, key and time signature, taken from the scan and written into engrave.json.

    python3 engrave/opening.py engrave.json [--dry] [--turns 3]

Each clef, key accidental and time digit is looked for by its own shape on the scan and in ly/score.pdf, at the same staff and bar.
The median difference moves the spacing keys (clef_x clef_key key_step key_time clef_time bar_time bar_key), then the song is
engraved again, until nothing moves by a tenth of a point. Run it after engrave.py has drawn the song once."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E                                                             # noqa: E402
from columns import DPI, ncc, template                                          # noqa: E402
from measure import page_image, rotate                                          # noqa: E402
Q = DPI / 72
SHARPS, FLATS = (4, 1, 5, 2, -1, 3, 0), (0, 3, -1, 2, -2, 1, -3)                # half spaces above the middle line, treble


def wanted(song, s):
    """[(what, staff index, glyph, half spaces above the middle line, x to look from, to)] of one system"""
    out = []
    for i, sid in enumerate(s['show']):
        st = next(t for t in song.staves if t['id'] == sid); v = st['voices'][0]; at = song.parts[v[0]]['attrs']; clef = song.clef_at(v, s['first'], 0); bass = clef.startswith('bass'); x0 = s['x0']; sp = song.ss
        g, pos = ('fClef', 2) if bass else ('gClef8vb' if clef == 'treble_8' and sid not in song.c.get('plain_clef', []) else 'gClef', -2)
        out.append(('clef', i, g, pos, x0 - 1, x0 + 3 * sp)); first = s['bars'][0]; end = min([a[1] for a in first.get('at', [])] or [x0 + 22 * sp])
        key = [a[4] for a in at if a[2] == 'key' and (a[0], a[1]) <= (s['first'], 0)]; n = key[-1] if key else 0
        for k in range(abs(n)): out.append((f'key{k}', i, 'accidentalSharp' if n > 0 else 'accidentalFlat', (SHARPS if n > 0 else FLATS)[k] - (2 if bass else 0), x0 + 2.5 * sp, end))
        for m, p, kind, _, val in at:
            if kind != 'time' or p or not s['first'] <= m <= s['last'] or val[2] in ('common', 'cut'): continue
            if m == s['first']: a, b, w = x0 + 3 * sp, end, 'time'
            else: b0 = s['bars'][m - s['first'] - 1]['xb']; a, b, w = b0, b0 + 4.5 * sp, 'bartime'
            for d, y in ((val[0], 2), (val[1], -2)):
                if len(d) == 1: out.append((w, i, f'timeSig{d}', y, a, b))
        for m, p, kind, _, val in at:
            if kind == 'key' and not p and s['first'] < m <= s['last'] and val: b0 = s['bars'][m - s['first'] - 1]['xb']; out.append(('barkey', i, 'accidentalSharp' if val > 0 else 'accidentalFlat', (SHARPS if val > 0 else FLATS)[0] - (2 if bass else 0), b0, b0 + 5 * sp))
    return out


def system(a):
    cfg, k = a; song = E.Song(cfg); s = song.systems[k]; pg = next(p for p in song.layout['pages'] if p['page'] == s['page']); p0 = song.systems[0]['page']; sp = song.ss * Q; res = []
    pics = [(255 - im.clip(0, 255)) / 255 for im in (rotate(page_image(os.path.join(song.dir, song.c['pdf']), s['page'] + 1, DPI), pg['angle'])[0], page_image(os.path.join(song.dir, 'ly', 'score.pdf'), s['page'] - p0 + 1, DPI))]
    for what, i, g, pos, x0, x1 in wanted(song, s):
        top, bot = s['staves'][i]; mid = (top + bot) / 2 * Q; got = []
        for im in pics:
            v = ncc(im, template(g, pos, sp, True), mid - pos * sp / 2, max(0, int(x0 * Q)), int(x1 * Q)); n = int(np.argmax(v)); got.append((int(x0 * Q) + n, float(v[n])))
        res.append((what, (got[0][0] - got[1][0]) / sp, got[0][1], got[1][1], song.numbers[s['first']], s['show'][i]))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--dry', action='store_true'); ap.add_argument('--turns', type=int, default=3); a = ap.parse_args(); cfg = os.path.abspath(a.config)
    for turn in range(a.turns):
        song = E.Song(cfg); by = {}
        with ProcessPoolExecutor(6) as ex:
            for r in ex.map(system, [(cfg, k) for k in range(len(song.systems))]):
                for w, d, s1, s2, *where in r:
                    if s1 > .5 and s2 > .5: by.setdefault(w, []).append(d)
        m = {w: float(np.median(v)) for w, v in by.items()}; print('  '.join(f'{w} {v:+.2f} ({len(by[w])}, spread {np.percentile(by[w], 90) - np.percentile(by[w], 10):.2f})' for w, v in sorted(m.items())))
        c = json.load(open(cfg)); g = lambda k: c.get(k, E.DEFAULT[k]); n = sum(w.startswith('key') for w in m); ch = {}
        cl = m.get('clef', 0); ch['clef_x'] = cl
        if n: ch['clef_key'] = m['key0'] - cl
        if n > 1: ch['key_step'] = (m[f'key{n - 1}'] - m['key0']) / (n - 1) / E_ADV['s' if any(a[2] == 'key' and a[4] > 0 for p in song.parts.values() for a in p['attrs']) else 'f']
        if 'time' in m: ch['key_time' if n else 'clef_time'] = m['time'] - (m.get(f'key{n - 1}', cl) if n else cl)
        if 'bartime' in m: ch['bar_time'] = m['bartime']
        if 'barkey' in m: ch['bar_key'] = m['barkey']
        if a.dry or max(abs(v) for v in ch.values()) * song.ss < .12: break
        for k, v in ch.items(): c[k] = round(g(k) + v, 3)
        json.dump(c, open(cfg, 'w'), indent=1, ensure_ascii=False); print('   ' + ' '.join(f'{k}={c[k]}' for k in ch)); code, warn, bad = E.run(E.Song(cfg), os.path.join(song.dir, 'ly', 'score')); print('\n'.join(bad))


E_ADV = {'s': 0.0, 'f': 0.0}
def _adv():
    from fontTools.ttLib import TTFont
    f = TTFont('/Library/Fonts/FinaleMaestro.otf'); cm, gs = f.getBestCmap(), f.getGlyphSet()
    for k, n in (('s', 'accidentalSharp'), ('f', 'accidentalFlat')): E_ADV[k] = gs[cm[E.GLYPHS[n]]].width / 250


if __name__ == '__main__': _adv(); main()
