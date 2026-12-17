#!/usr/bin/env python3
"""Builds a carol's slides from its song folder: chords, lines, the order they're sung in, and every line drawn in every
view, with the checks DESIGN.md lists.

    python3 carols/build.py SONG-FOLDER [SONG-FOLDER ...]

Reads `carol.txt` (carol.py) and, if it's there, `carol.json`, the decisions made for this carol: `breaks` (the bars each
line starts at), `chords` (as {bar, at, symbol}), `order` (verses and refrain, e.g. ["1", "R", "2", "R"]), `intro`
(bars) and, if wanted, `spacing` (a line spaced wider than the rest: {"86": 0.35}, the line starting at bar 86 drawn at
that Verovio spacingLinear, 0.25 by default). Anything missing is worked out and written back to `carol.json` as a guess to be edited; anything there is kept.
The set's `set.json` (in the folder above, if any) gives the picture: `panel` (the panel's share of the width), `opacity`
(how much of the camera its background hides) and `space` (the staff space for each view, in pixels of a 720-pixel-wide
picture).

Writes `_build/slides.json` and `_build/svg/`. Prints each check; exits 1 if any fails, and then the slides are not
written. Nothing here knows any carol.
"""
import json, os, re, shutil, sys
from fractions import Fraction as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carol import Carol, bar_of
import chords as chordmod
import render

PICTURE = 720
DEFAULTS = {'panel': 1.0, 'pad': 14, 'tag': 44, 'courtesy_gap': 2.0, 'opacity': 0.62, 'row_gap': 2.5,
            'space': {'tune': 5.5, 'root': 5.5}}
PUNCT = re.compile(r'[,;:.!?]$')
KEYS = {-7: 'Cb', -6: 'Gb', -5: 'Db', -4: 'Ab', -3: 'Eb', -2: 'Bb', -1: 'F', 0: 'C', 1: 'G', 2: 'D', 3: 'A', 4: 'E',
        5: 'B', 6: 'F#', 7: 'C#'}
MINOR = {k: v for k, v in zip(range(-7, 8), ['Ab', 'Eb', 'Bb', 'F', 'C', 'G', 'D', 'A', 'E', 'B', 'F#', 'C#', 'G#',
                                              'D#', 'A#'])}


def set_config(folder):
    cfg = json.loads(json.dumps(DEFAULTS))
    p = os.path.join(os.path.dirname(os.path.abspath(folder)), 'set.json')
    if os.path.exists(p):
        got = json.load(open(p))
        for k, v in got.items():
            if isinstance(v, dict): cfg[k].update(v)
            else: cfg[k] = v
    return cfg


def rows(cfg):
    """the rows a page has: 3, two lines and, under them on a row of its own, the courtesy bar; or 2 (`"rows": 2` in a
    song's carol.json), the courtesy bar at the end of the bottom line, so each line can be half as tall again"""
    return cfg.get('rows', 3)


def budget(cfg, view):
    """the width a line may take, and the height of one row, in staff spaces"""
    sp, n = cfg['space'][view], rows(cfg)
    width = PICTURE * cfg['panel'] - 2 * cfg['pad']
    height = (PICTURE * 9 / 16 - cfg['tag'] - cfg['pad']) / n
    return width / sp, height / sp - cfg['row_gap'] * (n - 1) / n     # a gap between each two rows


def strength(carol, occ, verses, nxt=None):
    """how strongly the music invites a line to end after this bar as sung: 2 at punctuation in most verses or a rest
    (ending this bar, or opening the next, `nxt`, in every voice shown: the singers breathe at the barline), 1 at a
    word's end on a long note, else 0"""
    top = carol.notes_at(carol.melody, occ)
    if not top[-1]['pitches']:
        return 2
    if nxt is not None and carol.unison(occ) != carol.unison(nxt):
        return 2                         # a unison passage starts or ends: it is drawn on one staff, its own lines
    if nxt is not None and all(not carol.notes_at(v, nxt)[0]['pitches'] for v in carol.show) \
            and not any(e['tie'] for v in carol.show for e in carol.notes_at(v, occ)[-1:]):
        return 2
    ends = []
    for v in verses:
        syl = [s for s in carol.syllables(v)[occ] if s]
        ends.append(bool(syl) and bool(PUNCT.search(syl[-1]['text'])))
    if sum(ends) * 2 > len(ends):
        return 2
    bl = chordmod.beat_len(carol.meter_at(bar_of(occ)))
    if top[-1]['dur'] >= bl:
        return 1
    return 0


class Measure:
    """natural widths of runs of bars, rendered, cached"""
    def __init__(self, carol, chords, spacing=None):
        self.carol, self.chords, self.cache = carol, chords, {}
        self.spacing = {str(k): v for k, v in (spacing or {}).items()}   # first bar -> spacingLinear (carol.json)

    def width(self, bars, view, verse, first):
        k = (tuple(bars), view, verse, first)
        if k not in self.cache:
            xml = render.line_xml(self.carol, bars, view, verse, self.chords, first)
            # Verovio spaces notes, not chord symbols: where symbols change faster than the notes they crowd each
            # other, so the line is spaced wider, step by step, until CHORD_GAP is between each
            lin = self.spacing.get(str(bar_of(bars[0])), 0.25)
            while True:
                svg = render.svg_of(xml, {'spacingLinear': lin})
                g = render.geometry(svg)
                boxes = harm_boxes(svg)
                if lin >= max(MAX_LINEAR, self.spacing.get(str(bar_of(bars[0])), 0)) or all(b[0] - a[1] >= CHORD_GAP * g['space'] for a, b in zip(boxes, boxes[1:])):
                    break
                lin = min(MAX_LINEAR, round(lin + 0.05, 2))
            # Verovio keeps short notes at a fixed distance however wide it spaces the rest: chord changes an eighth
            # apart may still crowd. Those symbols are drawn smaller, to 70% at the least, as a fake book squeezes them
            svg = shrink_harms(svg, g['space'])
            # the Tutti label stays when the words are hidden for the game
            svg = re.sub(r'(?<= )class="dir"((?:(?!</g>).)*?>Tutti<)', r'class="dir tutti"\1', svg, flags=re.S)
            svg = ties_on_top(svg)
            svg = ties_over_breaks(svg, g['space'])
            svg = barlines_by_staff(svg)
            svg = no_stub_extenders(svg, g['space'])
            svg = extenders_over_breaks(svg, g['space'])
            svg = numbers_clear_of_marks(svg, g['space'])
            svg = chords_over_bar_numbers(svg, g['space'])
            svg = tempo_on_top(svg, g['space'], [mk['text'] for mk in self.carol.marks if mk['kind'] == 'tempo'])
            svg = staff_text_marks(svg, [mk['text'] for mk in self.carol.marks if mk['kind'] in ('text', 'textup')])
            svg = fit_top(svg)
            g = render.geometry(svg)
            self.cache[k] = (g['width'] / g['space'], g['height'] / g['space'], svg, g)
        return self.cache[k]


def ties_on_top(svg):
    """Verovio draws each bar's staff after the bar before's ties, so a tie over a barline lies under the next bar's
    staff lines: the ties are moved to the end of the drawing (the page's group, whose coordinates they share), on top"""
    tie = re.compile(r'<g [^>]*class="tie"[^>]*>(?:(?!</g>).)*</g>', re.S)
    ties = tie.findall(svg)
    if not ties:
        return svg
    svg = tie.sub('', svg)
    end = svg.index('</svg>', svg.index('class="definition-scale"'))
    close = svg.rindex('</g>', 0, end)            # the page's group closes last in its drawing
    return svg[:close] + ''.join(ties) + svg[close:]


def barlines_by_staff(svg):
    """a choral score's barlines stop at each staff, clear of the words between the staves: the stretches of barline
    Verovio draws between staves are taken out (the line joining the staves at the system's start is not a barline,
    and stays)"""
    staves = []
    for m in re.finditer(r'<g [^>]*class="staff"[^>]*>', svg):
        ys = [float(y) for y in re.findall(r'<path d="M[\d.]+ ([\d.]+) L', svg[m.end():m.end() + 2000])[:5]]
        if ys: staves.append((min(ys), max(ys)))
    if len({round(t) for t, _ in staves}) < 2:
        return svg
    def on_staff(m):
        y1, y2 = sorted((float(m.group(1)), float(m.group(2))))
        mid = (y1 + y2) / 2
        return m.group(0) if any(t - 1 <= mid <= b + 1 for t, b in staves) else ''
    def bar(g):
        return re.sub(r'<path d="M[\d.]+ ([\d.]+) L[\d.]+ ([\d.]+)"[^>]*/>', on_staff, g.group(0))
    return re.sub(r'<g [^>]*class="barLine"[^>]*>.*?</g>', bar, svg, flags=re.S)


def no_stub_extenders(svg, space):
    """an extender squeezed to a stub (the next note right under the word's end) reads as a full stop after the word:
    one shorter than 0.6 staff space is left out, as score_video.py does (SKILL.md 7.7). A hyphen is drawn as a short
    bar too, but at mid-height, not on the words' baseline"""
    def verse(m):
        g = m.group(0)
        y = re.search(r'<text[^>]* y="([\d.]+)"', g)
        fs = re.search(r'font-size="([\d.]+)px"', g)
        if not y or not fs:
            return g
        base, size = float(y.group(1)), float(fs.group(1))
        def rect(r):
            ry, w = float(r.group(1)), float(r.group(2))
            return '' if ry > base - 0.2 * size and w < 0.6 * space else r.group(0)
        return re.sub(r'<rect x="[\d.]+" y="([\d.]+)" height="[\d.]+" width="([\d.]+)" />', rect, g)
    return re.sub(r'<g [^>]*class="verse"[^>]*>.*?</g>\s*</g>', verse, svg, flags=re.S)


def lyric_clashes(svg):
    """-> [(first, next, gap, room)] for syllables on one row closer than the first one's printed width, as
    lyric_collisions.py measures them (SKILL.md 8.3): words that run into each other"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from lyric_collisions import width
    rows = {}
    for m in re.finditer(r'<g [^>]*class="verse"([^>]*)>(.*?)</g>\s*</g>', svg, re.S):
        dy = re.search(r'translate\(0, (-?[\d.]+)\)', m.group(1))
        t = re.search(r'<text x="([\d.]+)" y="([\d.]+)"', m.group(2))
        fs = re.findall(r'font-size="([\d.]+)px"', m.group(2))
        txt = ''.join(re.findall(r'>([^<>]+)</tspan>', m.group(2))).strip()
        if not t or not fs or not txt:
            continue
        y = float(t.group(2)) + (float(dy.group(1)) if dy else 0)
        rows.setdefault(round(y / 20), []).append((float(t.group(1)), txt, float(fs[-1])))
    out = []
    for row in rows.values():
        row.sort()
        for (x1, t1, f1), (x2, t2, _) in zip(row, row[1:]):
            if x2 - x1 < width(t1, f1):
                out.append((t1, t2, round(x2 - x1), round(width(t1, f1))))
    return out


NUM_SIZE = 250       # a bar number's size on the slides (slides.html), in the drawing's units


def chords_over_bar_numbers(svg, space):
    """bar numbers sit above each barline, and the chord symbols a row above them (DESIGN.md): Verovio sets both on
    one row, so a chord ending at a barline runs into its number. In a line where one does, every chord symbol is
    lifted clear of the numbers, and the drawing grows at the top to hold them"""
    nums = []
    for m in re.finditer(r'class="mNum[^"]*">(.*?)</g>', svg, re.S):
        x = re.search(r'<text x="([\d.]+)" y="([\d.]+)"', m.group(1))
        t = ''.join(re.findall(r'>([^<>]+)</tspan>', m.group(1))).strip()
        if x and t:
            w = 0.55 * NUM_SIZE * len(t) / 2 + 0.25 * space
            nums.append((float(x.group(1)) - w, float(x.group(1)) + w, float(x.group(2))))
    harms = [(m, re.search(r'<text x="[\d.]+" y="([\d.]+)"', m.group(0))) for m in
             re.finditer(r'<g [^>]*class="harm"[^>]*>.*?</g>', svg, re.S)]
    boxes = harm_boxes(svg)
    if not nums or not harms or len(boxes) != len(harms):
        return svg
    ys = [float(y.group(1)) for _, y in harms if y]
    if not ys:
        return svg
    base = min(ys)
    clash = any(a < n1 and b > n0 and abs(base - ny) < 400 for a, b, _ in boxes for n0, n1, ny in nums)
    if not clash:
        return svg
    nums_top = min(ny for _, _, ny in nums) - 0.75 * NUM_SIZE
    dy = base - (nums_top - 0.3 * space)
    def lift(m):
        g = m.group(0)
        old = re.search(r'transform="translate\(0, (-?[\d.]+)\)"', g[:g.index('>')])
        if old:
            return g.replace(old.group(0), f'transform="translate(0, {float(old.group(1)) - dy:.0f})"', 1)
        return g.replace('>', f' transform="translate(0, {-dy:.0f})">', 1)
    svg = re.sub(r'<g [^>]*class="harm"[^>]*>.*?</g>', lift, svg, flags=re.S)
    sizes = [float(v) for m, _ in harms for v in re.findall(r'font-size="([\d.]+)px"', m.group(0)) if float(v) > 0]
    return grow_top(svg, (base - dy) - 1.05 * max(sizes or [405]))


def grow_top(svg, need):
    """the drawing grown at the top to hold ink reaching up to `need` (in its units): the inner drawing's view starts
    higher, the outer one keeps its origin (the inner one is laid out from it) and grows taller"""
    inner = re.search(r'(<svg class="definition-scale"[^>]*viewBox=")(-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+)"', svg)
    y0 = float(inner.group(3))
    if need >= y0:
        return svg
    grow = y0 - need
    x0, w, h = float(inner.group(2)), float(inner.group(4)), float(inner.group(5))
    svg = svg.replace(inner.group(0), f'{inner.group(1)}{x0:g} {y0 - grow:.0f} {w:g} {h + grow:.0f}"', 1)
    outer = re.search(r'(<svg viewBox=")(-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+)"', svg)
    ox, oy, ow, oh = (float(v) for v in outer.groups()[1:])
    return svg.replace(outer.group(0), f'{outer.group(1)}{ox:g} {oy:g} {ow:g} {oh + grow / 10:.1f}"', 1)


def baseline(g):
    """a text group's baseline as drawn: its text's y and any translate on the group"""
    y = re.search(r'<text[^>]* y="(-?[\d.]+)"', g)
    dy = re.search(r'translate\(0, (-?[\d.]+)\)', g[:g.index('>')])
    return (float(y.group(1)) if y else 0) + (float(dy.group(1)) if dy else 0)


def tempo_on_top(svg, space, texts):
    """tempo marks (`@mark tempo`) on a row of their own over everything else above the staff, and rehearsal marks
    just over what is under them: Verovio sets them among the chord symbols, bar numbers and words; a rehearsal box at
    the line's start is moved in from the left edge, and one a tempo mark would cover goes over it"""
    squash = lambda t: re.sub(r'\s+', '', t)
    want = {squash(t) for t in texts}
    group = r'<g [^>]*class="(?:dir|reh)"[^>]*>.*?</g>'
    is_tempo = lambda g: 'class="dir"' in g[:g.index('>') + 1] and squash(''.join(re.findall(r'>([^<>]+)<', g))) in want
    is_reh = lambda g: 'class="reh"' in g[:g.index('>') + 1]
    found = [m.group(0) for m in re.finditer(group, svg, re.S) if is_tempo(m.group(0)) or is_reh(m.group(0))]
    if not found:
        return svg
    # the highest ink above the staff so far: chord symbols, bar numbers, words set above, the staff itself
    tops = [baseline(m.group(0)) - 0.8 * 405
            for m in re.finditer(r'<g [^>]*class="(?:harm|mNum[^"]*|verse)"[^>]*>.*?</g>', svg, re.S)
            if 'verse' not in m.group(0)[:m.group(0).index('>')] or 'transform' in m.group(0)[:m.group(0).index('>')]]
    staff = re.search(r'<g [^>]*class="staff"[^>]*>\s*<path d="M[\d.]+ ([\d.]+) L', svg)
    staff_top = float(staff.group(1)) if staff else space
    new_base = min(tops + [staff_top - space]) - 0.4 * space
    # each piece of ink above the staff with its extent, (x0, x1, top), for the rehearsal boxes
    inks, chord_row = [], staff_top - space
    for m in re.finditer(r'<g [^>]*class="(harm|mNum[^"]*|verse|dynam|dir)"[^>]*>.*?</g>', svg, re.S):
        g, head = m.group(0), m.group(0)[:m.group(0).index('>')]
        if (m.group(1) == 'verse' and 'transform' not in head) or g in found:
            continue
        x = re.search(r'<text x="(-?[\d.]+)"', g) or re.search(r' x="(-?[\d.]+)"', g)
        if not x:
            continue
        text = re.sub(r'\s+', ' ', ''.join(re.findall(r'>([^<>]+)<', g))).strip()
        size = max([float(v) for v in re.findall(r'font-size="([\d.]+)px"', g)] or [405]) or 405
        x0 = float(x.group(1))
        w = text_width(text, size) if m.group(1) == 'harm' else times_width(text, size) * 1.1 if text else space * 2
        inks.append((x0, x0 + w, baseline(g) - 0.8 * size))
        if m.group(1) == 'harm':
            chord_row = min(chord_row, baseline(g))
    tempo_spans = []
    for g in found:
        if is_tempo(g):
            x = re.search(r'<text x="([\d.]+)"', g)
            if x:
                x0 = float(x.group(1))
                tempo_spans.append((x0, x0 + times_width(''.join(re.findall(r'>([^<>]+)</tspan>', g)).strip(), 405) * 1.1))
    highest = [new_base - 0.9 * 405]
    def shift(g, dx, dy):
        old = re.search(r' transform="translate\((-?[\d.]+), (-?[\d.]+)\)"', g[:g.index('>')])
        if old:
            return g.replace(old.group(0), f' transform="translate({float(old.group(1)) + dx:.0f}, {float(old.group(2)) + dy:.0f})"', 1)
        return g.replace('>', f' transform="translate({dx:.0f}, {dy:.0f})">', 1)
    def move(m):
        g = m.group(0)
        if is_tempo(g):
            return shift(g, 0, new_base - baseline(g)).replace(' class="dir"', ' class="dir mark"', 1)
        if is_reh(g):
            r = re.search(r'<rect[^>]* x="(-?[\d.]+)" y="(-?[\d.]+)" height="([\d.]+)" width="([\d.]+)"', g)
            if not r:
                return g
            x, y, h, w = map(float, r.groups())
            dx = max(0.0, 0.15 * space - x)
            # just over what is under the box (with half a space either side), never lower than the chord row: a box
            # needn't clear a chord at the other end of the line, and stays clear of the clef
            under = [t for a, b, t in inks if a < x + dx + w + 0.5 * space and b > x + dx - 0.5 * space]
            bottom = min([t - 0.4 * space for t in under] + [chord_row, staff_top - 1.4 * space])
            if any(a < x + dx + w and b > x + dx for a, b in tempo_spans):
                bottom = new_base - 0.9 * 405 - 0.3 * space      # over the tempo mark
            highest.append(bottom - h - 0.2 * space)
            return shift(g, dx, bottom - (y + h))
        return g
    svg = re.sub(group, move, svg, flags=re.S)
    return grow_top(svg, min(highest))


def staff_text_marks(svg, texts):
    """staff text printed in the music (`@mark text`, "rit.") is no lyric: marked so the slides colour it as a mark
    and keep it in the game, where the words are hidden"""
    squash = lambda t: re.sub(r'\s+', '', t)
    want = {squash(t) for t in texts}
    def mark(m):
        g = m.group(0)
        if squash(''.join(re.findall(r'>([^<>]+)<', g))) in want:
            return g.replace(' class="dir"', ' class="dir mark"', 1)
        return g
    return re.sub(r'<g [^>]*class="dir"[^>]*>.*?</g>', mark, svg, flags=re.S) if want else svg


def numbers_clear_of_marks(svg, space):
    """the bar numbers are the slides' own, not the page's: one that a printed mark (a hairpin, a dynamic, staff text)
    runs into is left out, and the mark stays where the page has it (rehearsal boxes go to the top row instead)"""
    boxes = []
    for m in re.finditer(r'<g [^>]*class="hairpin"[^>]*>.*?</g>', svg, re.S):
        pts = [tuple(map(float, p.split(','))) for p in re.findall(r'(-?[\d.]+,-?[\d.]+)', m.group(0))]
        if pts:
            boxes.append((min(x for x, _ in pts), max(x for x, _ in pts), min(y for _, y in pts), max(y for _, y in pts)))
    for m in re.finditer(r'<g [^>]*class="dynam"[^>]*>.*?</g>', svg, re.S):
        t = re.search(r'<text x="([\d.]+)" y="([\d.]+)"', m.group(0))
        if t:
            x, y = map(float, t.groups())
            boxes.append((x - 0.5 * space, x + 3 * space, y - 2 * space, y + 0.5 * space))
    # staff text marks ("rit.", "(tenuto: beats 3-4)"), measured in the words' face
    for m in re.finditer(r'<g [^>]*class="dir mark"[^>]*>.*?</g>', svg, re.S):
        t = re.search(r'<text x="([\d.]+)" y="([\d.]+)"', m.group(0))
        txt = ''.join(re.findall(r'>([^<>]+)</tspan>', m.group(0))).strip()
        if t and txt and 'transform' not in m.group(0)[:m.group(0).index('>')]:
            x, y = map(float, t.groups())
            boxes.append((x, x + times_width(txt, 405), y - 0.8 * 405, y + 0.2 * 405))
    if not boxes:
        return svg
    def num(m):
        t = re.search(r'<text x="([\d.]+)" y="([\d.]+)"', m.group(0))
        if not t:
            return m.group(0)
        x, y = map(float, t.groups())
        w = 0.6 * NUM_SIZE
        hit = any(x0 - 0.6 * space < x + w and x1 + 0.6 * space > x - w and y0 - 0.4 * space < y and y1 + 0.4 * space > y - 0.75 * NUM_SIZE
                  for x0, x1, y0, y1 in boxes)
        return '' if hit else m.group(0)
    return re.sub(r'<g [^>]*class="mNum[^"]*"[^>]*>.*?</g>\s*', num, svg, flags=re.S)


_times = None


def times_width(text, size):
    """a syllable's width in the words' face (Verovio's Times), in the drawing's units"""
    global _times
    if _times is None:
        from PIL import ImageFont
        _times = ImageFont.truetype('/System/Library/Fonts/Supplemental/Times New Roman.ttf', 1000)
    return _times.getlength(text) * size / 1000


def extenders_over_breaks(svg, space):
    """the parts of extender lines Verovio can't draw, as an engraver draws a line across a system break (SKILL.md
    2.5): from a syllable held past the line's end (marked U+2060 by render.ended_extenders) to the end of the staff,
    and, at a line's start, under the notes still held from the line before (an invisible syllable U+2063 on the
    first, U+2064 on the last). The line sits where Verovio draws its own: just above the words' baseline"""
    staff_end = max((float(x) for x in re.findall(r'<g [^>]*class="staff"[^>]*>\s*<path d="M[\d.]+ [\d.]+ L([\d.]+)', svg)),
                    default=0)
    marks = []
    def scan(m):
        g = m.group(0)
        t = re.search(r'<text x="([\d.]+)" y="([\d.]+)"', g)
        fs = [float(v) for v in re.findall(r'font-size="([\d.]+)px"', g) if float(v) > 0]
        txt = ''.join(re.findall(r'>([^<>]+)</tspan>', g))
        if not t or not any(c in txt for c in '\u2060\u2063\u2064'):
            return g
        x, y, size = float(t.group(1)), float(t.group(2)), max(fs or [405])
        h = round(22 * size / 405)
        clean = g.replace('\u2060', '').replace('\u2063', '').replace('\u2064', '')
        rect = ''
        if '\u2060' in txt:
            word = txt.replace('\u2060', '').strip()
            x0 = x + times_width(word, size) + 0.12 * size
            if staff_end - x0 > 0.6 * space:
                rect = f'<rect x="{x0:.0f}" y="{y - h:.0f}" height="{h}" width="{staff_end - x0:.0f}" />'
        key = ''
        if '\u2063' in txt:
            key = f'<!--lead{len(marks)}-->'
            marks.append(['first', x, y, h, len(marks)])
        if '\u2064' in txt:
            marks.append(['last', x, y, h, len(marks)])
        return clean.replace('</text>', '</text>' + rect + key, 1)
    svg = re.sub(r'<g [^>]*class="verse"[^>]*>.*?</g>\s*</g>', scan, svg, flags=re.S)
    # each leading segment: from a little before its first note to past the head of its last
    for i, (kind, x, y, h, n) in enumerate(marks):
        if kind != 'first':
            continue
        end = next((m for m in marks[i:] if m[0] == 'last' and abs(m[2] - y) < 1), None)
        if not end:
            continue
        x0, x1 = x - 1.0 * space, end[1] + 1.3 * space
        svg = svg.replace(f'<!--lead{n}-->', f'<rect x="{x0:.0f}" y="{y - h:.0f}" height="{h}" width="{x1 - x0:.0f}" />', 1)
    return re.sub(r'<!--lead\d+-->', '', svg)


def ties_over_breaks(svg, space):
    """the halves of a tie over a line break, which Verovio can't draw (render marks the note `tie[i][o]…`): from the
    staff's start into the note, and from the note to the staff's end, on the side away from its stem, as a tie
    crossing a system break is drawn (SKILL.md 2.5)"""
    staff_end = max((float(x) for x in re.findall(r'<g [^>]*class="staff"[^>]*>\s*<path d="M[\d.]+ [\d.]+ L([\d.]+)', svg)),
                    default=0)
    starts = [float(x) for x in re.findall(r'<g [^>]*class="(?:keySig|clef|meterSig)"[^>]*>\s*<use[^>]*translate\(([\d.]+)', svg)]
    arcs = []
    def arc(x0, x1, y, d):
        mid, bow = (x0 + x1) / 2, y + d * min(1.0, 0.25 + (x1 - x0) / space * 0.12) * space
        return (f'<g class="tie"><path d="M{x0:.0f} {y:.0f} Q{mid:.0f} {bow:.0f} {x1:.0f} {y:.0f} '
                f'Q{mid:.0f} {bow - d * 0.22 * space:.0f} {x0:.0f} {y:.0f} Z" /></g>')
    for m in re.finditer(r'<g [^>]*data-id="tie(i?)(o?)\d+([udn])"[^>]*class="(?:note|chord)"[^>]*>(.*?)</g>\s*</g>', svg, re.S):
        tin, tout, stem = m.group(1), m.group(2), m.group(3)
        d = 1 if stem == 'u' else -1                      # under a head whose stem goes up, else over it
        for h in re.finditer(r'<use[^>]*transform="translate\(([\d.]+),\s*([\d.]+)\)', m.group(4)):
            x, y = float(h.group(1)), float(h.group(2))
            y0 = y + d * 0.55 * space
            if tin:
                left = max([v + 1.2 * space for v in starts if v < x] or [x - 2.5 * space])
                arcs.append(arc(min(left, x - 1.2 * space), x + 0.1 * space, y0, d))
            if tout:
                arcs.append(arc(x + 1.1 * space, max(staff_end - 0.3 * space, x + 2.4 * space), y0, d))
    if not arcs:
        return svg
    end = svg.index('</svg>', svg.index('class="definition-scale"'))
    close = svg.rindex('</g>', 0, end)
    return svg[:close] + ''.join(arcs) + svg[close:]


def fit_top(svg):
    """the drawing's top grown to its highest text (chord symbols, words, marks, bar numbers, wherever they were
    moved), so nothing lies outside it: the courtesy window crops at the drawing's edge, and the page stacks lines by
    their drawn heights"""
    ys = []
    for m in re.finditer(r'<g [^>]*class="(?:harm|verse|dir[^"]*|reh|mNum[^"]*|dynam|tempo)"[^>]*>.*?</g>', svg, re.S):
        g = m.group(0)
        if '<text' not in g:
            continue
        size = max([float(v) for v in re.findall(r'font-size="([\d.]+)px"', g) if float(v) > 0] or [405])
        ys.append(baseline(g) - 1.05 * size)
        r = re.search(r'<rect[^>]* y="(-?[\d.]+)"', g)
        if r and 'class="reh"' in g[:g.index('>') + 1]:
            dy = re.search(r'translate\(-?[\d.]+, (-?[\d.]+)\)', g[:g.index('>')])
            ys.append(float(r.group(1)) + (float(dy.group(1)) if dy else 0) - 40)
    return grow_top(svg, min(ys)) if ys else svg


def section_verses(carol, sec):
    return ['R'] if sec == 'R' else carol.verses


def pack(carol, meas, cfg, sec, first_line):
    """-> [first bar (as sung) of each line of a section]. Every line must fit the width, in every view and verse (its
    courtesy bar is on a row of its own). Among the ways to break the section that do, the one with the fewest lines,
    ending where the words and music break most strongly (strength()), with lines of even length; `max_bars` in set.json
    caps a line's bars."""
    occs = carol.sections[sec]
    verses = section_verses(carol, sec)
    n = len(occs)

    def opening(occ, view, v):
        """on a two-row page, the room a line ending before `occ` needs after it: the gap and that bar, drawn alone"""
        svg, g = meas.width([occ], view, v, False)[2:]
        b = first_bar(svg, g, 1)
        return cfg['courtesy_gap'] + (b['right'] - b['left'] if b else 0)

    # a section's last line is followed by some section's first bar, which one depends on the order: room for the widest
    heads = [o[0] for o in carol.sections.values()]

    def fits(i, j):
        run = occs[i:j + 1]
        fill = 0
        for view in render.VIEWS:
            wb = budget(cfg, view)[0]
            for v in verses:
                w = meas.width(run, view, v, first_line and i == 0)[0]
                if rows(cfg) == 2:
                    w += max(opening(o, view, v) for o in ([occs[j + 1]] if j + 1 < n else heads))
                if w > wb or len(run) > cfg.get('max_bars', 99):
                    return None
                fill = max(fill, w / wb)
        return fill

    best = {n: (0, None)}
    for i in range(n - 1, -1, -1):
        options = []
        for j in range(i, n):
            f = fits(i, j)
            if f is None:
                if j == i:                                   # not even one bar fits: take it, and the fit check says so
                    options.append((1000 + best[j + 1][0], j))
                break
            s = 2 if j == n - 1 else strength(carol, occs[j], verses, occs[j + 1])
            cost = 10 + {2: 0, 1: 4, 0: 40}[s] + 6 * (1 - f) ** 2 + best[j + 1][0]
            options.append((cost, j))
        best[i] = min(options)
    starts, i = [], 0
    while i < n:
        starts.append(occs[i])
        i = best[i][1] + 1
    return starts


def lines_of(carol, sec, starts):
    occs = carol.sections[sec]
    idx = [occs.index(s) for s in starts] + [len(occs)]
    return [occs[a:b] for a, b in zip(idx, idx[1:])]


def key_name(carol, chords):
    last = chords[-1]['symbol'].split('/')[0]
    return last if last in (KEYS[carol.fifths], MINOR[carol.fifths] + 'm') else KEYS[carol.fifths]


def build(folder, shrink=None):
    """a song's slides; `shrink` ({view: factor}) draws its notes smaller than the set's size, which build() itself asks
    for once when a line is too tall for its slot at that size (a song shown on two staves)"""
    carol = Carol(folder)
    errs = carol.errors()
    if errs:
        print('\n'.join(f'  transcription: {e}' for e in errs)); return False
    cfg = set_config(folder)
    for view, f in (shrink or {}).items():
        cfg['space'][view] *= f
    jpath = os.path.join(folder, 'carol.json')
    dec = json.load(open(jpath)) if os.path.exists(jpath) else {}
    if 'rows' in dec:
        cfg['rows'] = dec['rows']           # a page of two rows, the courtesy bar ending the bottom line (rows())
    # a song's own note size, as a share of the set's (`"size": 1.3` in carol.json): its lines are packed to fit at that
    # size, so are shorter and the notes bigger
    for view in cfg['space']:
        cfg['space'][view] *= dec.get('size', 1)
    if carol.printed_chords is not None:
        # the score prints its chords: those, as transcribed in carol.txt, never worked out or kept in carol.json
        chords = carol.printed_chords
        dec.pop('chords', None)
    elif 'chords' in dec:
        chords = [{'bar': c['bar'], 'at': F(c['at']), 'symbol': c['symbol']} for c in dec['chords']]
    else:
        chords = chordmod.work_out(carol)
    review = chordmod.review(carol, chordmod.work_out(carol)) if 'chords' not in dec and carol.printed_chords is None else []
    meas = Measure(carol, chords, dec.get('spacing'))
    # line breaks per section, as the bars where lines start (a list alone is the verse's, as older files have it)
    starts = dec.get('breaks')
    if isinstance(starts, list): starts = {'V': [str(s) for s in starts]}
    starts = dict(starts or {})
    missing = [sec for sec in carol.sections if sec not in starts]
    if missing:
        # how big the notes can be is set by the height: two lines and the courtesy row. Pack once to find the lines'
        # height, then pack again as wide as the picture allows at that size, so lines fill the width with more bars
        # rather than leave it empty (`max_bars` in set.json caps them, if it's there)
        first = {sec: starts.get(sec) or pack(carol, meas, cfg, sec, sec == 'V') for sec in carol.sections}
        wide = json.loads(json.dumps(cfg))
        for view in render.VIEWS:
            T = B = 0
            for sec in carol.sections:
                for run in lines_of(carol, sec, first[sec]):
                    for v in section_verses(carol, sec):
                        _, h, _, g = meas.width(run, view, v, sec == 'V' and run[0] == carol.sections['V'][0])
                        T = max(T, g['staff_top'] / g['space']); B = max(B, h - g['staff_top'] / g['space'])
            room = PICTURE * 9 / 16 - cfg['tag'] - cfg['pad']
            wide['space'][view] = max(cfg['space'][view], 0.98 * room / (rows(cfg) * (T + B) + (rows(cfg) - 1) * cfg['row_gap']))
        wide_starts = {sec: pack(carol, meas, wide, sec, sec == 'V') for sec in missing}
        # a carol whose lines already fill the width at a smaller size can keep those (four bars at most) when that saves
        # lines and costs little in note size: whichever packing has fewer lines, unless its notes are 8% smaller
        four = json.loads(json.dumps(cfg)); four['max_bars'] = 4
        four_starts = {sec: pack(carol, meas, four, sec, sec == 'V') for sec in missing}
        def lines_and_size(st):
            allst = dict(starts, **st)
            runs = [(sec, r) for sec in carol.sections for r in lines_of(carol, sec, allst[sec])]
            size = 99
            for view in render.VIEWS:
                T = B = W = 0
                for sec, r in runs:
                    for v in section_verses(carol, sec):
                        w, h, _, g = meas.width(r, view, v, sec == 'V' and r[0] == carol.sections['V'][0])
                        T = max(T, g['staff_top'] / g['space']); B = max(B, h - g['staff_top'] / g['space']); W = max(W, w)
                width = PICTURE * cfg['panel'] - 2 * cfg['pad']
                height = PICTURE * 9 / 16 - cfg['tag'] - cfg['pad']
                size = min(size, width / W, height / (rows(cfg) * (T + B) + (rows(cfg) - 1) * cfg['row_gap']))
            return len(runs), size
        (na, sa), (nb, sb) = lines_and_size(wide_starts), lines_and_size(four_starts)
        starts.update(four_starts if nb < na and sb >= 0.92 * sa else wide_starts)
    lines, sec_lines = [], {}           # every line: the bars of a section as sung
    for sec in carol.sections:
        for run in lines_of(carol, sec, starts[sec]):
            sec_lines.setdefault(sec, []).append(len(lines)); lines.append(run)
    order = dec.get('order') or [x for v in carol.verses for x in ([v, 'R'] if 'R' in carol.sections else [v])]
    sequence = []                       # the song as sung: (line index, verse) in order
    for part in order:
        for k in sec_lines[carol.section_of(part)]:
            sequence.append((k, part))
    # the intro: a printed one (the song opens with bars where every voice shown rests: the piano's), else the end of the
    # verse, as a carol's accompanist plays it
    printed_intro = []
    for b in carol.bars:
        if any(e['pitches'] for v in carol.show for e in carol.notes[v][b]):
            break
        printed_intro.append(b)
    verse_end = [bar_of(o) for o in lines[sec_lines['V'][-1]]]
    intro = dec.get('intro') or printed_intro or verse_end

    ok = True
    out = os.path.join(folder, '_build')
    svgdir = os.path.join(out, 'svg.new')
    shutil.rmtree(svgdir, ignore_errors=True)
    os.makedirs(svgdir)
    drawn, worst, too_tall = {}, {}, {}
    for view in render.VIEWS:
        wb, hb = budget(cfg, view)
        for k, v in sorted(set(sequence)):
            # the time signature once, where the song starts, not at every verse
            first = k == 0 and v == order[0]
            w, h, svg, g = meas.width(lines[k], view, v, first)
            name = f'{view}-L{k + 1}-V{v}.svg'
            open(os.path.join(svgdir, name), 'w').write(svg)
            drawn[(view, k, v)] = {'svg': name, 'w': w, 'h': h, 'staff_top': g['staff_top'] / g['space'],
                                   'words': words_y(svg, g), 'bar1': first_bar(svg, g, 1 if rows(cfg) == 2 else 2),
                                   'staves': staff_tops(svg, g)}

            if w > wb + 1e-6:
                ok = False
                print(f'  FIT {view} line {k + 1} verse {v}: {w:.1f} spaces, budget {wb:.1f}')
            worst[view] = max(worst.get(view, 0), h)
        if rows(cfg) == 2:
            # a two-row page is laid out for the two lines on it (slides.html): each line as sung with the next, a row
            # gap between them, fits the height
            room = (PICTURE * 9 / 16 - cfg['tag'] - cfg['pad']) / cfg['space'][view]
            pairs = [drawn[(view, k, v)]['h'] + cfg['row_gap'] + drawn[(view, k2, v2)]['h']
                     for (k, v), (k2, v2) in zip(sequence, sequence[1:])] or [worst[view]]
            if max(pairs) > room:
                ok = False
                print(f'  FIT {view}: two lines are {max(pairs):.1f} spaces tall, the page {room:.1f}')
                too_tall[view] = 0.99 * room / max(pairs)
        elif worst[view] > hb:
            ok = False
            print(f'  FIT {view}: a line is {worst[view]:.1f} spaces tall, a slot {hb:.1f}')
            # the note size that makes the tallest line fit: a slot is a third of the height, less two row gaps
            room = (PICTURE * 9 / 16 - cfg['tag'] - cfg['pad']) / rows(cfg) / cfg['space'][view]
            too_tall[view] = 0.99 * room / (worst[view] + cfg['row_gap'] * (rows(cfg) - 1) / rows(cfg))
    # on a two-row page, each line with the courtesy bar after it (the next line's, as sung) fits the width
    if rows(cfg) == 2:
        for view in render.VIEWS:
            wb = budget(cfg, view)[0]
            for (k, v), (k2, v2) in zip(sequence, sequence[1:]):
                a, b = drawn[(view, k, v)], drawn[(view, k2, v2)]
                need = a['w'] + cfg['courtesy_gap'] + (b['bar1']['right'] - b['bar1']['left'] if b['bar1'] else 0)
                if need > wb + 1e-6:
                    ok = False
                    print(f'  FIT {view} line {k + 1} verse {v} with its courtesy bar: {need:.1f} spaces, budget {wb:.1f}')
    # every line shows a first bar the courtesy window can frame
    for (view, k, v), d in drawn.items():
        if not d['bar1']:
            ok = False
            print(f'  COURTESY {view} line {k + 1} verse {v}: no first bar found to show as a courtesy bar')
    # every bar as often as it's sung
    sung = [bar_of(o) for k, v in sequence for o in lines[k]]
    for b in carol.bars:
        want = sum(sum(1 for o in carol.sections[carol.section_of(p)] if bar_of(o) == b) for p in order)
        if sung.count(b) != want:
            ok = False
            print(f'  ORDER bar {b} is shown {sung.count(b)} times, sung {want}')
    # chord symbols far enough apart to read
    for (view, k, v), d in drawn.items():
        if view != 'tune' or v != sequence[0][1]: continue
        svg = open(os.path.join(svgdir, d['svg'])).read()
        boxes = harm_boxes(svg)
        for (x0, x1, t0), (y0, y1, t1) in zip(boxes, boxes[1:]):
            if y0 - x1 < 0.3 * CHORD_GAP * 180:
                ok = False
                print(f'  CHORDS line {k + 1}: {t0} runs into {t1}')
    if review:
        print('  chords to look at (a note struck on the beat outside its chord):')
        for bar, at, sym, odd in review:
            print(f'    bar {bar} beat {at / chordmod.beat_len(carol.meter_at(bar)) + 1}: {sym} under {", ".join(odd)}')
    # smaller notes make room for more bars a line, which may make a taller line: a few rounds at most
    if not ok and too_tall and min((shrink or {'': 1}).values()) > 0.5:
        shutil.rmtree(svgdir)
        f = min(too_tall.values()) * min((shrink or {'': 1}).values())
        print(f'  so its notes are drawn at {f:.0%} of the set\'s size, and it is built again')
        return build(folder, {view: f for view in render.VIEWS})
    if not ok:
        shutil.rmtree(svgdir)
        return False

    # decisions written back, so a person can edit them
    dec.setdefault('title', carol.title)
    dec.setdefault('breaks', starts)
    dec.setdefault('order', order)
    dec.setdefault('intro', intro)
    if carol.printed_chords is None:
        dec.setdefault('chords', [{'bar': c['bar'], 'at': str(c['at']), 'symbol': c['symbol']} for c in chords])
    json.dump(dec, open(jpath, 'w'), indent=1)

    slot = {view: worst[view] for view in render.VIEWS}
    slides = {
        'title': carol.title, 'key': key_name(carol, chords), 'meter': '%d/%d' % carol.meter,
        'verses': carol.verses, 'refrain': 'R' in carol.sections, 'order': order,
        'intro': {'bars': [intro[0], intro[-1]],
                  'what': 'end of the verse' if intro == verse_end else 'as printed' if intro == printed_intro else ''},
        'courtesy_gap': cfg['courtesy_gap'], 'slot': slot, 'config': cfg, 'rows': rows(cfg),
        'lines': [{'bars': [bar_of(o) for o in lines[k]], 'verse': v, 'text': words_of(carol, lines[k], v),
                   # a song of one verse and no refrain numbers nothing
                   'label': 'Ref.' if v == 'R' else ('' if len(carol.verses) == 1 and 'R' not in carol.sections else v),
                   'views': {view: drawn[(view, k, v)] for view in render.VIEWS}} for k, v in sequence],
    }
    final = os.path.join(out, 'svg')
    shutil.rmtree(final, ignore_errors=True)
    os.rename(svgdir, final)
    json.dump(slides, open(os.path.join(out, 'slides.json'), 'w'), indent=1)
    print(f'  {len(lines)} lines, {len(sequence)} slides lines in order {" ".join(order)}; key {slides["key"]}')
    return True


def words_of(carol, bars, verse):
    """a line's words as they read, a word's syllables run together: the top voice's, or in a bar it rests, the next
    shown voice's"""
    syls = [carol.syllables(verse, v) for v in carol.show]
    out = ''
    for o in bars:
        row = next((sy[o] for sy in syls if any(sy[o])), syls[0][o])
        for s in row:
            if not s: continue
            out += s['text'] + ('' if s['syllabic'] in ('begin', 'middle') else ' ')
    return out.strip()


def first_bar(svg, g, bars=2):
    """where a line's first bars are (up to `bars` of them), in spaces: from just before its first note to just past the
    barline that ends them. The slides show the next line's opening through this window as the courtesy bars, so they
    are those bars exactly."""
    xs = [float(x) for x in re.findall(r'class="(?:notehead|rest|mRest)"[^>]*>\s*<use[^>]*translate\(([\d.]+)', svg)]
    if not xs:
        return None
    start = min(xs)
    barlines = sorted(float(x) for x in re.findall(r'class="barLine"[^>]*>\s*<path d="M([\d.]+) ', svg))
    ends = [x for x in barlines if x > start]
    end = ends[bars - 1] if len(ends) >= bars else (ends[-1] if ends else g['width'])
    return {'left': (start - 0.6 * g['space']) / g['space'], 'right': (end + 0.4 * g['space']) / g['space']}


def words_y(svg, g):
    """the baseline of the line's words, in spaces from the top, and where the first syllable starts; None without words"""
    m = re.search(r'class="verse"[^>]*>.*?<text x="([\d.]+)" y="([\d.]+)"', svg, re.S)
    return {'x': float(m.group(1)) / g['space'], 'y': (float(m.group(2)) - g.get('top', 0)) / g['space']} if m else None


def staff_tops(svg, g):
    """the top line of each staff, in spaces"""
    tops = []
    for m in re.finditer(r'<g[^>]*class="staff"[^>]*>', svg):
        ys = re.findall(r'<path d="M\d+ (\d+) L', svg[m.end():m.end() + 3000])
        if ys: tops.append((float(ys[0]) - g.get('top', 0)) / g['space'])
    return sorted(set(tops))[:2]


_din = None


def text_width(text, size):
    """a chord symbol's width at `size` in the face the slides draw chord symbols in (slides.html: DIN Condensed), its
    sharps and flats (which that face lacks, so the browser borrows them, an em wide) counted so; without the face,
    0.55 em a character"""
    global _din
    if _din is None:
        try:
            from PIL import ImageFont
            _din = ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', 1000)
        except Exception:
            _din = False
    if not _din:
        return 0.55 * size * max(len(text), 1)
    acc = sum(text.count(c) for c in '\u266f\u266d\u266e')     # borrowed from a symbol face: an em each (measured
    plain = ''.join(c for c in text if c not in '\u266f\u266d\u266e')   # in the slides page, 2026-12-15)
    return (_din.getlength(plain) / 1000 + acc) * size


# chord symbols want this many staff spaces between them; a line is spaced wider for them up to MAX_LINEAR (Verovio's
# spacingLinear, 0.25 by default: wider costs bars per line fast), and past that its crowded symbols are drawn smaller
CHORD_GAP, MAX_LINEAR = 0.6, 0.4


def shrink_harms(svg, space, least=0.7):
    """each chord symbol that runs within a staff space of the next drawn smaller to clear it, to `least` at most"""
    groups = list(re.finditer(r'class="harm"[^>]*>(.*?)</g>', svg, re.S))
    boxes = harm_boxes(svg)
    if len(boxes) != len(groups):
        return svg
    order = sorted(range(len(groups)), key=lambda i: boxes_x(groups[i].group(1)))
    factor = {}
    for a, b in zip(order, order[1:]):
        xa, xb = boxes_x(groups[a].group(1)), boxes_x(groups[b].group(1))
        wa = sorted(boxes)[order.index(a)][1] - xa
        if xb - (xa + wa) < CHORD_GAP * space and wa > 0:
            factor[a] = max(least, (xb - CHORD_GAP * space - xa) / wa)
    if not factor:
        return svg
    out, last = '', 0
    for i, m in enumerate(groups):
        out += svg[last:m.start(1)]
        body = m.group(1)
        if i in factor:
            f = factor[i]
            body = re.sub(r'font-size="([\d.]+)px"', lambda q: f'font-size="{float(q.group(1)) * f:.0f}px"', body)
            body = re.sub(r'dx="(-?[\d.]+)"', lambda q: f'dx="{float(q.group(1)) * f:.0f}"', body)
        out += body
        last = m.end(1)
    return out + svg[last:]


def boxes_x(body):
    m = re.search(r'x="([\d.]+)"', body)
    return float(m.group(1)) if m else 0.0


def harm_boxes(svg):
    """-> [(x0, x1, text)] of each chord symbol, its width measured in the slides' chord face"""
    out = []
    for m in re.finditer(r'class="harm"[^>]*>(.*?)</g>', svg, re.S):
        x = re.search(r'x="([\d.]+)"', m.group(1))
        # the text's own size: the wrapping <text> says 0px, the tspans inside the real size
        sizes = [float(v) for v in re.findall(r'font-size="([\d.]+)px"', m.group(1))]
        text = re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', m.group(1)))
        if x:
            fs = max(sizes, default=400) or 400
            out.append((float(x.group(1)), float(x.group(1)) + text_width(text, fs), text))
    return sorted(out)


if __name__ == '__main__':
    bad = 0
    for f in sys.argv[1:]:
        print(os.path.basename(f.rstrip('/')))
        if not build(f): bad += 1
    sys.exit(1 if bad else 0)
