#!/usr/bin/env python3
"""Checks a carol's transcription against the noteheads of its vector PDF, onset by onset (SKILL.md 2.2).

    python3 carols/check_heads.py SONG-FOLDER [--pdf PATH]

The PDF is the one `@source` names (or --pdf), checked by its checksum. On each
staff of a hymnal grand staff (the top two voices on the treble, the others on the bass), the heads of each bar are
grouped into onsets left to right and compared with the pitches the transcription sounds at its onsets. Prints every
bar that differs and exits 1 if any does.
"""
import argparse, hashlib, os, sys
from fractions import Fraction as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carol import Carol
import pdf_heads


def onsets(evs_by_voice):
    """-> [sorted set of pitch names] per onset, in time order"""
    at = {}
    for evs in evs_by_voice:
        t = F(0)
        for e in evs:
            if e['pitches'] and not e.get('tie_stop_all'):
                at.setdefault(t, set()).update(pname(p) for p in e['pitches'])
            t += e['dur']
    return [sorted(at[k]) for k in sorted(at)]


def pname(p):
    from chorale.events import pname as pn
    return pn(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder'); ap.add_argument('--pdf')
    a = ap.parse_args()
    c = Carol(a.folder)
    page, md5, path = c.meta['source'].split(None, 2)
    pdf = a.pdf or path
    if hashlib.md5(open(pdf, 'rb').read()).hexdigest() != md5:
        sys.exit(f'{pdf} is not the source: its checksum differs from @source')
    res, small, _ = pdf_heads.pitched(pdf, int(page), ['G', 'F'], c.fifths)
    page_bars = [bar for system in res for bar in zip(*system)]       # each: (treble heads, bass heads)
    if len(page_bars) != len(c.bars):
        print(f'the page has {len(page_bars)} bars, the transcription {len(c.bars)}')
        return 1
    staves = [c.voices[:2], c.voices[2:]]
    bad = 0
    sp = 4.5
    for b, heads in zip(c.bars, page_bars):
        for si, vs in enumerate(staves):
            # the page's onsets: heads within a notehead's width and a bit are one onset (a second is drawn offset)
            cols = []
            for x, p, _ in heads[si]:
                if cols and x - cols[-1][0] < 1.6 * sp: cols[-1][1].add(p)
                else: cols.append([x, {p}])
            page_on = [sorted(s) for _, s in cols]
            ours = onsets([c.notes[v][b] for v in vs])
            # a tied-into note is printed again, so the page has it: count it
            if page_on != ours:
                bad += 1
                print(f'bar {b} staff {si + 1}: page {page_on}\n{"":>14}ours {ours}')
    print(f'{len(c.bars)} bars, {bad} differ; {small} small heads on the page left out')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
