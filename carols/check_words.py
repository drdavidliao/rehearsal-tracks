#!/usr/bin/env python3
"""Checks a carol's words against its vector PDF's text layer, verse by verse.

    python3 carols/check_words.py SONG-FOLDER

On each system the words printed between the treble and bass staves are read line by line (a verse to a line, top
down, a verse number like `1.` dropped), hyphens and spaces removed, and compared with the transcription's syllables
for the same bars. Prints every system and verse that differs; exits 1 if any does.
"""
import os, re, sys
import pdfplumber
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from carol import Carol
import verify


def squash(s):
    return re.sub(r'[\s\-_]', '', s)


def main():
    c = Carol(sys.argv[1])
    page, md5, path = c.meta['source'].split(None, 2)
    pg = pdfplumber.open(path).pages[int(page) - 1]
    st = verify.staves_of(pg)
    systems = verify.systems_of(pg, st)
    words = [w for w in pg.extract_words(keep_blank_chars=False) if 'Petrucci' not in w.get('fontname', '')]
    bar_iter = iter(c.bars)
    bad = 0
    for si, sysx in enumerate(systems):
        top, bot = sysx[0]['lines'][4], sysx[1]['lines'][0]
        ws = [w for w in pg.extract_words(extra_attrs=['fontname']) if top < w['top'] < bot
              and 'Petrucci' not in w['fontname'] and w['text'] != '-']
        # the words at the size most of them are: a small label (the "ranges" under a range shown before bar 1) is not sung
        import collections
        size = collections.Counter(round(w['bottom'] - w['top']) for w in ws).most_common(1)[0][0]
        ws = [w for w in ws if abs(round(w['bottom'] - w['top']) - size) <= 1]
        rows = []
        for w in sorted(ws, key=lambda w: w['top']):
            if rows and abs(w['top'] - rows[-1][0]) < 3: rows[-1][1].append(w)
            else: rows.append([w['top'], [w]])
        lines = [' '.join(x['text'] for x in sorted(r, key=lambda x: x['x0'])) for _, r in rows]
        lines = [re.sub(r'^\d+\.\s*', '', l) for l in lines]
        # the bars of this system: as many as its barlines say, counted by check_heads' reader
        n = len(pdfbars(path, int(page), si, c))
        bars = [next(bar_iter) for _ in range(n)]
        for vi, v in enumerate(c.verses):
            syl = c.syllables(v)
            ours = ''.join(s['text'] for b in bars for s in syl[b] if s)
            theirs = lines[vi] if vi < len(lines) else ''
            if squash(ours) != squash(theirs):
                bad += 1
                print(f'system {si + 1} verse {v}:\n  page {theirs}\n  ours {ours}')
    print(f'{len(systems)} systems, {bad} verse lines differ')
    return 1 if bad else 0


_cache = {}


def pdfbars(path, page, si, c):
    import pdf_heads
    if (path, page) not in _cache:
        _cache[(path, page)] = pdf_heads.pitched(path, page, ['G', 'F'], c.fifths)[0]
    return _cache[(path, page)][si][0]


if __name__ == '__main__':
    sys.exit(main())
