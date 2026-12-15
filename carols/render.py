"""A carol's lines as MusicXML, and as SVG through Verovio, in each view: the tune alone, soprano and alto on one staff,
or all four parts on two staves. A line carries one verse's words, under the top voice, and the chord symbols above. Views: the tune alone, or the tune
with the root of each chord under it on the same staff (`root_line`), sung or played for as long as the chord lasts.

Nothing here knows any carol.
"""
import os, re, sys
from fractions import Fraction as F
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from chorale.musicxml import ScoreSpec, note_xml, CLEFS
from chorale.beaming import beams
from chorale.harmony import harmony_xml
from chorale import scoretext
import chords as chordmod

VIEWS = {'tune': 'Tune', 'root': 'Melody + root'}
KEY_ORDER = {-1: 'BEADGCF', 1: 'FCGDAEB'}
DIV = 24


def key_alter(fifths, step):
    sign = -1 if fifths < 0 else 1
    return sign if step in KEY_ORDER[sign][:abs(fifths)] else 0


class Spec(ScoreSpec):
    """note_xml's spec, with accidentals decided note by note (the key, then the bar so far)"""
    def __init__(self, carol):
        super().__init__(len(carol.bars), divisions=DIV, fifths=carol.fifths, beats=carol.meter[0],
                         beat_type=carol.meter[1])


def voice_notes(carol, v, bar, spec, voice, stem, staff, lyrics=None, roots=None):
    evs = roots[bar] if v == 'ROOT' else carol.notes[v][bar]
    marks = beams(evs, spec.beam_beat)
    s, state = '', {}
    for i, e in enumerate(evs):
        e = dict(e)
        e['lyric'] = lyrics[i] if lyrics else None
        # this note's printed accidentals: where the pitch differs from what the key and the bar so far give
        spec.accidentals = set()
        for p in e['pitches']:
            now = state.get((p['step'], p['oct']), key_alter(carol.fifths, p['step']))
            if p['alter'] != now and not p.get('tie_stop'):
                spec.accidentals.add((p['step'], p['alter']))
            state[(p['step'], p['oct'])] = p['alter']
        s += note_xml(e, spec, voice=voice, beam=marks[i], stem=stem, staff=staff)
    return s


def parts_of(view, voices):
    """-> [(staff number, clef, [(voice, stem, voice number)])]"""
    if view == 'tune':
        return [(1, 'G', [(voices[0], None, 1)])]
    if view == 'root':
        return [(1, 'G', [(voices[0], 'up', 1), ('ROOT', 'down', 2)])]
    if view == 'sa':
        return [(1, 'G', [(voices[0], 'up', 1), (voices[1], 'down', 2)])]
    return [(1, 'G', [(voices[0], 'up', 1), (voices[1], 'down', 2)]),
            (2, 'F', [(voices[2], 'up', 3), (voices[3], 'down', 4)])]


def line_xml(carol, bars, view, verse, chord_list, show_time, words=True):
    """one line, as a score with one part (one staff, or two for all four)"""
    spec = Spec(carol)
    roots = root_line(carol, chord_list) if view == 'root' else None
    syl = carol.syllables(verse) if words else {}
    staves = parts_of(view, carol.voices)
    nst = len(staves)
    by_bar = {}
    for c in chord_list:
        by_bar.setdefault(c['bar'], []).append(c)
    meas = ''
    for k, bar in enumerate(bars):
        length = sum(e['dur'] for e in carol.notes[carol.voices[0]][bar])
        m = f'<measure number="{bar}">'
        if k == 0:
            m += f'<attributes><divisions>{DIV}</divisions><key><fifths>{carol.fifths}</fifths></key>'
            if show_time:
                m += f'<time><beats>{carol.meter[0]}</beats><beat-type>{carol.meter[1]}</beat-type></time>'
            if nst > 1:
                m += f'<staves>{nst}</staves>'
            for n, clef, _ in staves:
                c = CLEFS[clef]
                m += c.replace('<clef>', f'<clef number="{n}">') if nst > 1 else c
            m += '</attributes>'
        if not show_time and k == 0:
            m = m.replace('</attributes>', '<time print-object="no"><beats>%d</beats><beat-type>%d</beat-type></time></attributes>'
                          % carol.meter).replace('</key><time print', '</key><time print')
        first = True
        for n, clef, vs in staves:
            for v, stem, vn in vs:
                if not first:
                    m += f'<backup><duration>{int(length * DIV)}</duration></backup>'
                if first:
                    for c in by_bar.get(bar, []):
                        m += harmony_xml_any(c['symbol'], int(c['at'] * DIV))
                lyr = syl.get(bar) if (v == carol.voices[0] and words) else None
                m += voice_notes(carol, v, bar, spec, vn, stem, n if nst > 1 else None, lyr, roots)
                first = False
        if bar == carol.bars[-1]:
            m += '<barline location="right"><bar-style>light-heavy</bar-style></barline>'
        m += '</measure>'
        meas += m
    return ('<?xml version="1.0" encoding="UTF-8"?><score-partwise version="4.0">'
            '<part-list><score-part id="P1"><part-name print-object="no"></part-name></score-part></part-list>'
            f'<part id="P1">{meas}</part></score-partwise>')


def harmony_xml_any(sym, offset):
    """a <harmony> for any symbol chords.py names (chorale.harmony knows the common kinds, with a slash bass)"""
    s = harmony_xml(sym, 0)
    if offset:
        s = s.replace('</harmony>', f'<offset>{offset}</offset></harmony>')
    return s.replace('<harmony>', '<harmony placement="above">')


_tk = None


def toolkit():
    global _tk
    if _tk is None:
        import verovio
        _tk = verovio.toolkit()
    return _tk


OPTIONS = {
    'breaks': 'none', 'adjustPageWidth': True, 'adjustPageHeight': True, 'svgViewBox': True,
    'pageMarginLeft': 0, 'pageMarginRight': 0, 'pageMarginTop': 0, 'pageMarginBottom': 0,
    'header': 'none', 'footer': 'none', 'mnumInterval': 1,     # every bar numbered: the pianist and singer say where by bar 'scale': 100, 'unit': 9,
    'lyricSize': 4.5, 'lyricNoStartHyphen': True, 'svgHtml5': True, 'svgCss': '',
    'spacingStaff': 4, 'spacingSystem': 0, 'lyricTopMinMargin': 2.5,
    # chord symbols a row above the bar numbers, which Verovio sets at the chords' height and doesn't keep clear of them
    'harmDist': 3.0,
    # a touch heavier than Verovio's 0.15 and 0.30: read off a video call, over a camera, the default lines are faint
    'staffLineWidth': 0.22, 'barLineWidth': 0.36,
}


def svg_of(xml, options=None):
    tk = toolkit()
    o = dict(OPTIONS)
    o.update(options or {})
    tk.setOptions(o)
    if not tk.loadData(xml):
        raise ValueError('Verovio could not read the line')
    return plain_accidentals(tk.renderToSVG(1))


SYMBOL_ACC = {'\uea64': '\u266d', '\uea66': '\u266f', '\uea65': '\u266e', '\uea63': '\U0001D12B', '\uea67': '\U0001D12A'}


def plain_accidentals(svg):
    """A chord symbol's sharp or flat is drawn in Verovio's music font, which the SVG doesn't carry and a browser doesn't
    have: write it as the ordinary character, at the symbol's own size"""
    # the line break and indent before it would print as a space between the letter and the flat
    return re.sub(r'\s*<tspan font-family="Leipzig" font-size="[\d.]+px">(.)</tspan>',
                  lambda m: f'<tspan font-size="430px" dx="-50">{SYMBOL_ACC.get(m.group(1), m.group(1))}</tspan>', svg)


def geometry(svg):
    """-> {'width', 'height', 'space', 'staff_top'} in the SVG's own units, from its viewBox and staff lines"""
    # the inner viewBox, in the units the notes are drawn in (the outer one is a tenth of it)
    vb = re.findall(r'viewBox="([-\d.\s]+)"', svg)[-1].split()
    w, h = float(vb[2]), float(vb[3])
    staff = re.search(r'<g[^>]*class="staff"[^>]*>(.*?)</g>', svg, re.S)
    ys = sorted({float(y) for y in re.findall(r'<path d="M\d+ (\d+) L', staff.group(1))})[:5]
    return {'width': w, 'height': h, 'space': ys[1] - ys[0], 'staff_top': ys[0]}


LENGTHS = [F(4), F(3), F(2), F(3, 2), F(1), F(3, 4), F(1, 2), F(1, 4)]


def note_event(p, dur):
    """-> [events] for one pitch held `dur` quarters: a value that can be written, or written ones tied"""
    out, left = [], dur
    while left > 0:
        d = next(x for x in LENGTHS if x <= left)
        dotted = d in (F(3), F(3, 2), F(3, 4))
        out.append({'dur': d, 'base': d * 2 / 3 if dotted else d, 'dots': 1 if dotted else 0,
                    'pitches': [dict(p)], 'tie': False, 'slur_start': False, 'slur_stop': False, 'lyric': None,
                    'x': False, 'triplet': False, 'flags': set()})
        left -= d
    for a in out[:-1]:
        a['tie'] = True
    for b in out[1:]:
        b['pitches'][0]['tie_stop'] = True
    return out


def root_line(carol, chord_list):
    """-> {bar: [events]}: each chord's root, struck again at each barline, as long as the chord lasts, in the octave
    that puts it at least a third under the lowest tune note it sounds with, as high as that allows"""
    from chorale.events import parse_pitch
    top = carol.voices[0]
    changes = sorted(((carol.bars.index(c['bar']), F(c['at']), c['symbol']) for c in chord_list))
    out = {}
    for bi, bar in enumerate(carol.bars):
        length = sum(e['dur'] for e in carol.notes[top][bar])
        here = [(at, sym) for b, at, sym in changes if b == bi]
        before = [sym for b, at, sym in changes if b < bi]
        if not here or here[0][0] > 0:
            here = [(F(0), before[-1] if before else here[0][1])] + here
        evs = []
        for k, (at, sym) in enumerate(here):
            end = here[k + 1][0] if k + 1 < len(here) else length
            # the tune's lowest pitch while the chord lasts
            t, low = F(0), None
            for e in carol.notes[top][bar]:
                if e['pitches'] and t < end and t + e['dur'] > at:
                    mid = min(midi(p) for p in e['pitches'])
                    low = mid if low is None else min(low, mid)
                t += e['dur']
            root = re.match(r'[A-G][#b]?', sym).group(0)
            p = None
            for octave in range(6, 1, -1):
                q = parse_pitch(f'{root}{octave}')
                if low is None or midi(q) <= low - 3:
                    p = q; break
            if at > 0 and not evs:
                pass
            evs += note_event(p, end - at)
        out[bar] = evs
    return out


def midi(p):
    return (p['oct'] + 1) * 12 + {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}[p['step']] + p['alter']
