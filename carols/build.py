#!/usr/bin/env python3
"""Builds a carol's slides from its song folder: chords, lines, the order they're sung in, and every line drawn in every
view, with the checks DESIGN.md lists.

    python3 carols/build.py SONG-FOLDER [SONG-FOLDER ...]

Reads `carol.txt` (carol.py) and, if it's there, `carol.json`, the decisions made for this carol: `breaks` (the bars each
line starts at), `chords` (as {bar, at, symbol}), `order` (verses and refrain, e.g. ["1", "R", "2", "R"]) and `intro`
(bars). Anything missing is worked out and written back to `carol.json` as a guess to be edited; anything there is kept.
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
    def __init__(self, carol, chords):
        self.carol, self.chords, self.cache = carol, chords, {}

    def width(self, bars, view, verse, first):
        k = (tuple(bars), view, verse, first)
        if k not in self.cache:
            xml = render.line_xml(self.carol, bars, view, verse, self.chords, first)
            # Verovio spaces notes, not chord symbols: where symbols change faster than the notes they crowd each
            # other, so the line is spaced wider, step by step, until CHORD_GAP is between each
            lin = 0.25
            while True:
                svg = render.svg_of(xml, {'spacingLinear': lin})
                g = render.geometry(svg)
                boxes = harm_boxes(svg)
                if lin >= MAX_LINEAR or all(b[0] - a[1] >= CHORD_GAP * g['space'] for a, b in zip(boxes, boxes[1:])):
                    break
                lin = min(MAX_LINEAR, round(lin + 0.05, 2))
            # Verovio keeps short notes at a fixed distance however wide it spaces the rest: chord changes an eighth
            # apart may still crowd. Those symbols are drawn smaller, to 70% at the least, as a fake book squeezes them
            svg = shrink_harms(svg, g['space'])
            # the Tutti label stays when the words are hidden for the game
            svg = re.sub(r'(?<= )class="dir"((?:(?!</g>).)*?>Tutti<)', r'class="dir tutti"\1', svg, flags=re.S)
            svg = ties_on_top(svg)
            svg = barlines_by_staff(svg)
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
    meas = Measure(carol, chords)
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
    return {'x': float(m.group(1)) / g['space'], 'y': float(m.group(2)) / g['space']} if m else None


def staff_tops(svg, g):
    """the top line of each staff, in spaces"""
    tops = []
    for m in re.finditer(r'<g[^>]*class="staff"[^>]*>', svg):
        ys = re.findall(r'<path d="M\d+ (\d+) L', svg[m.end():m.end() + 3000])
        if ys: tops.append(float(ys[0]) / g['space'])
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
