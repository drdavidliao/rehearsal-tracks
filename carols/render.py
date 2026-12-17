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


def voice_notes(carol, v, bar, spec, voice, stem, staff, lyrics=None, roots=None, evs=None, lyr_num=1, state=None,
                lyr_place=None):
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
        flags = e.get('flags') or set()
        for p in e['pitches']:               # a cautionary accidental: printed though the key and bar give it
            if p.get('caut'):
                spec.accidentals.add((p['step'], p['alter']))
        if e.get('lyric') and e['lyric'].get('to_end') and e['lyric'].get('text'):
            e['lyric'] = dict(e['lyric'], text=e['lyric']['text'] + '\u2060')   # build.py draws its line to the line's end
        note = note_xml(e, spec, voice=voice, beam=marks[i], stem=stem, staff=staff, lyr_num=lyr_num,
                        lyr_place=lyr_place)
        if e.get('tie_in') or e.get('tie_out'):
            # a tie over the line's end: Verovio can't end it, so build.ties_over_breaks draws its halves, from the
            # note to the staff's end and from the staff's start into the note (an id to find it by)
            if e.get('tie_out'):
                note = note.replace('<tie type="start"/>', '')
                note = re.sub(r'<tied type="start"[^>]*/>', '', note).replace('<notations></notations>', '')
            TIE_IN[0] += 1
            which = ('i' if e.get('tie_in') else '') + ('o' if e.get('tie_out') else '')
            note = note.replace('<note>', f'<note id="tie{which}{TIE_IN[0]}{"u" if stem == "up" else "d" if stem == "down" else "n"}">', 1)
        s += with_flags(note, flags, voice, e['pitches'], voice + e['stop_delta'] if 'stop_delta' in e else None)
    return s


TIE_IN = [0]
ARTICULATION = {'acc': '<accent/>', 'stacc': '<staccato/>', 'ten': '<tenuto/>', 'marc': '<strong-accent/>'}


def with_flags(xml, flags, voice, pitches=None, stop_voice=None):
    """a note's printed marks from its score-text flags: a fermata (over the staff, or under it for a lower voice),
    accent, staccato, tenuto, marcato; a cautionary accidental in parentheses"""
    # each pitch is a <note> of its own: the cautionary ones' accidentals in parentheses
    parts = xml.split('<note')
    for i, p in enumerate(pitches or [], start=1):
        if p.get('caut') and i < len(parts):
            parts[i] = parts[i].replace('<accidental>', '<accidental parentheses="yes">', 1)
    xml = '<note'.join(parts)
    # slurs numbered by voice: Verovio pairs a slur's ends by number across a part's voices and staves, so overlapping
    # slurs, all number 1, were joined start to the wrong end. A slur ending on a chord the merge put in the other
    # voice keeps the number of the voice it started in (`stop_voice`, ended_extenders)
    xml = xml.replace('<slur type="start" number="1"', f'<slur type="start" number="{voice}"')
    xml = xml.replace('<slur type="stop" number="1"', f'<slur type="stop" number="{stop_voice or voice}"')
    if 'dslur' in flags:
        xml = xml.replace('<slur type="start"', '<slur type="start" line-type="dashed"', 1)
    if not flags:
        return xml
    marks = ''.join(ARTICULATION[f] for f in ('acc', 'stacc', 'ten', 'marc') if f in flags)
    add = (f'<articulations>{marks}</articulations>' if marks else '') + \
          (f'<fermata type="{"inverted" if voice % 2 == 0 else "upright"}"/>' if 'fermata' in flags else '')
    if not add:
        return xml
    end = xml.index('</note>')                 # the first note of a chord carries them
    first = xml[:end]
    if '<notations>' in first:
        first = first.replace('<notations>', '<notations>' + add, 1)
    elif '<lyric' in first:
        k = first.index('<lyric')
        first = first[:k] + f'<notations>{add}</notations>' + first[k:]
    else:
        first += f'<notations>{add}</notations>'
    return first + xml[end:]


DYNAMICS = {'ppp', 'pp', 'p', 'mp', 'mf', 'f', 'ff', 'fff', 'fp', 'sf', 'sfz', 'sffz', 'fz', 'rf', 'rfz', 'sfp', 'pf'}


def marks_xml(carol, bars, k, staff_of, length):
    """the marks printed in this bar of the line (`@mark`), on the staff of the voices they name (none: the top
    staff), once each: a hairpin begun before the line starts at its first bar, and one running past the line stops at
    its end"""
    occ = bars[k]
    bar = bar_of(occ)
    order = carol.bars.index
    first, last = order(bar_of(bars[0])), order(bar_of(bars[-1]))
    out, seen = '', set()
    from chorale.events import pname
    sig = lambda v: [(e['dur'], sorted(pname(p) for p in e['pitches'])) for e in carol.notes[v][bar]]
    def staff_for(v):
        # a part not drawn itself may be sung by one that is: the tune (M) made of its bars sings its notes here
        if v in staff_of:
            return staff_of[v]
        if v in carol.notes and bar in carol.notes[v]:
            for u, n in staff_of.items():
                if u != '_n' and u in carol.notes and sig(u) == sig(v) and any(e['pitches'] for e in carol.notes[v][bar]):
                    return n
        return None
    # staff text printed with a dynamic at one spot ("fp cresc."): one mark, side by side, not two on top of each other
    marks = []
    for mk in carol.marks:
        twin = next((d for d in marks if d['kind'] == 'dyn' and mk['kind'] == 'text' and
                     (d['bar'], d['at'], d['voices'], d['place']) == (mk['bar'], mk['at'], mk['voices'], mk['place'])), None)
        if twin:
            twin['text'] += '\u2002' + mk['text']           # an en space: a dynamic's letters crowd a plain one
        else:
            marks.append(dict(mk))
    for i, mk in enumerate(marks):
        kind = mk['kind']
        staves = sorted({staff_for(v) for v in mk['voices']} - {None}) if mk['voices'] else [1]
        if not staves:
            continue                          # a part the slides don't show
        num = i % 6 + 1
        for n in staves:
            st = f'<staff>{n}</staff>' if staff_of.get('_n', 1) > 1 else ''
            pl = f' placement="{mk["place"]}"'
            def direction(body, at):
                key = (body, at, n)
                if key in seen:
                    return ''
                seen.add(key)
                off = f'<offset>{int(at * DIV)}</offset>' if at else ''
                return f'<direction{pl}><direction-type>{body}</direction-type>{off}{st}</direction>'
            if kind in ('cresc', 'dim'):
                s0, e0 = order(mk['bar']), order(mk['end'][0])
                wedge = 'crescendo' if kind == 'cresc' else 'diminuendo'
                if mk['bar'] == bar:
                    out += direction(f'<wedge type="{wedge}" number="{num}"/>', mk['at'])
                elif k == 0 and s0 < first <= e0:
                    out += direction(f'<wedge type="{wedge}" number="{num}"/>', F(0))
                if mk['end'][0] == bar and (mk['bar'] == bar or s0 < order(bar)):
                    out += direction(f'<wedge type="stop" number="{num}"/>', mk['end'][1])
                elif k == len(bars) - 1 and s0 <= order(bar) < e0:
                    out += direction(f'<wedge type="stop" number="{num}"/>', length)
                continue
            if mk['bar'] != bar:
                continue
            text = escape(mk['text'])
            if kind == 'dyn':
                body = f'<dynamics><{mk["text"]}/></dynamics>' if mk['text'] in DYNAMICS else \
                    f'<dynamics><other-dynamics>{text}</other-dynamics></dynamics>'
            elif kind == 'reh':
                body = f'<rehearsal enclosure="square">{text}</rehearsal>'
            elif kind == 'tempo':
                body = f'<words font-weight="bold" font-style="normal">{text}</words>'
            else:
                body = f'<words font-style="{"italic" if kind == "text" else "normal"}">{text}</words>'
            out += direction(body, mk['at'])
    return out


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
    # words the parts sing alike are alike however the page types them: an apostrophe printed straight in one part's
    # "we're" and curly in the other's is the same word (one line, not two)
    def sung(t):
        return t.replace('\u2019', "'").replace('\u2018', "'")
    def texts(evs):
        return [sung(e['lyric']['text']) for e in evs if e['pitches'] and e['lyric'] and e['lyric'].get('text')]
    def as_sung(lane):
        return {m: [dict(e, lyric=dict(e['lyric'], text=sung(e['lyric']['text'])))
                    if e['lyric'] and e['lyric'].get('text') else e for e in evs] for m, evs in lane.items()}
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
        raw = collapse.lyric_split(as_sung(up), as_sung(dn), n)
        two = passages(raw, up, dn, n)
        # a passage whose parts sing different words somewhere in it (both singing): its upper part's words go above
        worded = lambda lane, m: any(e['pitches'] and e['lyric'] for e in lane[m])
        above, m = set(), 1
        while m <= n:
            if not two[m]:
                m += 1; continue
            k = m
            while k <= n and two[k]: k += 1
            if any(raw[j] and worded(up, j) and worded(dn, j) for j in range(m, k)):
                above.update(range(m, k))
            m = k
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
        # the lower part's own line: where its words differ, and through the bars a divergent passage holds together
        lower = bool(v2) and two[m] and (own(voices[1], m) or not raw[m])
        if not lower:
            filled = [dict(e, lyric=None) for e in filled]
        # a lower part whose words run on from (or into) a passage where they are the only words below the staff keeps
        # that row, line 1, in a bar where the upper part has no words of its own and its held note ends before them
        def onsets(evs):
            t, out = F(0), []
            for e in evs:
                out.append((t, e)); t += e['dur']
            return out
        if lower and lead == voices[0] and {m - 1, m, m + 1} & above \
                and not any(e['lyric'] and e['lyric'].get('text') for e in v1):
            worded = [t for t, e in onsets(filled) if e['pitches'] and e['lyric'] and e['lyric'].get('text')]
            held = [t + e['dur'] for t, e in onsets(v1) if e['pitches']]
            if worded and (m in above or not held or max(held) <= worded[0]):
                filled = [dict(e, lyric=dict(e['lyric'], row1=True)) if e['lyric'] else e for e in filled]
        if m in above and lead == voices[0] and any(e['lyric'] for e in v1):
            # through a divergent passage the upper part's words go above the staff, next to its notes, the lower's
            # below; a chord both sing there carries its syllable where the upper part's goes (SKILL.md 7.7,
            # chorale.musicxml.divided_part)
            v1 = [dict(e, lyric=dict(e['lyric'], above=True)) if e['lyric'] else e for e in v1]
        out[o] = (v1, filled)
    _merged[key] = out
    return out


def passages(two, up, dn, n):
    """two lyric lines for every bar of a divergent passage, never one bar and two the next inside a phrase
    (SKILL.md 7.4): a bar or two where the parts' words agree, between bars where they differ, with both parts singing
    through (no bar both rest in), keeps the two lines"""
    out = dict(two)
    sings = {m: any(e['pitches'] for e in up[m]) and any(e['pitches'] for e in dn[m]) for m in range(1, n + 1)}
    m = 1
    while m <= n:
        if out[m]:
            m += 1; continue
        k = m
        while k <= n and not out[k]: k += 1
        if m > 1 and k <= n and k - m <= 2 and all(sings[j] for j in range(m, k)):
            for j in range(m, k): out[j] = True
        m = k
    # and through the end of the phrase: the bars after a divergent passage where both parts sing on, words alike,
    # with no breath between, to the bar whose words end in punctuation ("...all night long." sung by both)
    def breathes(lane, j):
        evs = lane[j]
        return not evs or not evs[-1]['pitches']
    def ends(j):
        words = [e['lyric']['text'] for lane in (up, dn) for e in lane[j]
                 if e['pitches'] and e.get('lyric') and e['lyric'].get('text')]
        return bool(words) and words[-1].rstrip()[-1:] in ',;:.!?'
    for m in range(2, n + 1):
        if out[m - 1] and not out[m]:
            # only where that end comes within two bars: a refrain of the same word ("loom loom ...") is no phrase's end
            j, tail = m, []
            while j <= n and j < m + 2 and not out[j] and sings[j] and not breathes(up, j - 1) \
                    and not breathes(dn, j - 1) and not ends(j - 1) \
                    and not (up[j][0]['pitches'] == [] or dn[j][0]['pitches'] == []):
                tail.append(j)
                if ends(j):
                    for t in tail: out[t] = True
                    break
                j += 1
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
    """-> {occurrence: (v1, v2)} for a line's bars, copied, with each lane's extenders and slurs made whole on the line:
    - an extend stop on the last note a syllable is held over (`held`, carol.syllables) where the next note has no
      syllable drawn (its words aren't shown, being the melody's): Verovio would otherwise run the extender on to the
      next syllable it finds, or the end of the line;
    - a syllable held past the line's end is marked `to_end`, its line drawn to the end of the staff (build.py), and
      the notes it is still held over at the next line's start carry an invisible syllable that marks where the line
      carries on (`lead`), as a line crossing a system break is drawn on both (SKILL.md 2.5);
    - a slur crossing the line's end stops on the line's last note, and one coming in from the line before starts on
      its first: two arcs, as across a system break (SKILL.md 2.5)"""
    out = {o: tuple([dict(e) for e in lane] for lane in lanes[o]) for o in bars}
    order = list(lanes)
    # slurs, both lanes of the staff in time order. A stop in a lane with no slur open, while the other lane has one,
    # is that slur's end on a chord the merge put here: numbered as the other lane's (`stop_delta`). A slur open as
    # the line starts begins again on its first note, one ending on that first note has no arc to draw here, and one
    # still open at its end stops on its last note: two arcs, as across a system break (SKILL.md 2.5)
    def walk(occs, src, opened, line=False):
        events = []
        for o in occs:
            for k in (0, 1):
                t = F(0)
                for e in src[o][k]:
                    events.append((order.index(o), t, k, e))
                    t += e['dur']
        events.sort(key=lambda x: (x[0], x[1], x[2]))
        firsts, lasts = {}, {}
        for _, _, k, e in events:
            if not e['pitches']:
                continue
            firsts.setdefault(k, e); lasts[k] = e
        for _, _, k, e in events:
            if not e['pitches']:
                continue
            if line and e is firsts.get(k) and e.get('slur_stop') and not e.get('slur_start') and opened[k]:
                e['slur_stop'] = False; e['closed_in'] = True; opened[k] -= 1   # the arc in ends here: none drawn
                continue
            if e.get('slur_stop') and not e.get('slur_start'):
                if opened[k]:
                    opened[k] -= 1
                elif opened[1 - k]:
                    opened[1 - k] -= 1
                    if line:
                        e['stop_delta'] = 1 if k == 0 else -1
            if e.get('slur_start') and not e.get('slur_stop'):
                opened[k] += 1
        return firsts, lasts
    before = order[:order.index(bars[0])]
    opened = {0: 0, 1: 0}
    walk(before, lanes, opened)
    at_start = dict(opened)
    firsts, lasts = walk(bars, out, opened, line=True)
    for k in (0, 1):
        first, last = firsts.get(k), lasts.get(k)
        if first is None:
            continue
        if first is last:
            if any(p.get('tie_stop') for p in first['pitches']): first['tie_in'] = True
            if first['tie'] or any(p.get('tie') for p in first['pitches']): first['tie_out'] = True
            continue
        if first.get('closed_in'):
            pass                                            # ended on the first note: done
        elif at_start[k] and not first.get('slur_start'):
            first['slur_start'] = True
        # ties over the line's ends: the outgoing half drawn open from the last note, the incoming one into the first
        if any(p.get('tie_stop') for p in first['pitches']):
            first['tie_in'] = True
        if last['tie'] or any(p.get('tie') for p in last['pitches']):
            last['tie_out'] = True
        if opened[k] and not last.get('slur_stop'):
            if last.get('slur_start'):
                last['slur_start'] = False                 # a slur from the line's last note: all on the next line
            else:
                last['slur_stop'] = True
    for k in (0, 1):
        flat = [e for o in bars for e in out[o][k]]
        notes_all = [j for j, e in enumerate(flat) if e['pitches']]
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
            elif run == len(notes) and ly['held'] > run:
                e['lyric'] = dict(ly, to_end=True)
        # held over from the line before: the syllable it carries on from, and how many of this line's notes it holds
        prev = [e for o in before for e in lanes[o][k]]
        gap = 0
        for e in reversed(prev):
            if not e['pitches']:
                break
            ly = e.get('lyric')
            if ly and ly.get('text'):
                left = (ly.get('held', 0) - gap) if ly.get('extend') else 0
                lead = []
                for j in notes_all:
                    if len(lead) == left or flat[j].get('lyric'):
                        break
                    lead.append(j)
                if lead and lead[0] == notes_all[0]:
                    # on the row of the syllable it carries on from: above the staff if that was
                    up = {'above': True} if ly.get('above') else {}
                    flat[lead[0]]['lyric'] = {'text': '\u2063', 'syllabic': 'single', 'lead': 'first', **up}
                    if len(lead) > 1:
                        flat[lead[-1]]['lyric'] = {'text': '\u2064', 'syllabic': 'single', 'lead': 'last', **up}
                    else:
                        flat[lead[0]]['lyric']['text'] = '\u2063\u2064'
                break
            gap += 1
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
    unison_line = False
    if two:
        # a staff whose voices rest through the whole line (a descant that sings in a few passages) is left off it
        sung = [(clef, vs) for clef, vs in carol.show_staves
                if any(e['pitches'] for v in vs for o in bars for e in carol.notes[v][bar_of(o)])]
        staves = [(i + 1, clef, vs) for i, (clef, vs) in enumerate(sung or carol.show_staves[:1])]
        # a line all in unison is drawn on the melody's staff alone, marked Tutti where the unison starts
        tutti = unison_line = len(sung) > 1 and all(carol.unison(o) for o in bars)
        if tutti:
            staves = [(1, clef, vs) for clef, vs in carol.show_staves if carol.melody in vs]
            occs = carol.sections[carol.section_of(verse)]
            i = occs.index(bars[0])
            tutti = i == 0 or not carol.unison(occs[i - 1])
    chord_list = spelled_chords(chord_list)
    nst = len(staves)
    # a plain carol's voices, each a lane of its own through the section as sung, for ended_extenders
    plain = {}
    if not two:
        occs = carol.sections[carol.section_of(verse)]
        for _, _, vs in staves:
            for v, _, _ in vs:
                if v == 'ROOT':
                    continue
                lane = {}
                for o in occs:
                    row = syl.get(o) if (v == carol.voices[0] and words) else None
                    lane[o] = ([dict(e, lyric=row[i] if row else None) for i, e in enumerate(carol.notes[v][bar_of(o)])], [])
                plain[v] = ended_extenders(lane, bars)
    # each voice's staff on this line, for the marks; a Tutti line's one staff takes every voice's
    staff_of = {'_n': nst}
    for n, _, vs in staves:
        for v in vs:
            staff_of[v if isinstance(v, str) else v[0]] = n
    if two and unison_line:
        staff_of.update({v: 1 for v in carol.show})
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
            # an instruction to the singers ("tutti", "div."): ordinary italic text above the staff (SKILL.md 3.0)
            m += ('<direction placement="above"><direction-type><words font-style="italic">Tutti</words>'
                  '</direction-type></direction>')
        if words:
            for b, at, text in carol.directions:
                if b == bar:
                    m += ('<direction placement="below"><direction-type><words font-style="italic">'
                          f'{escape(text)}</words></direction-type>'
                          + (f'<offset>{int(at * DIV)}</offset>' if at else '') + '</direction>')
        m += marks_xml(carol, bars, k, staff_of, length)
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
                # two parts on the staff singing their own words: each line next to its notes, the upper part's above
                # the staff and the lower's below, as chorale.musicxml.divided_part sets a split (SKILL.md 7.7)
                # (a bar whose upper words are all above: a held line carried over from above the staff stays there,
                # but not where the parts join and the next words go below)
                split = bool(v2) and any(e['lyric'] and e['lyric'].get('above') for e in v1) \
                    and all(e['lyric'].get('above') for e in v1 if e['lyric'] and e['lyric'].get('text', '').strip('\u2063\u2064'))
                # the words below the staff are line 1 whoever sings them, so a lower part's words keep their row
                # where the upper part rests and its notes take the upper voice (the row a part's words are on never
                # changes inside its phrase)
                m += voice_notes(carol, None, bar, spec, 2 * n - 1, 'up' if v2 else None, st, evs=v1, state=state,
                                 lyr_place='above' if split else None, lyr_num=2 if split else 1)
                if v2:
                    m += f'<backup><duration>{int(length * DIV)}</duration></backup>'
                    row1 = any(e.get('lyric') and e['lyric'].get('row1') for e in v2)
                    m += voice_notes(carol, None, bar, spec, 2 * n, 'down', st, evs=v2, lyr_num=1 if split or row1 else 2,
                                     state=state)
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
                if v in plain:                 # the line's extenders and slurs made whole, as on a two-part staff
                    m += voice_notes(carol, v, bar, spec, vn, stem, n if nst > 1 else None, evs=plain[v][occ][0])
                else:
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
    # words set above the staff (an upper part's own, beside its notes): Verovio reads no lyric placement from
    # MusicXML, so lyric_collisions.load_xml gives it on the MEI verses, matched to their notes by id (SKILL.md 7.7)
    if 'placement="above"' in xml:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
        import lyric_collisions
        lyric_collisions.load_xml(tk, xml)
        return plain_accidentals(words_under_chords(tk.renderToSVG(1)))
    return plain_accidentals(tk.renderToSVG(1))


def words_under_chords(svg):
    """Verovio stacks words set above the top staff outside the chord symbols; the words belong next to the notes they
    are sung to, so the two rows change places: the words on the chords' row, the chords where the words were"""
    top = re.search(r'<g [^>]*class="staff"[^>]*>\s*<path d="M[\d.]+ ([\d.]+) L', svg)
    if not top:
        return svg
    top = float(top.group(1))
    def base(g):
        m = re.search(r'<text[^>]* y="([\d.]+)"', g)
        return float(m.group(1)) if m else None
    verses = [m for m in re.finditer(r'<g [^>]*class="verse"[^>]*>.*?</g>\s*</g>', svg, re.S) if (base(m.group(0)) or top) < top]
    harms = [m for m in re.finditer(r'<g [^>]*class="harm"[^>]*>', svg)]
    if not verses or not harms:
        return svg
    yv = min(base(m.group(0)) for m in verses)
    yh = min(base(svg[m.start():m.start() + 600]) or top for m in harms)
    if yh <= yv:
        return svg                          # the words already nearer the staff
    def shift(tag, dy):
        return tag.replace('>', f' transform="translate(0, {dy:.0f})">', 1)
    out, last = [], 0
    edits = sorted([(m.start(), m.start() + len(re.match(r'<g [^>]*>', m.group(0)).group(0)), yh - yv) for m in verses] +
                   [(m.start(), m.end(), yv - yh) for m in harms])
    for a, b, dy in edits:
        out.append(svg[last:a]); out.append(shift(svg[a:b], dy)); last = b
    out.append(svg[last:])
    return ''.join(out)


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
    w, h, top = float(vb[2]), float(vb[3]), float(vb[1])     # the top may lie above 0 (build lifts chord symbols)
    staff = re.search(r'<g[^>]*class="staff"[^>]*>(.*?)</g>', svg, re.S)
    ys = sorted({float(y) for y in re.findall(r'<path d="M\d+ (\d+) L', staff.group(1))})[:5]
    return {'width': w, 'height': h, 'space': ys[1] - ys[0], 'staff_top': ys[0] - top, 'top': top}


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
            if not re.match(r'[A-G]', sym):         # N.C.: no chord, so no root; the root line rests
                evs += [dict(r) for r in rests(end - at)]
                continue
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
