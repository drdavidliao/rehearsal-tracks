"""A carol's lines as MusicXML, and as SVG through Verovio, in each view: the tune alone, soprano and alto on one staff,
or all four parts on two staves. A line carries one verse's words, under the top voice, and the chord symbols above. Views: the tune alone, or the tune
with the root of each chord under it on the same staff (`root_line`), sung or played for as long as the chord lasts.

A song that shows two voices (`@show S A`) draws them on the one staff as chorale.collapse merges them: one voice where
they sing the same, chords on one stem where they move together, else stems up and down; a bar where one part only
rests is drawn as the other alone. The second part's words get a line of their own only in a bar where they differ.
Its root view is its tune view: a third voice on that staff would be too much to read.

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
from carol import bar_of

VIEWS = {'tune': 'Tune', 'root': 'Melody + root'}
KEY_ORDER = {-1: 'BEADGCF', 1: 'FCGDAEB'}
DIV = 24


def key_alter(fifths, step):
    sign = -1 if fifths < 0 else 1
    return sign if step in KEY_ORDER[sign][:abs(fifths)] else 0


class Spec(ScoreSpec):
    """note_xml's spec, with accidentals decided note by note (the key, then the bar so far), for one meter"""
    def __init__(self, carol, meter=None):
        meter = meter or carol.meter
        super().__init__(len(carol.bars), divisions=DIV, fifths=carol.fifths, beats=meter[0], beat_type=meter[1])


def voice_notes(carol, v, bar, spec, voice, stem, staff, lyrics=None, roots=None, evs=None, lyr_num=1, state=None):
    """a voice's events in a bar as <note>s; `evs` given (a merged voice) carry their own lyrics. `state` is the
    accidentals so far in the bar, shared between voices on one staff"""
    if evs is None:
        evs = roots[bar] if v == 'ROOT' else carol.notes[v][bar]
        evs = [dict(e, lyric=lyrics[i] if lyrics else None) for i, e in enumerate(evs)]
    marks = beams(evs, spec.beam_beat)
    s = ''
    state = {} if state is None else state
    for i, e in enumerate(evs):
        e = dict(e)
        # this note's printed accidentals: where the pitch differs from what the key and the bar so far give
        spec.accidentals = set()
        for p in e['pitches']:
            now = state.get((p['step'], p['oct']), key_alter(carol.key_at(bar), p['step']))
            if p['alter'] != now and not p.get('tie_stop'):
                spec.accidentals.add((p['step'], p['alter']))
            state[(p['step'], p['oct'])] = p['alter']
        s += note_xml(e, spec, voice=voice, beam=marks[i], stem=stem, staff=staff, lyr_num=lyr_num)
    return s


_merged = {}


def staff_bars(carol, verse, words, voices):
    """-> {occurrence: (v1 events, v2 events or [])} for one staff of the slides showing one voice or two, every time
    through a bar with its own words. Two are merged by
    chorale.collapse.merge_staff, v2 filled out with hidden rests; a v2 that only rests is dropped, and a v1 that only
    rests gives way to v2. A voice's words are drawn where it is the melody, or where they differ from the melody's in
    that bar (a second part's own words, a descant's); v2's only where they differ from v1's too."""
    from chorale import collapse
    key = (id(carol), verse, words, tuple(voices))
    if key in _merged:
        return _merged[key]
    # the section as sung, a bar once each time through: merge_staff counts them from 1
    occs = carol.sections[carol.section_of(verse)]
    idx = {o: i + 1 for i, o in enumerate(occs)}
    def with_words(v):
        syl = carol.syllables(verse, v) if words else {}
        out = {}
        for o in occs:
            row = syl.get(o)
            out[idx[o]] = [dict(e, lyric=(row[i] if row else None)) for i, e in enumerate(carol.notes[v][bar_of(o)])]
        return out
    def texts(evs):
        return [e['lyric']['text'] for e in evs if e['pitches'] and e['lyric']]
    mel = with_words(carol.melody)
    lanes = [with_words(v) for v in voices]
    def own(v, m):
        """are this voice's words to be drawn in bar m? On the melody's staff the upper voice's always are (where the
        two merge, the chord carries them for both)"""
        if v == voices[0] and carol.melody in voices:
            return True
        return v == carol.melody or texts(lanes[voices.index(v)][m]) != texts(mel[m])
    n = len(occs)
    if len(voices) == 2:
        up, dn = lanes
        bars = collapse.merge_staff(up, dn, n, beats=carol.bar_len)
        two = collapse.lyric_split(up, dn, n)
    out = {}
    for o in occs:
        m = idx[o]
        if len(voices) == 1:
            v1 = lanes[0][m] if own(voices[0], m) else [dict(e, lyric=None) for e in lanes[0][m]]
            out[o] = (v1, [])
            continue
        v1, v2 = bars[m]
        length = carol.bar_len_at(bar_of(o))
        lead = voices[0]
        if not any(e['pitches'] for e in up[m]):
            v1, v2, lead = dn[m], [], voices[1]
        elif not any(e['pitches'] for _, e in v2):
            v2 = []
        if not own(lead, m):
            v1 = [dict(e, lyric=None) for e in v1]
        filled, t = [], F(0)
        for at, e in v2:
            filled += [dict(r, hidden=True) for r in rests(at - t)]
            filled.append(e); t = at + e['dur']
        if v2:
            filled += [dict(r, hidden=True) for r in rests(length - t)]
        if not (v2 and two[m] and own(voices[1], m)):
            filled = [dict(e, lyric=None) for e in filled]
        out[o] = (v1, filled)
    _merged[key] = out
    return out


def rests(dur):
    """-> rest events filling `dur` quarters, longest first"""
    out = []
    for e in note_event({'step': 'C', 'alter': 0, 'oct': 4}, dur) if dur > 0 else []:
        out.append(dict(e, pitches=[], tie=False))
    return out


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


def ended_extenders(lanes, bars):
    """-> {occurrence: (v1, v2)} for a line's bars, copied, with an extend stop on the last note a syllable is held
    over (`held`, carol.syllables) where the next note has no syllable drawn (its words aren't shown, being the
    melody's): Verovio would otherwise run the extender on to the next syllable it finds, or the end of the line"""
    out = {o: tuple([dict(e) for e in lane] for lane in lanes[o]) for o in bars}
    for k in (0, 1):
        flat = [e for o in bars for e in out[o][k]]
        for i, e in enumerate(flat):
            ly = e.get('lyric')
            if not (ly and ly.get('extend') and ly.get('held')):
                continue
            notes = [j for j in range(i + 1, len(flat)) if flat[j]['pitches']]
            run = 0
            for j in notes:
                if flat[j].get('lyric'): break
                run += 1
            if run > ly['held']:
                last = notes[ly['held'] - 1]
                flat[last]['lyric'] = {'stop': True}
    return out


def line_xml(carol, bars, view, verse, chord_list, show_time, words=True):
    """one line, as a score with one part (one staff, or two for all four)"""
    spec = Spec(carol)
    # a song that names the staves it shows draws those, the same in every view
    two = 'show' in carol.meta
    if two:
        view = 'tune'
    roots = root_line(carol, chord_list) if view == 'root' else None
    syl = carol.syllables(verse) if words else {}
    staves = parts_of(view, carol.voices)
    if two:
        # a staff whose voices rest through the whole line (a descant that sings in a few passages) is left off it
        sung = [(clef, vs) for clef, vs in carol.show_staves
                if any(e['pitches'] for v in vs for o in bars for e in carol.notes[v][bar_of(o)])]
        staves = [(i + 1, clef, vs) for i, (clef, vs) in enumerate(sung or carol.show_staves[:1])]
        # a line all in unison is drawn on the melody's staff alone, marked Tutti where the unison starts
        tutti = len(sung) > 1 and all(carol.unison(o) for o in bars)
        if tutti:
            staves = [(1, clef, vs) for clef, vs in carol.show_staves if carol.melody in vs]
            occs = carol.sections[carol.section_of(verse)]
            i = occs.index(bars[0])
            tutti = i == 0 or not carol.unison(occs[i - 1])
    chord_list = spelled_chords(chord_list)
    nst = len(staves)
    # each staff's voices on this line, with every extender ended where its syllable stops being held
    ended = {n: ended_extenders(staff_bars(carol, verse, words, vs), bars) for n, _, vs in staves} if two else {}
    by_bar = {}
    for c in chord_list:
        by_bar.setdefault(c['bar'], []).append(c)
    meas = ''
    for k, occ in enumerate(bars):
        bar = bar_of(occ)                 # a line is bars as sung: occurrence ids, a repeat's with a prime
        length = sum(e['dur'] for e in carol.notes[carol.voices[0]][bar])
        # a pickup (shorter than the meter) is numbered as printed and marked as not a full bar
        meter = carol.meter_at(bar)
        spec = Spec(carol, meter)          # beams by this bar's meter
        m = f'<measure number="{bar}"' + (' implicit="yes"' if length < carol.bar_len_at(bar) else '') + '>'
        # the time signature: where the song starts, and wherever the meter changes from the printed bar before
        i = carol.bars.index(bar)
        changes = i > 0 and carol.meter_at(carol.bars[i - 1]) != meter
        key_change = i > 0 and carol.key_at(carol.bars[i - 1]) != carol.key_at(bar)
        if k == 0:
            m += f'<attributes><divisions>{DIV}</divisions><key><fifths>{carol.key_at(bar)}</fifths></key>'
            if show_time or changes:
                m += f'<time><beats>{meter[0]}</beats><beat-type>{meter[1]}</beat-type></time>'
            if nst > 1:
                m += f'<staves>{nst}</staves>'
            for n, clef, _ in staves:
                c = CLEFS[clef]
                m += c.replace('<clef>', f'<clef number="{n}">') if nst > 1 else c
            m += '</attributes>'
        if not (show_time or changes) and k == 0:
            m = m.replace('</attributes>', '<time print-object="no"><beats>%d</beats><beat-type>%d</beat-type></time></attributes>'
                          % meter)
        if k > 0 and (changes or key_change):
            m += '<attributes>'
            if key_change:
                m += f'<key><fifths>{carol.key_at(bar)}</fifths></key>'
            if changes:
                m += f'<time><beats>{meter[0]}</beats><beat-type>{meter[1]}</beat-type></time>'
            m += '</attributes>'
        if two and tutti and k == 0:
            m += ('<direction placement="above"><direction-type><words font-weight="bold">Tutti</words>'
                  '</direction-type></direction>')
        if words:
            for b, at, text in carol.directions:
                if b == bar:
                    m += ('<direction placement="below"><direction-type><words font-style="italic">'
                          f'{escape(text)}</words></direction-type>'
                          + (f'<offset>{int(at * DIV)}</offset>' if at else '') + '</direction>')
        if two:
            here = by_bar.get(bar, [])
            if k == 0 and not any(F(c['at']) == 0 for c in here):
                held = in_force(carol, chord_list, bar)
                if held: m += harmony_xml_any(held, 0)
            for c in here:
                m += harmony_xml_any(c['symbol'], int(F(c['at']) * DIV))
            nst2 = len(staves)
            for n, clef, vs in staves:
                v1, v2 = ended[n][occ]
                state = {}
                if n > 1:
                    m += f'<backup><duration>{int(length * DIV)}</duration></backup>'
                st = n if nst2 > 1 else None
                m += voice_notes(carol, None, bar, spec, 2 * n - 1, 'up' if v2 else None, st, evs=v1, state=state)
                if v2:
                    m += f'<backup><duration>{int(length * DIV)}</duration></backup>'
                    m += voice_notes(carol, None, bar, spec, 2 * n, 'down', st, evs=v2, lyr_num=2, state=state)
            if bar == carol.bars[-1]:
                m += '<barline location="right"><bar-style>light-heavy</bar-style></barline>'
            meas += m + '</measure>'
            continue
        first = True
        for n, clef, vs in staves:
            for v, stem, vn in vs:
                if not first:
                    m += f'<backup><duration>{int(length * DIV)}</duration></backup>'
                if first:
                    here = by_bar.get(bar, [])
                    # a line opens with the chord in force, even where it carries over from the bar before
                    if k == 0 and not any(F(c['at']) == 0 for c in here):
                        held = in_force(carol, chord_list, bar)
                        if held: m += harmony_xml_any(held, 0)
                    for c in here:
                        m += harmony_xml_any(c['symbol'], int(F(c['at']) * DIV))
                lyr = syl.get(occ) if (v == carol.voices[0] and words) else None
                m += voice_notes(carol, v, bar, spec, vn, stem, n if nst > 1 else None, lyr, roots)
                first = False
        if bar == carol.bars[-1]:
            m += '<barline location="right"><bar-style>light-heavy</bar-style></barline>'
        m += '</measure>'
        meas += m
    return ('<?xml version="1.0" encoding="UTF-8"?><score-partwise version="4.0">'
            '<part-list><score-part id="P1"><part-name print-object="no"></part-name></score-part></part-list>'
            f'<part id="P1">{meas}</part></score-partwise>')


def in_force(carol, chord_list, bar):
    """the chord sounding as a bar begins: the last change before it, in printed order"""
    i = carol.bars.index(bar)
    before = [c for c in chord_list if carol.bars.index(c['bar']) < i]
    return before[-1]['symbol'] if before else None


def spelled_chords(chord_list):
    """a bass printed alone (`/F#`: the same chord over a new bass) written out with the chord it sounds under"""
    out, last = [], None
    for c in chord_list:
        sym = c['symbol']
        if sym.startswith('/') and last:
            sym = last.split('/')[0] + sym
        out.append(dict(c, symbol=sym))
        last = sym
    return out


CHORD = re.compile(r'([A-G])([#b]?)(.*?)(?:/([A-G])([#b]?))?')


def harmony_xml_any(sym, offset):
    """a <harmony> for any symbol: chorale.harmony knows the common kinds; any other (a printed `m7(b5)`, `9`, `m9`,
    `6`) is drawn as its own text after the root, its flats and sharps as the plain characters"""
    if sym.replace('.', '').replace('/', '').upper() == 'NC':
        # no chord: Verovio draws a root before any kind's text, so a C is drawn and taken out again (plain_accidentals)
        s = '<harmony><root><root-step>C</root-step></root><kind text="\u2063N.C.">major</kind></harmony>'
        if offset:
            s = s.replace('</harmony>', f'<offset>{offset}</offset></harmony>')
        return s.replace('<harmony>', '<harmony placement="above">')
    try:
        s = harmony_xml(sym, 0)
    except (ValueError, KeyError):
        m = CHORD.fullmatch(sym)
        if not m:
            raise ValueError(f'chord symbol not understood: {sym!r}')
        root, ralt, kind, bass, balt = m.groups()
        alt = {'#': 1, 'b': -1, '': 0}
        text = kind.replace('b', '\u266d').replace('#', '\u266f')
        s = (f'<harmony><root><root-step>{root}</root-step>'
             + (f'<root-alter>{alt[ralt]}</root-alter>' if alt[ralt] else '') + '</root>'
             f'<kind text="{escape(text)}">major</kind>')
        if bass:
            s += (f'<bass><bass-step>{bass}</bass-step>'
                  + (f'<bass-alter>{alt[balt]}</bass-alter>' if alt[balt] else '') + '</bass>')
        s += '</harmony>'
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
    svg = svg.replace('C\u2063N.C.', 'N.C.')        # harmony_xml_any's no chord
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
        if not here and not before:                  # before the first chord (a pickup): no root, a rest
            out[bar] = [dict(r) for r in rests(length)]
            continue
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
