#!/usr/bin/env python3
"""Checks a carol's words against its vector PDF's text layer, verse by verse.

    python3 carols/check_words.py SONG-FOLDER

On each system the words printed between the treble and bass staves are read line by line (a verse to a line, top
down, a verse number like `1.` dropped), hyphens and spaces removed, and compared with the transcription's syllables
bar by bar: every line of words printed under a bar must be one of ours there (a verse, the refrain, or a time through a
repeat), and every one of ours must be printed. Bar by bar, a line printed once and centred for every verse (a fa-la)
or a refrain's word on a verse's row is matched where it stands. With `@staves`, each staff that has voices is read for
the words under it (to the next staff, or, over a piano staff, the words nearer it than the piano: the chord symbols are nearer the piano),
against its own top voice's words. Printed words that are an `@direction` ("(Spoken)") are taken out of the line and
checked to stand in the direction's bar or the one before. A line all in italics that is none of ours is staff text
("rit."), said and not compared; text a PDF draws twice over itself is read once. `@words-differ BAR why` marks a misprint written as meant:
reported apart, with why. A staff with no words printed under it in a bar passes if its voice sings the very words
of the staff above (printed once, between the staves, for both). Prints every system and verse that differs; exits 1 if any does.
"""
import os, re, sys
import pdfplumber
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from carol import Carol, bar_of
import verify


def is_music_face(name):
    """a music font's glyphs (noteheads, dynamics), not words: Finale's Petrucci and Maestro, Sibelius's Opus (its Opus
    Text is words), MuseScore's"""
    name = name.split('+')[-1]
    return any(f in name for f in ('Petrucci', 'Maestro', 'Opus', 'Bravura', 'Leland', 'MuseJazz')) \
        and not any(t in name for t in ('OpusText', 'MuseJazzText', 'Text'))


def squash(s):
    return re.sub(r'[\s\-_]', '', s)


def main():
    c = Carol(sys.argv[1])
    page, md5, path = c.meta['source'].split(None, 2)
    from check_heads import pages
    import pdf_heads, collections
    pdf = pdfplumber.open(path)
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
    bar_iter = iter(c.bars)
    done = 0                                 # bars read so far: the next page's key is its first bar's
    bad = nsys = 0
    # bars whose words are sung in verses where the page prints them only once (`@sung-not-printed 8, 12`)
    sung_not_printed = {int(x) for x in re.findall(r'\d+', c.meta.get('sung-not-printed', ''))}
    differs = {}
    for line in open(os.path.join(sys.argv[1], 'carol.txt'), encoding='utf-8'):
        m = re.match(r'@words-differ\s+(\d+)\s+(.*)', line.strip())
        if m: differs[int(m.group(1))] = m.group(2)
    # the staves whose words are drawn: those that hold a voice the slides show (a hymnal's treble, for its top voice)
    voiced = [i for i, (_, vs) in enumerate(c.staves) if set(vs) & set(c.show) and i + 1 < len(c.staves)]
    dir_texts = {squash(t) for _, _, t in c.directions}
    seen_dirs = set()                        # (bar, staff, text) where the page prints a direction
    for pg in pages(page):
        # text some PDFs draw twice over itself is read once; text drawn in white (an invisible "!") not at all
        p = pdf.pages[pg - 1].dedupe_chars().filter(
            lambda o: o.get('object_type') != 'char' or tuple(o.get('non_stroking_color') or (0,)) not in ((1,), (1, 1, 1), (0, 0, 0, 0)))
        # the page's horizontal strokes, the extender lines among them (SKILL.md 2.5), and its staff space
        LINES[:] = [(min(o['x0'], o['x1']), max(o['x0'], o['x1']), (o['top'] + o['bottom']) / 2)
                    for o in list(p.lines) + list(p.rects) if abs(o['bottom'] - o['top']) < 1.5 and abs(o['x1'] - o['x0']) > 2]
        SPACE[0] = pdf_heads.space_of(path, pg)
        systems, _, _, _, st = pdf_heads.read(path, pg, [clef for clef, _ in c.staves],
                                              c.key_at(c.bars[min(done, len(c.bars) - 1)]))
        words = [w for w in p.extract_words(extra_attrs=['fontname'])
                 if not is_music_face(w['fontname']) and w['text'] != '-']
        if c.meta.get('staves'):
            # the lyrics' face is the one most words on the page are in (a Roman or a Bold); a word in another upright
            # face is a tempo or a mark, not sung (italics stay: spoken words and staff text, sorted out below)
            import collections
            face = lambda w: w['fontname'].split('+')[-1]
            # words under a staff that holds a voice, nearer it than the staff below (a chord row sits nearer that)
            def under_voice(w):
                for sy in systems:
                    ids, lead = sy['staff_ids'], sy.get('lead', 0)
                    for si in voiced:
                        k = si - lead
                        if 0 <= k < len(ids) - 1:
                            top, bot = st[ids[k]]['lines'][4], st[ids[k + 1]]['lines'][0]
                            mid = (w['top'] + w['bottom']) / 2
                            if top < w['top'] and mid - top < bot - mid:
                                return True
                return False
            within = [w for w in words if under_voice(w)]
            common = collections.Counter(face(w) for w in within).most_common(1)
            if common:
                words = [w for w in words if face(w) == common[0][0] or 'Italic' in face(w) or squash(w['text']) in dir_texts]
        for s in systems:
            nsys += 1
            bars_here = [next(bar_iter) for _ in s['bars'][1:]]
            done += len(bars_here)
            # a direction printed above a staff ("(echo)" over the part it's for) is found anywhere in the system
            sys_top = st[s['staff_ids'][0]]['lines'][0] - 30
            sys_bot = st[s['staff_ids'][-1]]['lines'][4]
            for w in words:
                if squash(w['text']) in dir_texts and sys_top < w['top'] < sys_bot:
                    for (x0, x1), b in zip(zip(s['bars'], s['bars'][1:]), bars_here):
                        if x0 <= (w['x0'] + w['x1']) / 2 < x1:
                            seen_dirs.add((b, -1, squash(w['text'])))
            for si in voiced:
                ids = s['staff_ids']
                k = si - s.get('lead', 0)              # this staff on the page; not printed in this system: no words
                if k < 0:
                    continue
                top, bot = st[ids[k]]['lines'][4], st[ids[k + 1]]['lines'][0]
                ws = [w for w in words if top < w['top'] < bot]
                if not c.staves[si + 1][1]:
                    # over a piano staff: its chord symbols sit nearer the piano than the voice's staff
                    ws = [w for w in ws if (w['top'] + w['bottom']) / 2 - top < bot - (w['top'] + w['bottom']) / 2]
                if ws:
                    # the words at the size most of them are: a small label (a "ranges" note) is not sung
                    size = collections.Counter(round(w['bottom'] - w['top']) for w in ws).most_common(1)[0][0]
                    ws = [w for w in ws if abs(round(w['bottom'] - w['top']) - size) <= 1 or squash(w['text']) in dir_texts]
                voice = c.staves[si][1][0]
                above = c.staves[si - 1][1][0] if si > 0 and c.staves[si - 1][1] else None
                bad += check_staff(c, s, ws, bars_here, voice, si, sung_not_printed, differs, dir_texts, seen_dirs, above)
    # a direction stands in its bar or the one before, under at least one staff (one part's "(echo)", or both parts')
    for bar, at, text in c.directions:
        if not any((b, si, squash(text)) in seen_dirs for si in voiced + [-1] for b in (bar, c.bars[max(0, c.bars.index(bar) - 1)])):
            bad += 1
            print(f'bar {bar}: direction {text} not printed there')
    print(f'{nsys} systems, {bad} differences')
    return 1 if bad else 0


def ours_at(c, voice, bar):
    out = set()
    for v in c.words:
        for o, row in c.syllables(v, voice).items():
            if bar_of(o) == bar:
                out.add(squash(''.join(x['text'] for x in row if x)))
    return out - {''}


LINES, SPACE = [], [5.0]      # the page being read: its horizontal strokes, its staff space


def printed_lines(words):
    """-> [has a line] for each word of one printed row: a stroke starting within 2.5 staff spaces after the word,
    in the band under its top (0.35 to 1.5 of its height), longer than a space, and no other word between
    (verify.check_extender_lines, SKILL.md 2.5)"""
    sp = SPACE[0]
    out = []
    for w in words:
        size = w['bottom'] - w['top']
        hit = [ln for ln in LINES if w['top'] + 0.35 * size <= ln[2] <= w['top'] + 1.5 * size and ln[1] - ln[0] > sp
               and w['x1'] - 1 <= ln[0] <= w['x1'] + 2.5 * sp
               and not any(u is not w and u['x0'] >= w['x1'] - 0.1 and u['x1'] <= ln[0] + 1 for u in words)]
        out.append(bool(hit))
    return out


def check_lines(c, bar, si, row, syls):
    """the extender lines of one printed row against our syllables for it (the same words): each word's line as
    printed, and ours as carol.syllables decides it. Ours may have a line the page doesn't print under a melisma of
    moving notes (SKILL.md 2.5 keeps it); a word at the system's right edge may carry its line on the next system"""
    words = [w for w in sorted(row, key=lambda w: w['x0']) if w['text'] != '-' and not re.fullmatch(r'\d+(?:,\s*\d+)*\.', w['text'])]
    has = printed_lines(words)
    bad, k = 0, 0
    for w, line in zip(words, has):
        txt, got = squash(w['text']), ''
        last = None
        while k < len(syls) and len(got) < len(txt):
            got += squash(syls[k]['text']); last = syls[k]; k += 1
        if last is None or got != txt:
            return 0                                    # the row doesn't split into our syllables: say nothing
        ours = bool(last.get('extend'))
        # ours may add a line the page leaves out: over moving notes, or where most of the same word on the same
        # figure prints one (the engraver dropped it here; verify.py check 10 accepts it the same way)
        if ours == line or (ours and (not last.get('tie_only') or last.get('by_majority'))):
            continue
        if not line and w['x1'] > max(x for x, _ in [(l[1], 0) for l in LINES] or [0]) - 2 * SPACE[0]:
            continue
        bad += 1
        print(f"bar {bar} staff {si + 1}: {w['text']!r} " + ('the page prints an extender line, ours has none: write it `' +
              last['text'] + "_`" if line else 'ours has an extender line the page doesn\'t print (held only by a tie)'))
    return bad


def check_staff(c, s, ws, bars_here, voice, si, sung_not_printed, differs, dir_texts, seen_dirs, above=None):
    bad = 0
    if True:
        if True:
            xs = s['bars']
            for (x0, x1), bar in zip(zip(xs, xs[1:]), bars_here):
                # printed under this bar: each line of words, top down
                rows = []
                for w in sorted((w for w in ws if x0 <= (w['x0'] + w['x1']) / 2 < x1), key=lambda w: w['top']):
                    if rows and abs(w['top'] - rows[-1][0]) < 3: rows[-1][1].append(w)
                    else: rows.append([w['top'], [w]])
                # a direction printed on the words' row ("(Spoken)") is no word: noted where it stands, and taken out
                for _, r in rows:
                    for w in list(r):
                        if squash(w['text']) in dir_texts:
                            seen_dirs.add((bar, si, squash(w['text']))); r.remove(w)
                # ours under it: each word block, each time through the bar
                ours, syls_of = set(), {}
                for v in c.words:
                    for o, row in c.syllables(v, voice).items():
                        if bar_of(o) == bar:
                            ours.add(squash(''.join(x['text'] for x in row if x)))
                            syls_of.setdefault(squash(''.join(x['text'] for x in row if x)), [x for x in row if x])
                ours -= {''}
                def line(r):
                    return squash(re.sub(r'^\d+(?:,\s*\d+)*\.\s*', '', ' '.join(x['text'] for x in sorted(r, key=lambda x: x['x0']))))
                # a line all in italics that is none of ours is staff text ("poco a poco dim.", "rit."): said, not compared
                # a line all in italics that is none of ours is staff text ("rit."): it must be an `@mark` of this bar or
                # the next (text printed just before the barline it belongs after)
                marked = {squash(mk['text']) for mk in c.marks if mk['text'] and
                          mk['bar'] in (bar, c.bars[min(len(c.bars) - 1, c.bars.index(bar) + 1)])}
                for row in list(rows):
                    if row[1] and all('Italic' in w['fontname'] for w in row[1]) and line(row[1]) not in ours:
                        txt = " ".join(w["text"] for w in sorted(row[1], key=lambda w: w['x0']))
                        if squash(txt) not in marked and not any(squash(txt) in m_ or m_ in squash(txt) for m_ in marked if m_):
                            bad += 1
                            print(f'bar {bar} staff {si + 1}: staff text printed, not in an @mark there: {txt}')
                        rows.remove(row)
                printed = {line(r) for _, r in rows} - {''}
                for _, r in rows:
                    if line(r) in syls_of:
                        bad += check_lines(c, bar, si, r, syls_of[line(r)])
                if bar in sung_not_printed:
                    # words printed once and written into every verse that sings them (carol.txt says so): each printed line
                    # must be part of one of ours, and each of ours must hold one printed line
                    for r in sorted(printed):
                        if not any(r in o for o in ours):
                            bad += 1
                            print(f'bar {bar} staff {si + 1}: printed but in none of ours: {r}   (ours: {sorted(ours)})')
                    for o in sorted(ours):
                        if not any(r in o for r in printed):
                            bad += 1
                            print(f'bar {bar} staff {si + 1}: ours holds no printed line: {o}   (printed: {sorted(printed)})')
                    continue
                # words printed once, between the staves, for this staff's voice and the one above alike
                if not printed and above and ours and ours == ours_at(c, above, bar):
                    continue
                if printed != ours and bar in differs:
                    print(f'bar {bar} staff {si + 1}: differs from the page as carol.txt says (@words-differ): '
                          f'{differs[bar]}   (printed {sorted(printed)}, ours {sorted(ours)})')
                    continue
                for r in sorted(printed - ours):
                    bad += 1
                    print(f'bar {bar} staff {si + 1}: printed but not ours: {r}   (ours: {sorted(ours)})')
                for r in sorted(ours - printed):
                    bad += 1
                    print(f'bar {bar} staff {si + 1}: ours but not printed: {r}   (printed: {sorted(printed)})')
    return bad


_cache = {}


def pdfbars(path, page, si, c):
    import pdf_heads
    if (path, page) not in _cache:
        _cache[(path, page)] = pdf_heads.pitched(path, page, ['G', 'F'], c.fifths)[0]
    return _cache[(path, page)][si][0]


if __name__ == '__main__':
    sys.exit(main())
