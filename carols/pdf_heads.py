#!/usr/bin/env python3
"""The noteheads of one page of a vector score in a Sonata-layout music font (Finale's Petrucci or Maestro, Sibelius's Opus) or a SMuFL one (MuseScore's),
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
RESTS = {0xB7, 0xEE, 0xCE, 0xE4, 0xC5, 0xA8}      # whole, half, quarter, eighth, 16th, 32nd rests
STEPS = 'CDEFGAB'
# SMuFL code points (MuseScore's fonts, Bravura, Leland, MuseJazz) for the glyphs read here, as the Sonata codes above
SMUFL = {0xE0A4: 0xCF, 0xE0A3: 0xFA, 0xE0A2: 0x77, 0xE260: FLAT, 0xE262: SHARP, 0xE261: NATURAL,
         0xE4E3: 0xB7, 0xE4E4: 0xEE, 0xE4E5: 0xCE, 0xE4E6: 0xE4, 0xE4E7: 0xC5, 0xE4E8: 0xA8}
TOP = {'G': ('F', 5), 'F': ('A', 3), 'G8': ('F', 4)}        # the top line of each clef
FIRST_FLAT = {'G': ('B', 4), 'F': ('B', 2), 'G8': ('B', 3)}                  # where a key's first flat sits
CLEF_GLYPH = {'G': ({0x26}, ('G', 4)), 'G8': ({0x56, 0x26}, ('G', 3)), 'F': ({0x3F}, ('F', 3))}   # glyphs, the line
FIRST_SHARP = {'G': ('F', 5), 'F': ('F', 3), 'G8': ('F', 4)}


def diatonic(step, octave):
    return octave * 7 + STEPS.index(step)


def from_diatonic(d):
    return STEPS[d % 7], d // 7


def code(c):
    """a glyph's code in the font. Some PDFs give the font's bytes as Latin-1 text (0xCF as 'Ï'), some as Mac Roman
    (0xCF as 'œ'); music_chars marks which, page by page"""
    t = c['text']
    if len(t) != 1:
        return -1
    if 0xE000 <= ord(t) < 0xF900:                      # a SMuFL font (MuseScore's): its code points, as Sonata's
        return SMUFL.get(ord(t), -1)
    if c.get('mac_roman'):
        try:
            return t.encode('mac_roman')[0]
        except UnicodeEncodeError:
            pass
    return ord(t)


def music_chars(page):
    chars = [c for c in page.chars if any(f in c['fontname'] for f in ('Petrucci', 'Maestro', 'Opus', 'Helsinki'))
             or (len(c['text']) == 1 and 0xE000 <= ord(c['text']) < 0xF900)]
    # Mac Roman text shows as characters past Latin-1 ('œ', '˙', '‰'); a Latin-1 page has none
    mac = any(len(c['text']) == 1 and ord(c['text']) > 255 for c in chars)
    return [dict(c, mac_roman=mac) for c in chars]


def systems_of(page, st):
    """-> [[staff index, ...] per system]: staves joined by a vertical line at their left edge across the gap between
    them, drawn whole through the system (Finale, Sibelius) or a piece per gap (MuseScore)"""
    if not st:
        return []
    groups = [[0]]
    for k in range(1, len(st)):
        a, b = st[k - 1], st[k]
        x0 = min(a['x0'], b['x0'])
        joined = any(abs(l['x0'] - l['x1']) < 0.8 and abs(l['x0'] - x0) < 2.5
                     and l['top'] <= a['lines'][4] + 1 and l['bottom'] >= b['lines'][0] - 1 for l in page.lines)
        if joined:
            groups[-1].append(k)
        else:
            groups.append([k])
    return groups


def read(path, pageno, clefs, fifths):
    page = pdfplumber.open(path).pages[pageno - 1]
    st = verify.staves_of(page)
    systems = systems_of(page, st)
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
        lead = max(0, len(clefs) - len(sys_))    # a system without its top staves (voices not yet in: the piano alone)
        for i, k in enumerate(sys_):
            clef = clefs[lead + i]
            ks = sorted((c for c in chars if code(c) == acc and nearest(gy(c)) == k),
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
        # no key signature (C major): the clef, whose glyph sits on its own line (a G clef on G, an F clef on F)
        for sys_ in systems:
            lead = max(0, len(clefs) - len(sys_))
            for i, k in enumerate(sys_):
                clef = clefs[lead + i]
                want = CLEF_GLYPH.get(clef)
                cs = sorted((c for c in chars if want and code(c) in want[0] and nearest(gy(c)) == k), key=lambda c: c['x0'])
                if cs:
                    offset = round(place(cs[0], k)) - (diatonic(*TOP[clef]) - diatonic(*want[1]))
                    break
            if offset is not None:
                break
    if offset is None:
        sys.exit('no key signature or clef to calibrate on')

    sizes = collections.Counter(round(c['size'], 1) for c in chars if code(c) in HEADS)
    usual = sizes.most_common(1)[0][0]
    out, small = [], 0
    for si, sys_ in enumerate(systems):
        # barlines: a vertical stroke across every staff of the system at one x, drawn through them all (a hymnal) or
        # staff by staff (voices barred apart from the piano); a stem never spans a whole staff on every staff
        top, bot = st[sys_[0]]['lines'][0], st[sys_[-1]]['lines'][4]
        per_staff = [[l['x0'] for l in page.lines if abs(l['x0'] - l['x1']) < 0.8
                      and l['top'] <= st[k]['lines'][0] + 0.6 and l['bottom'] >= st[k]['lines'][4] - 0.6] for k in sys_]
        xs = sorted(x for x in per_staff[0] if all(any(abs(x - y) < 0.5 for y in o) for o in per_staff[1:]))
        bars = []                       # one x per barline: a thick final bar or a doubled stroke is drawn as several
        for x in xs:
            if not bars or x - bars[-1] > 2 * sp:
                bars.append(x)
        staves, accs_by_staff = [], []
        lead = max(0, len(clefs) - len(sys_))    # a system without its top staves (voices not yet in: the piano alone)
        for i, k in enumerate(sys_):
            clef = clefs[lead + i]
            t = diatonic(*TOP[clef])
            heads = []
            for c in chars:
                u = code(c)
                if u not in HEADS or nearest(gy(c)) != k:
                    continue
                if round(c['size'], 1) < usual - 0.5:
                    small += 1
                    continue
                d = t - (round(place(c, k)) - offset)
                heads.append((c['x0'], d, HEADS[u]))
            staves.append(sorted(heads))
            # printed accidentals in the music (not the key signature, which sits before the first barline's music),
            # at their staff place: a flat, sharp or natural glyph's baseline is on the line or space it alters
            acc = []
            for c in chars:
                u = code(c)
                if u in (FLAT, SHARP, NATURAL) and nearest(gy(c)) == k and round(c['size'], 1) >= usual - 0.5:
                    acc.append((c['x0'], t - (round(place(c, k)) - offset), {FLAT: -1, SHARP: 1, NATURAL: 0}[u]))
            accs_by_staff.append(sorted(acc))
        rests = [c['x0'] for c in chars if code(c) in RESTS and top - 4 * sp < gy(c) < bot + 4 * sp]
        while len(bars) > 2 and not any(bars[0] < h[0] < bars[1] for s_ in staves for h in s_) \
                and not any(bars[0] < x < bars[1] for x in rests):
            bars = bars[1:]                 # the clef and key before a start-repeat barline, not a bar
        out.append({'bars': bars, 'staves': staves, 'staff_ids': sys_, 'accs': accs_by_staff, 'lead': lead})
    return out, small, offset, chars, st


def spell(d, alter):
    s, o = from_diatonic(d)
    return s + {-1: 'b', 1: '#', 0: '', -2: 'bb', 2: '##'}[alter] + str(o)


def key_alter(fifths, step):
    order = 'BEADGCF' if fifths < 0 else 'FCGDAEB'
    return (-1 if fifths < 0 else 1) if step in order[:abs(fifths)] else 0


def space_of(path, pageno):
    """the page's staff space, in points"""
    st = verify.staves_of(pdfplumber.open(path).pages[pageno - 1])
    return st[0]['lines'][1] - st[0]['lines'][0] if st else 4.5


def pitched(path, pageno, clefs, fifths):
    """-> [system: [staff: [bar: [(x, pitch, kind)]]]], with accidentals applied as printed in each bar. `fifths` is the
    key, or a function giving the key of the page's bars by their index on the page (0 for its first bar), for a key
    that changes"""
    key_of = fifths if callable(fifths) else (lambda i: fifths)
    systems, small, offset, chars, st = read(path, pageno, clefs, key_of(0))
    sp = st[0]['lines'][1] - st[0]['lines'][0]
    res, n = [], 0
    for s in systems:
        bars = s['bars']
        rs = []
        for i, heads in enumerate(s['staves']):
            accs = s['accs'][i]
            staff_bars = []
            for b in range(len(bars) - 1):
                x0, x1 = bars[b], bars[b + 1]
                here, alters = [], {}
                inbar = sorted([h for h in heads if x0 < h[0] < x1])
                for x, d, kind in inbar:
                    step = from_diatonic(d)[0]
                    # an accidental printed just before this head at its place holds for that place to the barline
                    for ax, ad, av in accs:
                        if ad == d and x - 3 * sp < ax < x and ax > x0:
                            alters[d] = av
                    alter = alters.get(d, key_alter(key_of(n + b), step))
                    here.append((round(x, 1), spell(d, alter), kind))
                staff_bars.append(here)
            rs.append(staff_bars)
        # the staves a system leaves out, at the top, as empty: their voices rest there
        rs = [[[] for _ in range(len(bars) - 1)] for _ in range(s.get('lead', 0))] + rs
        res.append(rs)
        n += len(bars) - 1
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
