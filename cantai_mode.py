#!/usr/bin/env python3
"""Post-process a finished, print-faithful MusicXML so Cantai (Sibelius's AI singer) sings every note.

    python3 cantai_mode.py in.musicxml out.musicxml [--parts P3,P4,...] [--keep-divisi] [--drum-map MAP.json]
                           [--break-melismas [--keep-dotted-ties] [--untie-all]]

What it changes in the vocal parts (--parts limits which):
  * Divisi first. Cantai sings ONE note per staff at a time: given a chord it sang only the top note, given a
    second voice only voice 1, and the lower notes were in no stem. So a vocal part with a chord or a second
    sounding voice in any bar becomes two (or three) parts: "Baritone" -> "Baritone upper", "Baritone lower"
    ("... upper", "... middle", "... lower" for three; rehearsal_mix.py files them as "(Baritone) lower").
    Never a lone letter: a part named "Baritone b" came into Sibelius drawn a major ninth high (suspected,
    untested: Sibelius read the "b" as a B-flat instrument). Each new part carries the whole line: outside the divided bars it is the old
    part, note for note. In a chord the upper part takes the highest pitch, the next part the next (a part
    beyond the chord's size takes its lowest note); the note keeps the chord's words, beams, slurs, tuplets
    and articulations and takes its own pitch's accidental and ties. Where the staff has two voices, upper
    takes voice 1, lower voice 2 (as voice 1), and a note with no words borrows the other voice's syllable at
    the same moment (never a tie continuation or a note inside a melisma). Ties that no longer join the same
    pitch are removed. A bar with chords inside a second voice, a voice that does not fill the bar, or a part
    dividing more than three ways stops the script (split it by hand). --keep-divisi turns this off.
  * Melismas are left as printed by default: ties kept, each syllable whole on its first note, extenders as
    they were. On a two-part pop arrangement Cantai 4.0.2 sang every tied melisma (1-4 notes after the tie)
    right, and the pieces below sounded comic (2026-12-17).
  * --break-melismas: the retired rule, kept in case a tied melisma is held through again (older Cantai held
    the tied pitch through the following lyric-less notes). Inside every melisma that contains a tie, each
    note that starts a sound gets a piece of the
    syllable: onset+vowel on the syllable note, the bare vowel on intermediate notes, vowel+coda on
    the last.  "gleams" over E♭-(E♭)-(E♭)-D-B♭-C-(C)-D becomes  glea / ea / ea / ea / eams.
  * A dotted tie-continuation in the middle of such a melisma is un-tied and re-sung on the vowel.
    (--keep-dotted-ties turns this off.)
  * --untie-all: EVERY tie continuation inside a real melisma (tie chain followed by at least one
    further sung note) is un-tied and re-sung on the vowel, so no tie survives in a melisma at all
    (blunt fallback for renderers that mis-stitch tied phrases). Plain tied holds that lead straight
    into the next syllable are left alone.
    Pure slur melismas (no tie) are left as printed. Lyric extension lines are re-derived: a piece gets
    <extend/> only if lyric-less notes follow it. --keep-dotted-ties and --untie-all need --break-melismas.
What it changes in every part with unpitched notes (a drum set, hand percussion), whatever --parts says:
  * Drum sounds. Sibelius played nothing on a drum staff whose MusicXML had one score-instrument with no
    <midi-unpitched> and no <instrument> on its notes: a staff position says which drum only by a convention
    the file does not carry. Unless every unpitched note already names an instrument that has a
    <midi-unpitched>, the part gets one score-instrument + midi-instrument (channel 10, <midi-unpitched> = the
    General MIDI key + 1) per sound and every unpitched note an <instrument>. The sound comes from the note's
    display position and notehead: DRUM_KEY below (the common drum-set key; check it against the score's
    printed key) overridden by --drum-map, a JSON object {"F4": ["Bass Drum", 36], "F5 x": ["Ride Cymbal", 51],
    "C5 circled": [...]} (position, then the notehead if not plain; General MIDI key, 0-based). A position the
    map lacks stops the script, naming it and its bars.
Prints one line per change.  Standard library only.
"""
import sys, re, copy, json
import xml.etree.ElementTree as ET

# the common drum-set key: (display step+octave, notehead or None) -> (instrument name, General MIDI key)
DRUM_KEY = {('F4', None): ('Bass Drum', 36), ('A4', None): ('Floor Tom', 43), ('C5', None): ('Snare Drum', 38),
            ('D5', None): ('Mid Tom', 47), ('E5', None): ('High Tom', 50), ('G5', 'x'): ('Closed Hi-Hat', 42),
            ('G5', 'circle-x'): ('Open Hi-Hat', 46), ('D4', 'x'): ('Pedal Hi-Hat', 44),
            ('F5', 'x'): ('Ride Cymbal', 51), ('A5', 'x'): ('Crash Cymbal', 49)}

VOWELS = 'aeiouy'

def split_syllable(text, n):
    m = re.match(r"^([^A-Za-z]*)([A-Za-z']*)([^A-Za-z']*)$", text)
    prefix, core, suffix = m.groups() if m else ('', text, '')
    low = core.lower()
    mm = (re.match(r"^(y)([aeiou]+[wy]?)(.*)$", low) if low.startswith('y')
          else re.match(r"^([^aeiou]*?)([aeiouy]+[wy]?)(.*)$", low))
    if n == 1 or not mm or not mm.group(2):
        return [text] + [core] * (n - 1)
    o, nu = mm.group(1), mm.group(2)
    onset, nucleus, coda = core[:len(o)], core[len(o):len(o) + len(nu)], core[len(o) + len(nu):]
    return [prefix + onset + nucleus] + [nucleus] * (n - 2) + [nucleus + coda + suffix]

def is_rest(n): return n.find('rest') is not None
def tie_types(n): return {t.get('type') for t in n.findall('tie')} | {t.get('type') for t in n.findall('tied')}
def lyric_text(n):
    ly = n.find('lyric')
    return ly.findtext('text') if ly is not None else None
def is_dotted(n): return n.find('dot') is not None and n.findtext('type') not in ('whole', 'breve')

def set_lyric(n, text, syllabic, extend):
    for ly in n.findall('lyric'): n.remove(ly)
    ly = ET.SubElement(n, 'lyric'); ly.set('number', '1')
    ET.SubElement(ly, 'syllabic').text = syllabic
    ET.SubElement(ly, 'text').text = text
    if extend: ET.SubElement(ly, 'extend')
    # <lyric> must follow <notations>; move it after the last notations/beam if needed
    kids = list(n)
    n.remove(ly)
    idx = len(kids) - 1
    for i, k in enumerate(kids):
        if k.tag in ('play', 'listen'): idx = i - 1; break
    n.insert(idx + 1 if idx >= 0 else len(kids), ly)

def untie(prev, cur):
    for t in prev.findall('tie'):
        if t.get('type') == 'start': prev.remove(t)
    for nots in prev.findall('notations'):
        for t in nots.findall('tied'):
            if t.get('type') == 'start': nots.remove(t)
        if len(nots) == 0: prev.remove(nots)
    for t in cur.findall('tie'):
        if t.get('type') == 'stop': cur.remove(t)
    for nots in cur.findall('notations'):
        for t in nots.findall('tied'):
            if t.get('type') == 'stop': nots.remove(t)
        if len(nots) == 0: cur.remove(nots)

STEPS = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def midi(n):
    p = n.find('pitch')
    if p is None: return None
    return 12 * (int(p.findtext('octave')) + 1) + STEPS[p.findtext('step')] + int(float(p.findtext('alter') or 0))

def sounding_voices(m):
    return sorted({n.findtext('voice') or '1' for n in m.findall('note') if not is_rest(n)}, key=int)

def chords_by_voice(m):
    """{voice: [[note, chord member, ...], ...]} in order, rests as one-note groups"""
    out = {}
    for n in m.findall('note'):
        v = n.findtext('voice') or '1'
        if n.find('chord') is not None and out.get(v): out[v][-1].append(n)
        else: out.setdefault(v, []).append([n])
    return out

def divisi_width(m):
    """how many singers the bar needs: the widest chord, or the number of sounding voices"""
    g = chords_by_voice(m)
    widest = max((len(c) for cs in g.values() for c in cs), default=1)
    voices = sounding_voices(m)
    if len(voices) > 1 and widest > 1:
        raise SystemExit(f"bar {m.get('number')}: chords and a second voice in the same bar; split it by hand")
    return max(widest, len(voices))

def take_pitch(first, keeper):
    """the chord's first note (words, beams, notations) gets keeper's pitch, accidental and ties"""
    if keeper is first: return
    kids = list(first)
    first[kids.index(first.find('pitch'))] = copy.deepcopy(keeper.find('pitch'))
    for t in first.findall('tie'): first.remove(t)
    for i, t in enumerate(keeper.findall('tie')):
        first.insert(list(first).index(first.find('duration')) + 1 + i, copy.deepcopy(t))
    a = first.find('accidental')
    if a is not None: first.remove(a)
    ka = keeper.find('accidental')
    if ka is not None:
        after = [e for e in first if e.tag in ('type', 'dot', 'time-modification')][-1]
        first.insert(list(first).index(after) + 1, copy.deepcopy(ka))
    nt = first.find('notations')
    if nt is not None:
        for t in nt.findall('tied'): nt.remove(t)
    kt = keeper.find('notations')
    kties = [] if kt is None else kt.findall('tied')
    if kties:
        if nt is None:
            nt = ET.Element('notations')
            ly = first.find('lyric')
            first.insert(list(first).index(ly) if ly is not None else len(first), nt)
        for t in reversed(kties): nt.insert(0, copy.deepcopy(t))
    if nt is not None and len(nt) == 0: first.remove(nt)

def resolve_bar(m, k, pname, log):
    """keep the k-th singer's notes (0 = highest) in bar m"""
    voices = sounding_voices(m)
    if len(voices) > 1:
        keep = voices[min(k, len(voices) - 1)]
        full = sum(int(n.findtext('duration')) for n in m.findall('note')
                   if (n.findtext('voice') or '1') == voices[0] and n.find('chord') is None and n.find('grace') is None)
        mine = [n for n in m.findall('note') if (n.findtext('voice') or '1') == keep]
        if sum(int(n.findtext('duration')) for n in mine if n.find('chord') is None and n.find('grace') is None) != full:
            raise SystemExit(f"bar {m.get('number')}: voice {keep} does not fill the bar; split it by hand")
        # the moment of every note, to lend words across voices
        t, at = 0, {}
        for e in list(m):
            if e.tag == 'backup': t -= int(e.findtext('duration'))
            elif e.tag == 'forward': t += int(e.findtext('duration'))
            elif e.tag == 'note':
                if e.find('chord') is None and e.find('grace') is None:
                    at.setdefault(t, []).append(e); t += int(e.findtext('duration'))
        when = {id(n): tt for tt, ns in at.items() for n in ns}
        for e in list(m):
            if e.tag in ('backup', 'forward') or (e.tag == 'note' and (e.findtext('voice') or '1') != keep):
                m.remove(e)
        prev = None
        for n in m.findall('note'):
            if n.find('voice') is not None: n.find('voice').text = '1'
            # borrow words only for a note that starts a sound outside a melisma: never a tie continuation
            in_melisma = prev is not None and prev.find('lyric/extend') is not None
            if not is_rest(n) and n.find('lyric') is None and 'stop' not in tie_types(n) and not in_melisma:
                other = [o for o in at.get(when.get(id(n)), []) if o is not n and o.find('lyric') is not None]
                if other:
                    n.insert(list(n).index(n.find('notations')) + 1 if n.find('notations') is not None else len(n),
                             copy.deepcopy(other[0].find('lyric')))
            if n.find('chord') is None: prev = n
        log.append(f"{pname} bar {m.get('number')}: voice {keep} kept")
    for v, groups in chords_by_voice(m).items():
        for g in groups:
            if len(g) < 2: continue
            order = sorted(g, key=midi, reverse=True)
            keeper = order[min(k, len(order) - 1)]
            was = sorted(midi(n) for n in g)
            take_pitch(g[0], keeper)
            for n in g[1:]: m.remove(n)
            log.append(f"{pname} bar {m.get('number')}: chord {was} -> {midi(g[0])}")

def mend_ties(part):
    """drop tie halves that no longer join the same pitch"""
    seq = [n for m in part.findall('measure') for n in m.findall('note') if n.find('grace') is None]
    def drop(n, kind):
        for t in [t for t in n.findall('tie') if t.get('type') == kind]: n.remove(t)
        for nt in n.findall('notations'):
            for t in [t for t in nt.findall('tied') if t.get('type') == kind]: nt.remove(t)
            if len(nt) == 0: n.remove(nt)
    for a, b in zip(seq, seq[1:]):
        if 'start' in tie_types(a) and (is_rest(b) or midi(a) != midi(b) or 'stop' not in tie_types(b)): drop(a, 'start')
        if 'stop' in tie_types(b) and (is_rest(a) or midi(a) != midi(b) or 'start' not in tie_types(a)): drop(b, 'stop')
    if seq and 'stop' in tie_types(seq[0]): drop(seq[0], 'stop')
    if seq and 'start' in tie_types(seq[-1]): drop(seq[-1], 'start')

def split_divisi(root, part, log):
    """replace a divided vocal part by one part per singer (see the docstring); returns the new parts"""
    width = max(divisi_width(m) for m in part.findall('measure'))
    if width < 2: return [part]
    pid = part.get('id')
    plist = root.find('part-list')
    sp = next(s for s in plist.findall('score-part') if s.get('id') == pid)
    name = sp.findtext('part-name') or pid
    if width > 3:
        raise SystemExit(f'{name}: divides {width} ways; split it by hand')
    # words, never a lone letter: "Baritone b" came into Sibelius a ninth high (the "b" read as B-flat? untested)
    letters = ['upper', 'lower'] if width == 2 else ['upper', 'middle', 'lower']
    new_names = [f'{name} {l}' for l in letters]
    parts, sps = [], []
    for k, l in enumerate(letters):
        np_, ns = copy.deepcopy(part), copy.deepcopy(sp)
        nid = pid if k == 0 else f'{pid}{"bc"[k - 1]}'
        for e in [np_, ns] + list(ns.iter()) + list(np_.iter('instrument')):
            if e.get('id', '') == pid: e.set('id', nid)
            elif e.get('id', '').startswith(pid + '-'): e.set('id', nid + e.get('id')[len(pid):])
        ns.find('part-name').text = new_names[k]
        for tag in ('part-abbreviation', 'instrument-name'):
            for e in ns.iter(tag): e.text = new_names[k]
        for m in np_.findall('measure'):
            if divisi_width(m) > 1: resolve_bar(m, k, new_names[k], log)
        mend_ties(np_)
        parts.append(np_); sps.append(ns)
    for parent, old, new in ((plist, sp, sps), (root, part, parts)):
        i = list(parent).index(old); parent.remove(old)
        for j, e in enumerate(new): parent.insert(i + j, e)
    log.append(f"{pid}: {name} divided in some bars -> {', '.join(new_names)}")
    return parts

def process_part(part, keep_dotted, log, untie_all=False):
    notes = []   # (measure number, note element) in order, excluding chord members
    for m in part.findall('measure'):
        for n in m.findall('note'):
            if n.find('chord') is None: notes.append((m.get('number'), n))
    i = 0
    while i < len(notes):
        mn, n = notes[i]
        if is_rest(n) or not lyric_text(n):
            i += 1; continue
        j = i + 1
        while j < len(notes) and not is_rest(notes[j][1]) and not lyric_text(notes[j][1]):
            j += 1
        group = [x for _, x in notes[i:j]]
        has_tie = any('stop' in tie_types(g) for g in group[1:])
        has_melisma = any('stop' not in tie_types(g) for g in group[1:])   # a plain tied hold is not a melisma
        if has_tie and len(group) > 1 and (has_melisma or not untie_all):
            targets = [group[0]]
            for gi in range(1, len(group)):
                g = group[gi]
                followed = any('stop' not in tie_types(h) for h in group[gi + 1:])
                if 'stop' not in tie_types(g):
                    targets.append(g)
                elif untie_all or (is_dotted(g) and followed and not keep_dotted):
                    untie(group[gi - 1], g); targets.append(g)
                    log.append(f"{part.get('id')} m{mn}: tie into {'dotted ' if is_dotted(g) else ''}{g.findtext('type')} removed, note re-sung")
            if len(targets) > 1:
                ly = group[0].find('lyric'); text = ly.findtext('text'); syl = ly.findtext('syllabic') or 'single'
                pieces = split_syllable(text, len(targets))
                first = 'end' if syl in ('middle', 'end') else 'single'
                last = 'begin' if syl in ('begin', 'middle') else 'single'
                for ti, (t, ptxt) in enumerate(zip(targets, pieces)):
                    s = first if ti == 0 else last if ti == len(targets) - 1 else 'single'
                    # extend if lyric-less notes follow before the next target
                    k = group.index(t) + 1
                    ext = k < len(group) and group[k] not in targets
                    set_lyric(t, ptxt, s, ext)
                log.append(f"{part.get('id')} m{mn}: {text!r} -> {' / '.join(pieces)}")
        i = j

def map_drums(root, part, drum_map, log):
    """give every unpitched note of the part a General MIDI drum sound (see the docstring)"""
    pid = part.get('id')
    sp = next(s for s in root.iter('score-part') if s.get('id') == pid)
    notes = [(m.get('number'), n) for m in part.findall('measure') for n in m.findall('note')
             if n.find('unpitched') is not None]
    if not notes: return
    sounding = {mi.get('id') for mi in sp.findall('midi-instrument') if mi.find('midi-unpitched') is not None}
    if all(n.find('instrument') is not None and n.find('instrument').get('id') in sounding for _, n in notes):
        log.append(f'{pid}: drum sounds already mapped, left alone'); return
    key = lambda n: (n.findtext('unpitched/display-step') + n.findtext('unpitched/display-octave'), n.findtext('notehead'))
    missing = {}
    for b, n in notes:
        if key(n) not in drum_map: missing.setdefault(key(n), []).append(b)
    if missing:
        raise SystemExit(f'{sp.findtext("part-name") or pid}: no drum sound for ' + '; '.join(
            f'{k[0]}{" " + k[1] if k[1] else ""} (bars {", ".join(dict.fromkeys(v))})' for k, v in missing.items())
            + ' - add them to --drum-map')
    used = sorted({drum_map[key(n)] for _, n in notes}, key=lambda v: (v[1], v[0]))
    iid = {v: f'{pid}-I{v[1] + 1}' + ('' if [u[1] for u in used].count(v[1]) == 1 else f'-{used.index(v)}') for v in used}
    for e in sp.findall('score-instrument') + sp.findall('midi-device') + sp.findall('midi-instrument'): sp.remove(e)
    for v in used:
        si = ET.SubElement(sp, 'score-instrument', id=iid[v]); ET.SubElement(si, 'instrument-name').text = v[0]
    for v in used:
        mi = ET.SubElement(sp, 'midi-instrument', id=iid[v])
        ET.SubElement(mi, 'midi-channel').text = '10'; ET.SubElement(mi, 'midi-program').text = '1'
        ET.SubElement(mi, 'midi-unpitched').text = str(v[1] + 1)
    count = {}
    for _, n in notes:
        for e in n.findall('instrument'): n.remove(e)
        v = drum_map[key(n)]
        at = max(i for i, c in enumerate(n) if c.tag in ('unpitched', 'duration', 'tie')) + 1
        n.insert(at, ET.Element('instrument', id=iid[v])); count[key(n)] = count.get(key(n), 0) + 1
    log.append(f'{pid}: drum sounds (channel 10): ' + ', '.join(
        f'{k[0]}{" " + k[1] if k[1] else ""} = {drum_map[k][0]} GM {drum_map[k][1]} x{c}' for k, c in count.items()))

def main():
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('--') and sys.argv[i - 1] not in ('--parts', '--drum-map')]
    keep_dotted = '--keep-dotted-ties' in sys.argv
    untie_all = '--untie-all' in sys.argv
    break_melismas = '--break-melismas' in sys.argv
    if (keep_dotted or untie_all) and not break_melismas:
        sys.exit('--untie-all and --keep-dotted-ties belong to the retired melisma rule: melismas now stay as printed. '
                 'Drop them, or add --break-melismas to break tied melismas into pieces as before.')
    drum_map = dict(DRUM_KEY)
    if '--drum-map' in sys.argv:
        for k, v in json.load(open(sys.argv[sys.argv.index('--drum-map') + 1])).items():
            pos, _, head = k.partition(' ')
            drum_map[(pos, head or None)] = (v[0], int(v[1]))
    only = None
    if '--parts' in sys.argv: only = set(sys.argv[sys.argv.index('--parts') + 1].split(','))
    tree = ET.parse(args[0]); root = tree.getroot()
    log = []
    todo = []
    for part in root.findall('part'):
        if only and part.get('id') not in only: continue
        if not any(True for _ in part.iter('lyric')): continue      # not a vocal part
        todo += [part] if '--keep-divisi' in sys.argv else split_divisi(root, part, log)
    if break_melismas:
        for part in todo:
            process_part(part, keep_dotted, log, untie_all)
    for part in root.findall('part'):
        map_drums(root, part, drum_map, log)
    for l in log: print(l)
    print(f'{len(log)} changes')
    tree.write(args[1], encoding='UTF-8', xml_declaration=True)

if __name__ == '__main__':
    main()
