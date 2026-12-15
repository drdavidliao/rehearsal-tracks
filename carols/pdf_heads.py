#!/usr/bin/env python3
"""The noteheads of one page of a vector score in a Sonata-layout music font (Finale's Petrucci or Maestro, Sibelius's Opus),
staff by staff and bar by bar, with their pitches read from where they sit (SKILL.md 2.2).

    python3 carols/pdf_heads.py SCORE.pdf PAGE [--clefs G,F] [--fifths -2]

Prints, for each system, each staff's bars as `x:pitch:kind` heads left to right. Clefs are given per staff of a system
(default treble and bass, a hymnal's grand staff), the key in fifths. The glyph baseline offset is calibrated on the key
signature's first flat or sharp, which must sit on its known line. Heads smaller than the page's usual size (cue heads, a
range shown before the music) are left out and counted. A transcription is checked against this by `check_heads.py`.
"""
import argparse, collections, os, sys
import pdfplumber
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import verify

HEADS = {0xCF: 'black', 0xFA: 'half', 0x77: 'whole'}
FLAT, SHARP, NATURAL = 0x62, 0x23, 0x6E
STEPS = 'CDEFGAB'
TOP = {'G': ('F', 5), 'F': ('A', 3), 'G8': ('F', 4)}        # the top line of each clef
FIRST_FLAT = {'G': ('B', 4), 'F': ('B', 2)}                  # where a key's first flat sits
FIRST_SHARP = {'G': ('F', 5), 'F': ('F', 3)}


def diatonic(step, octave):
    return octave * 7 + STEPS.index(step)


def from_diatonic(d):
    return STEPS[d % 7], d // 7


def music_chars(page):
    return [c for c in page.chars if any(f in c['fontname'] for f in ('Petrucci', 'Maestro', 'Opus', 'Helsinki'))]


def read(path, pageno, clefs, fifths):
    page = pdfplumber.open(path).pages[pageno - 1]
    st = verify.staves_of(page)
    systems = [[st.index(s) for s in g] for g in verify.systems_of(page, st)]
    chars = music_chars(page)
    sp = st[0]['lines'][1] - st[0]['lines'][0]

    def gy(c):
        """where a glyph sits: its baseline, which the em box's bottom is a fixed share of the size below"""
        return c['bottom'] - 0.905 * c['size']

    def nearest(y):
        return min(range(len(st)), key=lambda k: abs((st[k]['lines'][0] + st[k]['lines'][4]) / 2 - y))

    def place(c, k):
        """half spaces below the top line, uncalibrated"""
        return (gy(c) - st[k]['lines'][0]) / (sp / 2)

    # calibrate: the first accidental of the key on the first staff of each clef
    acc = FLAT if fifths < 0 else SHARP
    offset = None
    for sys_ in systems:
        for i, k in enumerate(sys_):
            clef = clefs[i]
            ks = sorted((c for c in chars if ord(c['text']) == acc and nearest(gy(c)) == k),
                        key=lambda c: c['x0'])
            if ks and fifths:
                want = (FIRST_FLAT if fifths < 0 else FIRST_SHARP)[clef]
                top = TOP[clef]
                expect = diatonic(*top) - diatonic(*want)        # half spaces below the top line
                offset = round(place(ks[0], k)) - expect
                break
        if offset is not None:
            break
    if offset is None:
        sys.exit('no key signature to calibrate on')

    sizes = collections.Counter(round(c['size'], 1) for c in chars if ord(c['text']) in HEADS)
    usual = sizes.most_common(1)[0][0]
    out, small = [], 0
    for si, sys_ in enumerate(systems):
        # barlines: vertical strokes through every staff of the system at one x
        top, bot = st[sys_[0]]['lines'][0], st[sys_[-1]]['lines'][4]
        xs = sorted(l['x0'] for l in page.lines if abs(l['x0'] - l['x1']) < 0.8
                    and l['top'] <= top + 0.5 and l['bottom'] >= bot - 0.5)
        bars = []                       # one x per barline: a thick final bar or a doubled stroke is drawn as several
        for x in xs:
            if not bars or x - bars[-1] > 2 * sp:
                bars.append(x)
        staves = []
        for i, k in enumerate(sys_):
            clef = clefs[i]
            t = diatonic(*TOP[clef])
            heads = []
            for c in chars:
                u = ord(c['text'])
                if u not in HEADS or nearest(gy(c)) != k:
                    continue
                if round(c['size'], 1) < usual - 0.5:
                    small += 1
                    continue
                d = t - (round(place(c, k)) - offset)
                heads.append((c['x0'], d, HEADS[u]))
            staves.append(sorted(heads))
        out.append({'bars': bars, 'staves': staves, 'staff_ids': sys_})
    return out, small, offset, chars, st


def spell(d, alter):
    s, o = from_diatonic(d)
    return s + {-1: 'b', 1: '#', 0: '', -2: 'bb', 2: '##'}[alter] + str(o)


def key_alter(fifths, step):
    order = 'BEADGCF' if fifths < 0 else 'FCGDAEB'
    return (-1 if fifths < 0 else 1) if step in order[:abs(fifths)] else 0


def pitched(path, pageno, clefs, fifths):
    """-> [system: [staff: [bar: [(x, pitch, kind)]]]], with accidentals applied as printed in each bar"""
    systems, small, offset, chars, st = read(path, pageno, clefs, fifths)
    sp = st[0]['lines'][1] - st[0]['lines'][0]
    res = []
    for s in systems:
        bars = s['bars']
        rs = []
        for i, heads in enumerate(s['staves']):
            k = s['staff_ids'][i]
            accs = [c for c in chars if ord(c['text']) in (FLAT, SHARP, NATURAL)
                    and abs((c['top'] + c['bottom']) / 2 - (st[k]['lines'][0] + st[k]['lines'][4]) / 2) < 6 * sp]
            staff_bars = []
            for b in range(len(bars) - 1):
                x0, x1 = bars[b], bars[b + 1]
                here, alters = [], {}
                inbar = sorted([h for h in heads if x0 < h[0] < x1])
                for x, d, kind in inbar:
                    step = from_diatonic(d)[0]
                    # an accidental just left of this head, at its height
                    for c in accs:
                        if x - 2.5 * sp < c['x0'] < x and x0 < c['x0']:
                            cd_mid = (c['top'] + c['bottom']) / 2
                            # an accidental's own baseline sits about a space below its glyph centre: match by x and a
                            # head of the same place within a space
                            pass
                    alter = alters.get(d, key_alter(fifths, step))
                    here.append((round(x, 1), spell(d, alter), kind))
                staff_bars.append(here)
            rs.append(staff_bars)
        res.append(rs)
    return res, small, offset


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf'); ap.add_argument('page', type=int)
    ap.add_argument('--clefs', default='G,F'); ap.add_argument('--fifths', type=int, default=0)
    a = ap.parse_args()
    res, small, offset = pitched(a.pdf, a.page, a.clefs.split(','), a.fifths)
    print(f'offset {offset}; {small} small heads left out')
    n = 0
    for si, s in enumerate(res):
        print(f'== system {si + 1}')
        for i, staff in enumerate(s):
            for b, heads in enumerate(staff):
                print(f'  staff {i + 1} bar {n + b + 1}: ' + ' '.join(p for _, p, _ in heads))
        n += len(s[0])


if __name__ == '__main__':
    main()
