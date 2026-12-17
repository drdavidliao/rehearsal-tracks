#!/usr/bin/env python3
"""Checks a carol's transcription against the noteheads of its vector PDF, onset by onset (SKILL.md 2.2).

    python3 carols/check_heads.py SONG-FOLDER [--pdf PATH]

The PDF is the one `@source` names (or --pdf), checked by its checksum. On each
staff of a hymnal grand staff (the top two voices on the treble, the others on the bass), or the staves `@staves` names (a staff
with no voices, as a piano's, is skipped), the heads of each bar are grouped into onsets left to right and compared with
the pitches the transcription sounds at its onsets. x-noteheads (spoken) aren't heads the reader sees, so are left out. Prints every
bar that differs and exits 1 if any does.
"""
import argparse, hashlib, os, re, sys
from fractions import Fraction as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carol import Carol
import pdf_heads


def onsets(evs_by_voice, fifths=None):
    """-> [sorted set of pitch names] per onset, in time order. A note tied over a barline is printed again with no
    accidental, so the reader spells it by the key: so is it here, given the bar's key"""
    at = {}
    for evs in evs_by_voice:
        t = F(0)
        for e in evs:
            # a cue-sized head (`?`) is left out, as the page's small heads are
            ps = [p for p in e['pitches'] if not p.get('cue')] if not e.get('x') else []
            if ps:
                at.setdefault(t, set()).update(
                    pname(dict(p, alter=pdf_heads.key_alter(fifths, p['step']))) if p.get('tie_stop') and t == 0
                    and fifths is not None else pname(p) for p in ps)
            t += e['dur']
    return [sorted(at[k]) for k in sorted(at)]


def pname(p):
    from chorale.events import pname as pn
    return pn(p)


def step(name):
    """a pitch name's diatonic place: 'F#3' -> 3 * 7 + 3"""
    return int(name[-1]) * 7 + 'CDEFGAB'.index(name[0])


def pages(spec):
    """'19' or '19-20' -> [19] or [19, 20]"""
    a, _, b = str(spec).partition('-')
    return list(range(int(a), int(b or a) + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder'); ap.add_argument('--pdf')
    a = ap.parse_args()
    c = Carol(a.folder)
    page, md5, path = c.meta['source'].split(None, 2)
    pdf = a.pdf or path
    if hashlib.md5(open(pdf, 'rb').read()).hexdigest() != md5:
        sys.exit(f'{pdf} is not the source: its checksum differs from @source')
    page_bars, small = [], 0
    # a scan (no text layer, the music an image) has nothing these checks can read: it is proofread by eye (SKILL.md 1.2)
    import pdfplumber as _pp
    with _pp.open(c.meta['source'].split(None, 2)[2]) as _d:
        _pages = [int(x) for x in re.findall(r'\d+', c.meta['source'].split()[0])]
        _pages = range(_pages[0], _pages[-1] + 1)
        # a scan: each page one big image, with no staff lines drawn (a few header characters may be text)
        def _scanned(pg):
            area = pg.width * pg.height
            return any(im['width'] * im['height'] > 0.5 * area for im in pg.images) and len(pg.lines) + len(pg.rects) < 40
        if not any(_d.pages[i - 1].chars for i in _pages) or all(_scanned(_d.pages[i - 1]) for i in _pages):
            print('the source is a scan: not checked here; proofread it by eye (SKILL.md 1.2)')
            return 2
    clefs = [clef for clef, _ in c.staves]
    for pg in pages(page):
        first = len(page_bars)
        key = lambda i: c.key_at(c.bars[min(first + i, len(c.bars) - 1)])
        res, sm, _ = pdf_heads.pitched(pdf, pg, clefs, key)
        sp = pdf_heads.space_of(pdf, pg)
        page_bars += [(bar, sp) for system in res for bar in zip(*system)]   # a bar's heads, staff by staff; the space
        small += sm
    if len(page_bars) != len(c.bars):
        print(f'the page has {len(page_bars)} bars, the transcription {len(c.bars)}')
        return 1
    staves = [vs for _, vs in c.staves]
    # a misprint read as meant, said in carol.txt: `@page-differs BAR:STAFF why` (one per line; the last wins per bar)
    known = {}
    for line in open(os.path.join(a.folder, 'carol.txt'), encoding='utf-8'):
        m = re.match(r'@page-differs\s+(\d+:\d+)\s+(.*)', line.strip())
        if m: known[m.group(1)] = m.group(2)
    bad = 0
    for b, (heads, sp) in zip(c.bars, page_bars):
        for si, vs in enumerate(staves):
            if not vs:
                continue
            # the page's onsets: heads within a notehead's width and a bit are one onset (a second is drawn offset)
            cols = []
            for x, p, kind in heads[si]:
                # one onset: heads at the same x, or a second apart drawn side by side; two notes close together but not a
                # second apart are two onsets, however tightly engraved
                if cols and (x - cols[-1][0] < 0.4 * sp or
                             (x - cols[-1][0] < 1.6 * sp and any(abs(step(p) - step(q)) == 1 for q in cols[-1][1]))):
                    cols[-1][1].add(p); cols[-1][2].add(kind)
                # a unison drawn as two heads side by side (a half note beside a black one): the second is no new onset.
                # Heads of one shape that close are a repeated note in tight engraving, unless nearer than a head and a half
                elif cols and p in cols[-1][1] and (x - cols[-1][0] < 1.6 * sp or
                                                   (x - cols[-1][0] < 2.4 * sp and kind not in cols[-1][2])): pass
                else: cols.append([x, {p}, {kind}])
            page_on = [sorted(s) for _, s, _ in cols]
            ours = onsets([c.notes[v][b] for v in vs], c.key_at(b))
            # a tied-into note is printed again, so the page has it: count it
            if page_on != ours and f'{b}:{si + 1}' in known:
                print(f'bar {b} staff {si + 1}: differs from the page as carol.txt says (@page-differs): {known[f"{b}:{si + 1}"]}')
            elif page_on != ours:
                bad += 1
                print(f'bar {b} staff {si + 1}: page {page_on}\n{"":>14}ours {ours}')
    print(f'{len(c.bars)} bars, {bad} differ; {small} small heads on the page left out')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
