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
from carol import Carol
import chords as chordmod
import render

PICTURE = 720
DEFAULTS = {'panel': 1.0, 'pad': 14, 'tag': 44, 'courtesy_gap': 2.0, 'opacity': 0.62, 'row_gap': 2.5,
            'space': {'tune': 5.6, 'root': 5.6}, 'max_bars': 4}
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


def budget(cfg, view):
    """the width a line may take, and the height of one row, in staff spaces: two lines and, under them on a row of its
    own, the courtesy bar"""
    sp = cfg['space'][view]
    width = PICTURE * cfg['panel'] - 2 * cfg['pad']
    height = (PICTURE * 9 / 16 - cfg['tag'] - cfg['pad']) / 3
    return width / sp, height / sp - cfg['row_gap'] * 2 / 3          # two gaps between the three rows


def strength(carol, bar):
    """how strongly the music invites a line to end after this bar: 2 at punctuation in most verses or a rest, 1 at a
    word's end on a long note, else 0"""
    top = carol.notes[carol.voices[0]][bar]
    if not top[-1]['pitches']:
        return 2
    verses = ['R'] if carol.refrain and bar in carol.refrain else carol.verses
    ends = []
    for v in verses:
        syl = [s for s in carol.syllables(v)[bar] if s]
        ends.append(bool(syl) and bool(PUNCT.search(syl[-1]['text'])))
    if sum(ends) * 2 > len(ends):
        return 2
    bl = chordmod.beat_len(carol.meter)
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
            svg = render.svg_of(render.line_xml(self.carol, bars, view, verse, self.chords, first))
            g = render.geometry(svg)
            self.cache[k] = (g['width'] / g['space'], g['height'] / g['space'], svg, g)
        return self.cache[k]


def courtesy(meas, bar, view, verse):
    """a bar drawn alone, cropped to its notes: -> (svg, geometry, width in spaces, left crop in svg units)"""
    _, _, svg, g = meas.width([bar], view, verse, False)
    # where the bar's content starts: after the clef and key, at the first note, rest or chord symbol
    xs = [float(x) for x in re.findall(r'class="(?:notehead|rest)"[^>]*>\s*<use[^>]*translate\(([\d.]+)', svg)]
    xs += [float(x) for x in re.findall(r'class="harm"[^>]*>\s*<text[^>]*?x="([\d.]+)"', svg)]
    left = (min(xs) - 0.6 * g['space']) if xs else 0
    return svg, g, (g['width'] - left) / g['space'], left


def pack(carol, meas, cfg, verses_for):
    """-> [first bar of each line]. Every line must fit the width, in every view and verse (its courtesy bar is on a row
    of its own). Among the ways to break the song that do, the one with the fewest lines, ending where the words and
    music break most strongly (strength()), with lines of even length; `max_bars` in set.json caps a line's bars."""
    bars = carol.bars
    n = len(bars)

    def fits(i, j):
        run = bars[i:j + 1]
        if carol.refrain and (set(run) & set(carol.refrain)) and (set(run) - set(carol.refrain)):
            return None                                      # a line never mixes verse and refrain
        fill = 0
        for view in render.VIEWS:
            wb = budget(cfg, view)[0]
            for v in verses_for(run[0]):
                w = meas.width(run, view, v, i == 0)[0]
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
            s = 2 if j == n - 1 else strength(carol, bars[j])
            cost = 10 + {2: 0, 1: 4, 0: 40}[s] + 6 * (1 - f) ** 2 + best[j + 1][0]
            options.append((cost, j))
        best[i] = min(options)
    starts, i = [], 0
    while i < n:
        starts.append(bars[i])
        i = best[i][1] + 1
    return starts


def lines_of(carol, starts):
    out = []
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else None
        out.append([b for b in carol.bars if b >= s and (e is None or b < e)])
    return out


def key_name(carol, chords):
    last = chords[-1]['symbol'].split('/')[0]
    return last if last in (KEYS[carol.fifths], MINOR[carol.fifths] + 'm') else KEYS[carol.fifths]


def build(folder):
    carol = Carol(folder)
    errs = carol.errors()
    if errs:
        print('\n'.join(f'  transcription: {e}' for e in errs)); return False
    cfg = set_config(folder)
    jpath = os.path.join(folder, 'carol.json')
    dec = json.load(open(jpath)) if os.path.exists(jpath) else {}
    if 'chords' in dec:
        chords = [{'bar': c['bar'], 'at': F(c['at']), 'symbol': c['symbol']} for c in dec['chords']]
    else:
        chords = chordmod.work_out(carol)
    review = chordmod.review(carol, chordmod.work_out(carol)) if 'chords' not in dec else []
    meas = Measure(carol, chords)
    verses_for = lambda b: ['R'] if carol.refrain and b in carol.refrain else carol.verses
    starts = dec['breaks'] if 'breaks' in dec else pack(carol, meas, cfg, verses_for)
    lines = lines_of(carol, starts)
    order = dec.get('order') or [x for v in carol.verses for x in ([v, 'R'] if carol.refrain else [v])]
    verse_lines = [k for k, l in enumerate(lines) if not (carol.refrain and l[0] in carol.refrain)]
    refrain_lines = [k for k, l in enumerate(lines) if carol.refrain and l[0] in carol.refrain]
    sequence = []                       # the song as sung: (line index, verse) in order
    for part in order:
        for k in (refrain_lines if part == 'R' else verse_lines):
            sequence.append((k, part))
    intro = dec.get('intro') or lines[verse_lines[-1]]

    ok = True
    out = os.path.join(folder, '_build')
    svgdir = os.path.join(out, 'svg.new')
    shutil.rmtree(svgdir, ignore_errors=True)
    os.makedirs(svgdir)
    drawn, worst = {}, {}
    for view in render.VIEWS:
        wb, hb = budget(cfg, view)
        for k, v in sorted(set(sequence)):
            w, h, svg, g = meas.width(lines[k], view, v, k == 0)
            name = f'{view}-L{k + 1}-V{v}.svg'
            open(os.path.join(svgdir, name), 'w').write(svg)
            csvg, cg, cw, left = courtesy(meas, lines[k][0], view, v)
            cname = f'{view}-C{k + 1}-V{v}.svg'
            open(os.path.join(svgdir, cname), 'w').write(csvg)
            drawn[(view, k, v)] = {'svg': name, 'w': w, 'h': h, 'staff_top': g['staff_top'] / g['space'],
                                   'words': words_y(svg, g),
                                   'staves': staff_tops(svg, g),
                                   'courtesy': {'svg': cname, 'w': cw, 'left': left / cg['space'], 'h': cg['height'] / cg['space'],
                                                'words': words_y(csvg, cg),
                                                'staff_top': cg['staff_top'] / cg['space'], 'staves': staff_tops(csvg, cg)}}

            if w > wb + 1e-6:
                ok = False
                print(f'  FIT {view} line {k + 1} verse {v}: {w:.1f} spaces, budget {wb:.1f}')
            worst[view] = max(worst.get(view, 0), h)
        if worst[view] > hb:
            ok = False
            print(f'  FIT {view}: a line is {worst[view]:.1f} spaces tall, a slot {hb:.1f}')
    # the courtesy bar's staves lie on its line's: the gap between a two-staff line's staves must be the same
    for (view, k, v), d in drawn.items():
        a, b = d['staves'], d['courtesy']['staves']
        if len(a) > 1 and abs((a[1] - a[0]) - (b[1] - b[0])) * cfg['space'][view] > 0.5:
            ok = False
            print(f'  ALIGN {view} line {k + 1} verse {v}: staves {a[1] - a[0]:.2f} apart, courtesy {b[1] - b[0]:.2f}')
    # every bar as often as it's sung
    sung = [b for k, v in sequence for b in lines[k]]
    for b in carol.bars:
        want = sum(1 for p in order for _ in [0] if (p == 'R') == bool(carol.refrain and b in carol.refrain))
        if sung.count(b) != want:
            ok = False
            print(f'  ORDER bar {b} is shown {sung.count(b)} times, sung {want}')
    # chord symbols far enough apart to read
    for (view, k, v), d in drawn.items():
        if view != 'tune' or v != sequence[0][1]: continue
        svg = open(os.path.join(svgdir, d['svg'])).read()
        boxes = harm_boxes(svg)
        for (x0, x1, t0), (y0, y1, t1) in zip(boxes, boxes[1:]):
            if y0 < x1:
                ok = False
                print(f'  CHORDS line {k + 1}: {t0} runs into {t1}')
    if review:
        print('  chords to look at (a note struck on the beat outside its chord):')
        for bar, at, sym, odd in review:
            print(f'    bar {bar} beat {at / chordmod.beat_len(carol.meter) + 1}: {sym} under {", ".join(odd)}')
    if not ok:
        shutil.rmtree(svgdir)
        return False

    # decisions written back, so a person can edit them
    dec.setdefault('title', carol.title)
    dec.setdefault('breaks', starts)
    dec.setdefault('order', order)
    dec.setdefault('intro', intro)
    dec.setdefault('chords', [{'bar': c['bar'], 'at': str(c['at']), 'symbol': c['symbol']} for c in chords])
    json.dump(dec, open(jpath, 'w'), indent=1)

    slot = {view: worst[view] for view in render.VIEWS}
    slides = {
        'title': carol.title, 'key': key_name(carol, chords), 'meter': '%d/%d' % carol.meter,
        'verses': carol.verses, 'refrain': bool(carol.refrain), 'order': order,
        'intro': {'bars': [intro[0], intro[-1]], 'what': 'end of the verse' if intro == lines[verse_lines[-1]] else ''},
        'courtesy_gap': cfg['courtesy_gap'], 'slot': slot, 'config': cfg,
        'lines': [{'bars': lines[k], 'verse': v, 'text': words_of(carol, lines[k], v),
                   'label': 'Ref.' if v == 'R' else v,
                   'views': {view: drawn[(view, k, v)] for view in render.VIEWS}} for k, v in sequence],
    }
    final = os.path.join(out, 'svg')
    shutil.rmtree(final, ignore_errors=True)
    os.rename(svgdir, final)
    json.dump(slides, open(os.path.join(out, 'slides.json'), 'w'), indent=1)
    print(f'  {len(lines)} lines, {len(sequence)} slides lines in order {" ".join(order)}; key {slides["key"]}')
    return True


def words_of(carol, bars, verse):
    """a line's words as they read, a word's syllables run together"""
    syl = carol.syllables(verse)
    out = ''
    for b in bars:
        for s in syl[b]:
            if not s: continue
            out += s['text'] + ('' if s['syllabic'] in ('begin', 'middle') else ' ')
    return out.strip()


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


def harm_boxes(svg):
    """-> [(x0, x1, text)] of each chord symbol, its width estimated from its characters"""
    out = []
    for m in re.finditer(r'class="harm"[^>]*>(.*?)</g>', svg, re.S):
        x = re.search(r'x="([\d.]+)"', m.group(1))
        size = re.search(r'font-size="([\d.]+)px"', m.group(1))
        text = re.sub(r'<[^>]+>', '', m.group(1)).strip()
        if x:
            fs = float(size.group(1)) if size else 400
            out.append((float(x.group(1)), float(x.group(1)) + 0.55 * fs * max(len(text), 1), text))
    return sorted(out)


if __name__ == '__main__':
    bad = 0
    for f in sys.argv[1:]:
        print(os.path.basename(f.rstrip('/')))
        if not build(f): bad += 1
    sys.exit(1 if bad else 0)
