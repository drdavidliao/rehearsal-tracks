#!/usr/bin/env python3
"""Which way each stem goes on the scan and where it ends, and which notes are beamed together -> stems.json, beams.json (run after columns.py; engrave.py reads it).

    python3 engrave/stems.py engrave.json

From a note's outer head the ink is followed up on the head's right side and down on its left; the longer unbroken run is the stem,
and its end (through the beam, if there is one) is kept in staff spaces above the middle line. A file made by playing or reading in
often has stems the print hasn't; the print decides."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E, merge as G, musicxml as M                                             # noqa: E402
from columns import MID, DPI                                                    # noqa: E402
from measure import page_image, rotate                                          # noqa: E402


def run_length(dark, x0, x1, y, d):
    """longest unbroken run of ink from row y in direction d over the columns x0..x1 (one light row is let pass)"""
    best = 0
    for x in range(max(0, x0), min(dark.shape[1], x1 + 1)):
        n = y; miss = 0; last = y
        while 0 <= n < dark.shape[0] and miss < 2:
            if dark[n, x]: last = n; miss = 0
            else: miss += 1
            n += d
        best = max(best, abs(last - y))
    return best


def system(a):
    cfg, k, whole = a; song = E.Song(cfg, not whole); s = song.systems[k]; pg = next(p for p in song.layout['pages'] if p['page'] == s['page']); q = DPI / 72; sp = song.ss * q; out = {}
    img, _ = rotate(page_image(os.path.join(song.dir, song.c['pdf']), s['page'] + 1, DPI), pg['angle']); dark = img < 140
    for b in s['bars']:
        mi = song.index[str(b['num'])]; at = {p: x for p, x, _ in b.get('at', [])}
        for i, sid in enumerate(s['show']):
            st = next(t for t in song.staves if t['id'] == sid); mid = sum(s['staves'][i]) / 2 * q
            for vi, v in enumerate(st['voices']):
                clefs = [c for c in song.parts[v[0]]['attrs'] if c[2] == 'clef' and c[3] == v[1]]
                for e in song.bars_of(v)[mi]:
                    if e.rest or e.hidden or e.grace or getattr(e, 'ghost', None) or M.TYPES[e.type] == 1 or str(e.pos) not in at: continue
                    clef = [c[4] for c in clefs if (c[0], c[1]) <= (mi, e.pos)][-1]; ps = sorted(p['octave'] * 7 + 'cdefgab'.index(p['step']) - MID[clef] for p in e.pitches); X = at[str(e.pos)] * q
                    far = 1.3 if any(b - a == 1 for a, b in zip(ps, ps[1:])) or len(st['voices']) > 1 else 0; r = {}
                    for d, p, side in ((-1, ps[-1], 1.27), (1, ps[0], 0)):                  # up from the top head's right, down from the bottom head's left
                        y = mid - p * sp / 2; y0 = int(round(y + d * .12 * sp)); w = [0] + ([far] if far else []) + ([-far] if far else [])
                        r[d] = max((run_length(dark, int(X + (side + o) * sp - .28 * sp), int(X + (side + o) * sp + .28 * sp), y0, d) / sp + .12 - (.4 if o else 0), -p / 2 * d) for o in w)
                    up, dn = (0 if v > (6 if len(st['voices']) > 1 else 9.5) else v for v in (r[-1][0], r[1][0]))                     # longer than any stem: another voice's stem, or a barline
                    other = any(o is not e and not o.rest and not o.hidden and o.pos == e.pos for u in st['voices'] if u != v for o in song.bars_of(u)[mi])
                    if whole:
                        if len(getattr(e, 'parts', [])) > 1: out[f"{sid}|{vi}|{song.numbers[mi]}|{E.frac(e.pos)}"] = [round(up, 2), round(dn, 2)]
                        continue
                    if max(up, dn) < 1.6: continue
                    d = 'up' if up > dn else 'down'; length = max(up, dn); p = ps[-1] if d == 'up' else ps[0]
                    if e.stem in ('up', 'down') and (min(up, dn) > 2.4 or other): d = e.stem; length = up if d == 'up' else dn; p = ps[-1] if d == 'up' else ps[0]
                    if length < 1.6: continue                                          # hidden among the other voice's notes: the file's stem, LilyPond's length
                    out[f"{sid}|{vi}|{song.numbers[mi]}|{E.frac(e.pos)}"] = [d, round(length, 2), round(p / 2 + (length if d == 'up' else -length), 2), e.stem]
            if whole: continue
            for vi, v in enumerate(st['voices']):                                    # is there a beam from this note to the next
                evs = [e for e in song.bars_of(v)[mi] if not e.grace and not getattr(e, 'ghost', None)]
                for e, n in list(zip(evs, evs[1:])) + [(a, b) for a, r, b in zip(evs, evs[1:], evs[2:]) if r.rest and r.dur <= .5 and not a.rest and not b.rest]:      # the next note, or the one after a short rest
                    a, b = (out.get(f"{sid}|{vi}|{song.numbers[mi]}|{E.frac(x.pos)}") for x in (e, n))
                    if not a or not b or M.TYPES[e.type] < 8 or M.TYPES[n.type] < 8 or a[0] != b[0] or e.rest or n.rest: continue
                    X = [at[str(x.pos)] * q + (1.22 * sp if a[0] == 'up' else 0.06 * sp) for x in (e, n)]; f = np.linspace(.12, .88, 60); best = 0; sg = 1 if a[0] == 'up' else -1
                    for d0 in np.arange(-1.5, 1.55, .15):
                        for d1 in np.arange(-1.5, 1.55, .15):
                            y0, y1 = (mid - (t[2] + d * 1 - sg * .25) * sp for t, d in ((a, d0), (b, d1))); xs = (X[0] + (X[1] - X[0]) * f).astype(int); ys = y0 + (y1 - y0) * f
                            best = max(best, float(np.mean([dark[np.clip((ys + o * sp).astype(int), 0, dark.shape[0] - 1), np.clip(xs, 0, dark.shape[1] - 1)].mean() for o in (-.15, 0, .15)])))
                    out[f"beam|{sid}|{vi}|{song.numbers[mi]}|{E.frac(e.pos)}"] = [round(best, 2), e.beam in ('begin', 'continue') and n.beam in ('continue', 'end')]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); a = ap.parse_args()
    cfg = os.path.abspath(a.config); fb = os.path.join(os.path.dirname(cfg), 'beams.json'); out = {}; sp = []
    if os.path.exists(fb): os.remove(fb)                                           # the beams are compared with the file's own
    song = E.Song(cfg, False)
    with ProcessPoolExecutor(5) as ex:
        if any(st.get('merge') for st in song.staves):                            # first: where do the parts that share a staff have a stem each
            both = {}
            for o in ex.map(system, [(cfg, k, True) for k in range(len(song.systems))]): both.update(o)
            for st in song.staves:
                if st.get('merge'):
                    for mi, evs in enumerate(song.bars_of(st['voices'][0])):
                        for g in G.groups(evs):
                            m = [(e, both.get(f"{st['id']}|0|{song.numbers[mi]}|{E.frac(e.pos)}")) for e in g]; m = [(e, v) for e, v in m if v]
                            if m and sum(min(v) > 2 for _, v in m) > len(m) / 2: sp += [f"{st['id']}|{song.numbers[mi]}|{e.pos}" for e, _ in m]
            json.dump(sp, open(os.path.join(song.dir, 'split.json'), 'w'), indent=0); print(f'{len(sp)} moments where parts on one staff have a stem each: ' + ' '.join(dict.fromkeys('|'.join(x.split('|')[:2]) for x in sp)))
        for o in ex.map(system, [(cfg, k, False) for k in range(len(song.systems))]): out.update(o)
    bm = {k[5:]: out.pop(k) for k in list(out) if k.startswith('beam|')}; ch = {k: v[0] > .9 for k, v in bm.items() if (v[0] > .9) != v[1] and not .55 < v[0] <= .9}; un = [(k, v) for k, v in bm.items() if (v[0] > .9) != v[1] and .45 < v[0] <= .9]
    json.dump(ch, open(os.path.join(song.dir, 'beams.json'), 'w'), indent=0); print(f'{len(bm)} places between short notes: the print beams {sum(ch.values())} that the file parts and parts {sum(not v for v in ch.values())} that it beams' + ''.join(f'\n   {k} {v}' for k, v in list(ch.items())[:40]) + ''.join(f'\n   unsure: {k} {v}' for k, v in un[:40]))
    json.dump(out, open(os.path.join(song.dir, 'stems.json'), 'w'), indent=0)
    odd = [(k, v) for k, v in out.items() if v[3] and v[3] != v[0]]; l = np.array([v[1] for v in out.values()])
    print(f'{len(out)} stems; length median {np.median(l):.2f}, 5th to 95th percentile {np.percentile(l, 5):.2f} to {np.percentile(l, 95):.2f}; {len(odd)} go the other way than the file says')
    for k, v in odd[:25]: print('  ', k, v)


if __name__ == '__main__': main()
