#!/usr/bin/env python3
"""Where the scan puts every note and rest of the MusicXML: found at the height its pitch gives, bar by bar -> layout.json ("cols").

    python3 engrave/columns.py engrave.json [--report]

For each bar the moments must run left to right; the places that fit the print best over all staves are kept (dynamic programming).
Each note also gets a score (how like a notehead the print is there): --report lists the weak ones, which are either a fault of
the scan or a note the file has and the page doesn't."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E, musicxml as M                                             # noqa: E402
from measure import page_image, rotate                                          # noqa: E402
DPI = 300; FONT = '/Library/Fonts/FinaleMaestro.otf'
MID = {'treble': 34, 'treble_8': 27, 'treble^8': 41, 'bass': 22, 'bass_8': 15}      # diatonic number of the middle line (c0 = 0)
RESTY = {'whole': -1, 'half': 0}


def template(name, pos, sp, lines, _c={}):
    """(window, origin x): a glyph with its staff lines, as ink 0..1; pos = half spaces above the middle line"""
    key = (name, pos, round(sp, 2), lines)
    if key not in _c:
        f = ImageFont.truetype(FONT, int(round(4 * sp))); x0, y0, x1, y1 = f.getbbox(chr(E.GLYPHS[name]), anchor='ls'); m = int(sp * .25)
        W, H = x1 - x0 + 2 * m, y1 - y0 + 2 * m; im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
        d.text((m - x0, m - y0), chr(E.GLYPHS[name]), font=f, fill=255, anchor='ls')
        a = np.asarray(im).astype(np.float32) / 255; base = m - y0                   # row of the glyph's own zero line
        for k in range(-4, 5, 2) if lines else ():
            y = int(round(base + (pos - k) * sp / 2))
            if 0 <= y < H: a[max(0, y - 1):y + 1] = 1
        for k in (range(6, pos + 1, 2) if pos > 5 else range(-6, pos - 1, -2) if pos < -5 else ()):
            y = int(round(base + (pos - k) * sp / 2))
            if 0 <= y < H: a[max(0, y - 1):y + 1] = 1
        a = a - a.mean(); _c[key] = (a / np.sqrt((a * a).sum()), m - x0 + x0, base, m)
    return _c[key]


def ncc(ink, t, row, x0, x1):
    """likeness of the print to the template whose zero line is on `row`, for left edges x0..x1 (best of one pixel up or down)"""
    T, _, base, m = t; h, w = T.shape; best = None
    for dy in (-2, -1, 0, 1, 2):
        y = int(round(row)) - base + dy; a = ink[max(0, y):y + h, x0 - m:x1 - m + w]
        if a.shape[0] < h or a.shape[1] < w + 1: return np.zeros(max(1, x1 - x0))
        c = np.cumsum(np.pad(a, ((0, 0), (1, 0))), 1); s = (c[:, w:] - c[:, :-w]).sum(0); c2 = np.cumsum(np.pad(a * a, ((0, 0), (1, 0))), 1); s2 = (c2[:, w:] - c2[:, :-w]).sum(0)
        num = sum(np.correlate(a[r], T[r], 'valid') for r in range(h)); v = num / np.sqrt(np.maximum(s2 - s * s / (h * w), 1e-3))
        best = v if best is None else np.maximum(best, v)
    return best[:x1 - x0]


def system(args):
    cfg, k = args; song = E.Song(cfg); s = song.systems[k]; pdf = os.path.join(song.dir, song.c['pdf']); pg = next(p for p in song.layout['pages'] if p['page'] == s['page'])
    img, _ = rotate(page_image(pdf, s['page'] + 1, DPI), pg['angle']); ink = (255 - img.clip(0, 255)) / 255; q = DPI / 72; sp = song.ss * q; out = []
    for b in s['bars']:
        mi = song.index[str(b['num'])]; on = {}
        for i, sid in enumerate(s['show']):
            st = next(t for t in song.staves if t['id'] == sid); top, bot = s['staves'][i]; mid = (top + bot) / 2 * q
            for v in st['voices']:
                clefs = [a for a in song.parts[v[0]]['attrs'] if a[2] == 'clef' and a[3] == v[1]]
                for e in song.bars_of(v)[mi]:
                    if e.hidden or e.mrest or e.grace or getattr(e, 'ghost', None): continue
                    clef = [c[4] for c in clefs if (c[0], c[1]) <= (mi, e.pos)][-1]
                    if e.rest:
                        n = {'whole': 'restWhole', 'half': 'restHalf', 'quarter': 'restQuarter', 'eighth': 'rest8th', '16th': 'rest16th', '32nd': 'rest32nd'}[e.type]
                        on.setdefault(e.pos, []).append((n, 2 if n == 'restWhole' else 0, mid, sid, 'rest', len(st['voices']) > 1)); continue
                    for p in e.pitches:
                        pos = p['octave'] * 7 + 'cdefgab'.index(p['step']) - MID[clef]; l = M.TYPES[e.type]
                        n = ('noteheadXHalf' if l == 2 else 'noteheadXBlack') if p['head'] == 'x' else 'noteheadWhole' if l == 1 else 'noteheadHalf' if l == 2 else 'noteheadBlack'
                        on.setdefault(e.pos, []).append((n, pos, mid, sid, p['step'] + str(p['octave']), False))
        ms = sorted(on)
        if not ms: continue
        lo, hi = int(b['xa'] * q + sp * .3), int(b['xb'] * q - sp * .6); rows = []; each = []
        for m in ms:
            sc = np.zeros(hi - lo); al = []
            for n, pos, mid, sid, nm, loose in on[m]:
                r = max((ncc(ink, template(n, pp, sp, True), mid - pp * sp / 2, lo, hi) for pp in ((pos, pos + 2, pos - 2, pos + 4, pos - 4) if loose else (pos,))), key=lambda v: v.max())
                al.append(r); h = int(1.15 * sp)                       # a head a second away from another sits to the right of the column
                if any(o[3] == sid and o is not (n, pos, mid, sid, nm, loose) and o[4] != 'rest' and nm != 'rest' and abs(o[1] - pos) == 1 for o in on[m]): r = np.maximum(r, np.concatenate([r[h:], np.zeros(h)]) - .04)
                sc += np.maximum(0, r - .3)
            rows.append(sc); each.append(al)
        # left to right, at least most of a head apart; a gentle pull towards even spread decides only where the print says nothing
        W = hi - lo; gap = int(sp * .95); L = float(song.lengths[mi]); D = []; P = []
        for n, (m, sc) in enumerate(zip(ms, rows)):
            sc = sc - 1e-5 * np.abs(np.arange(W) - W * float(m) / L)
            if n: best = np.maximum.accumulate(D[-1]); arg = np.maximum.accumulate(np.where(D[-1] >= best, np.arange(W), 0)); sh = np.full(W, -1e9); sh[gap:] = best[:-gap]; pa = np.zeros(W, int); pa[gap:] = arg[:-gap]; D.append(sc + sh); P.append(pa)
            else: D.append(sc); P.append(None)
        x = int(np.argmax(D[-1])); xs = [x]
        for n in range(len(ms) - 1, 0, -1): x = int(P[n][x]); xs.append(x)
        xs.reverse()
        for m, x, al in zip(ms, xs, each):
            w = int(sp * .12); notes = [(float(a[max(0, x - w):x + w + 1].max()), o[3], o[4]) for a, o in zip(al, on[m])]
            # a head pushed aside by a second sits a head's width off
            far = int(sp * 1.45); notes = [(max(v, float(a[max(0, x - far):x + far].max()) - .05) if v < .6 else v, st, nm) for (v, st, nm), a in zip(notes, al)]
            out.append((mi, str(m), (x + lo) / q, notes))
            for sid in {o[3] for o in on[m]}:                                  # two voices a second apart: is the upper head left or right of the lower
                st = next(t for t in song.staves if t['id'] == sid); hs = [(v, o, a) for a, o in zip(al, on[m]) if o[3] == sid and o[4] != 'rest' for v, w2 in enumerate(st['voices']) if any(e.pos == m and any(p['step'] + str(p['octave']) == o[4] for p in e.pitches) for e in song.bars_of(w2)[mi])]
                for (v1, o1, a1) in hs:
                    for (v2, o2, a2) in hs:
                        if v1 != v2 and o1[1] - o2[1] == 1:
                            z0, z1 = max(0, x - far), x + far; p1, p2 = a1[z0:z1], a2[z0:z1]; best = max(((float(p1[i]) + float(p2[j]), (i - j) / sp) for i in range(len(p1)) for j in range(len(p2)) if .8 * sp < abs(i - j) < 1.6 * sp), default=None)
                            if best and best[0] > 1.0: out.append((mi, str(m), None, [sid, v1, v2, round(best[1], 2)]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--report', type=float, nargs='?', const=.6); a = ap.parse_args()
    cfg = os.path.abspath(a.config); song = E.Song(cfg); by = {}; vals = []; sec = {}
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(system, [(cfg, k) for k in range(len(song.systems))]):
            for mi, m, x, notes in r:
                if x is None: sec.setdefault(mi, []).append([m] + notes); continue
                by.setdefault(mi, []).append([m, round(x, 2), round(max(n[0] for n in notes), 2)]); vals += [(v, song.numbers[mi], m, st, nm) for v, st, nm in notes]
    for p in song.layout['pages']:
        for s in p['systems']:
            for b in s['bars']: b['at'] = by.get(song.index[str(b['num'])], []); b['sec'] = sec.get(song.index[str(b['num'])], [])
    json.dump(song.layout, open(os.path.join(song.dir, song.c['layout']), 'w'), indent=0)
    v = np.array([x[0] for x in vals]); t = a.report or .6
    print(f'{len(v)} notes and rests looked for; likeness median {np.median(v):.2f}, 5th percentile {np.percentile(v, 5):.2f}; {int((v < t).sum())} under {t}')
    for x in sorted(x for x in vals if x[0] < t)[:60]: print(f'  bar {x[1]} at {x[2]}: {x[3]} {x[4]}  {x[0]:.2f}')


if __name__ == '__main__': main()
