#!/usr/bin/env python3
"""Follow-along score videos from a MusicXML and the rehearsal mp3s made from it (SKILL.md Step 10).

    python3 score_video.py score.musicxml "Shenandoah - Balanced.mp3" \
        "Shenandoah - (Tenor 1) predominant.mp3" "Shenandoah - (Tenor 2) predominant.mp3" ...
        [--display print.musicxml] [-o OUT_DIR] [--part "Tenor 1=Tenor"]
        [--staves "Tenor 1+Tenor 2,Baritone+Bass" | --open] [--pulse 8] [--dark]
        [--clip START,SECONDS] [--stills T1,T2,...] [--staff-px 44] [--jobs N] [--proof DIR]
        [--lyrics print.musicxml] [--lyric-plan PLAN.json | --no-lyrics | --lyrics-only]

    Before the audio exists (the layout now, the timing later):
    python3 score_video.py score.musicxml [--display ...] -o OUT_DIR --proof DIR [--stills T1,T2,...]
        [--view "Tenor 1" ...]
    No mp3: the screens are laid out exactly as they will be; --stills times are score seconds at the tempo
    marks as written (0 = the first downbeat, fermatas not held), in the all-parts view and in each --view
    part's own; "<title> - nominal @Ts.png" in OUT_DIR. No video, no lyric sheet, no checks file.

The MusicXML is the one the audio was rendered from (one part per staff, as Sibelius and
Cantai sing it). When that is a Cantai learning file, give the print-faithful file as
--display: it is shown instead (normal words, slurs and ties), after a check that it has
the same parts, bars, notes and tempo marks. --display can also be the closed score the
singers hold (two parts to a staff, fewer parts than the open file): then it is shown as it
is, and whose each notehead, rest and syllable is comes from the open file (the parts
singing that pitch, resting, or starting a syllable at that moment; a second lyric line
goes to the lower part), with voice 1 / voice 2 as the fallback. Repeat signs and first
and second endings are unrolled: the lights follow the bars in the order they are played,
turning back a screen for a repeat. Each mp3 gives one mp4 of the same name beside it (or
in OUT_DIR), and everything the run prints, every check included, also goes to
"<title> - video checks.txt" there; --proof DIR writes one unlit PNG per screen, for the
comparison with the print PDF that SKILL.md Step 10 asks for:

  a Balanced mp3          -> every sung part lights up in its own colour
  "(Part) predominant-left", "(Part) predominant", "(Part) part-left", "(Section) a predominant", "Solo ... " mp3s
                          -> only that part lights up; every other part, piano too, is grey,
                             and that part's staff is never hidden, so its rests stay on screen

A note lights (its colour, and a soft halo) while it sounds; its syllable stays lit from its
note until the next syllable or rest, so a melisma or a tie keeps its word lit. A note or
word two parts share gets its halo and ink in stacked bands, the higher part's colour on
top (side by side would read as one part singing the first half, the other the second).
A tie lights while either of its notes sounds; in a part's own video the other parts' ties
and slurs are grey with their notes, and so are the words, dynamics and hairpins of a staff
it does not sing on (tempo marks stay black). A rest lights the same way, and a
bar under it (above the staff for the upper of two voices) runs from where the rest starts
to where it ends as the other staves print that time, filling in jumps of one pulse: each
part's pulse is the coarsest note value that 95% of the bars it sings keep to (eighths in a
piece of eighths with one bar of sixteenths; --pulse sets it). Each jump lands where the
other staves print that time, so the fill meets the piano's notes as they sound and a
singer who cannot count rests sees the beats go by. Pages turn up to a second before the
next page's first note, never before the last note on the old page has begun. Staves empty
for a whole system are hidden, as in a printed score. Black on white by default; --dark for
light notation on a dark screen.

Closed score by default: the sung parts are paired two to a staff, as the singers hold
them (consecutive sung parts in score order, soloists left on their own staff; --staves
names the pairs, --open keeps one part per staff). A bar where the two parts share rhythm,
ties and words becomes chords with one lyric line; elsewhere the upper part is voice 1
(stems up), the lower voice 2 (stems down), and the lower part gets its own lyric line
only where its words differ (SKILL.md 7.2 and 7.4). A tie never changes voice: a merged
bar tied to a divided one is divided too. Crossed parts are never chorded (7.6).
Accompaniment staves are shown as written.

Timing, as stem_vs_score.py does it: beats become seconds with the score's tempo marks,
and the line-up is anchored where the audio first sounds against where the score first
has a note; only the tempo is refined, on note onsets found in the audio. Then it is
re-anchored after every fermata (on a note, a rest or a barline): playback holds a
fermata longer than written, by an amount the file does not say, and everything after
it runs that much late. Each hold is
measured by aligning the score's pitch content with the audio's (chroma, dynamic time
warping) and refined on the onsets that follow; the report gives each fermata's hold and
checks every 15 s of the lights against the pitch alignment, naming the bar of any stretch
more than 100 ms out. (Matching each light to the nearest onset in the audio cannot catch
this: with a piano in sixteenths there is always an onset near enough, and a 0.75 s lag
measured as -2 ms.) Each finished mp4 is checked too: its audio against the mp3, and its
frames against the times they were meant for.
The video has a variable frame rate: one frame per change of lights or page,
each shown from the exact millisecond of the change, so nothing is rounded to a frame grid
and nothing is encoded twice. With several mp3s, each renders in its own process, one per
CPU core (--jobs).

The lyric sheet comes with them (lyric_sheet.py, SKILL.md 10.1): "<title> - lyric sheet.pdf", every
part's words on one printable page (and, as its second page, the 16:9 video's page), and beside each
video "<mp3 name>, lyrics.mp4" (16:9, drawn as the memorization lesson draws the sheet, sections shaded by
kind), each syllable lit in the colours of the parts singing it, timed exactly as the score video is. Its
plan, "<title> - lyric sheet plan.json" (--lyric-plan), says how the words fall into sections and
rows and which word in each row is bold, with an emoji. With no plan the script writes a draft from
the words (--lyrics, else --display when it has one part per staff, else the score) and stops
before rendering anything; it refuses a plan that is not finished. --no-lyrics makes the score
videos alone; --lyrics-only the lyric sheet and its videos alone.

Needs verovio, cairosvg, lxml, numpy, pillow, fonttools and brotli (the Leipzig font fix,
8.4) and ffmpeg with libx264; stem_vs_score.py and verify.py beside it. Repeat signs, endings and the
D.C./D.S./coda/fine jumps marked in the file's <sound> elements are followed; each pass can be
pinned on its own (--pin BAR+BEAT@PASS=, --pins). Seven videos of a 4:48 piece took 9 minutes on 2
cores.
"""
import sys, os, io, re, copy, math, json, argparse, subprocess, zipfile, tempfile, shutil, bisect
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as Fr
import numpy as np
from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stem_vs_score import load_score, beats_to_sec, envelope, runs  # noqa: E402
from verify import lyric_line_runs, sung_positions, parts_on  # noqa: E402
import credit  # noqa: E402
import mp4out  # noqa: E402
CREDIT = ''                        # --credit: the line at the foot of every frame

# Okabe-Ito, colour-blind safe; neighbours on a shared staff get well-separated hues
PALETTE = ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#B07A00', '#7F3C8D', '#00798C', '#8C510A']
GREY = '#B4B4B4'
# dark mode, the default: for backlit screens, not paper. Bright hues that keep apart on a dark
# ground; the same order (the four parts sharing staves first)
PALETTE_DARK = ['#56B4E9', '#FF9F43', '#4CD98A', '#F48FD0', '#F0E442', '#B39DFF', '#45D6D0', '#E8B070']
THEME = {}


def set_theme(dark):
    """Light (black on white, like the printed page) by default; --dark for a backlit screen."""
    if dark:
        THEME.update(dark=True, bg=np.array([28, 28, 30], np.float32), ink=np.array([225, 225, 225], np.float32),
                     grey='#8C8C8C', tint=0.5, lift=0.35)
    else:
        THEME.update(dark=False, bg=np.array([255, 255, 255], np.float32),
                     ink=np.array([0, 0, 0], np.float32), grey=GREY, tint=0.30, lift=0.0)


set_theme(False)
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
NOTE_ORDER = ['grace', 'cue', 'chord', 'pitch', 'unpitched', 'rest', 'duration', 'tie', 'instrument',
              'footnote', 'level', 'voice', 'type', 'dot', 'accidental', 'time-modification', 'stem',
              'notehead', 'notehead-text', 'staff', 'beam', 'notations', 'lyric', 'play', 'listen']


# ----------------------------------------------------------------------------- reading the score

def read_xml(path):
    if path.lower().endswith('.mxl'):
        z = zipfile.ZipFile(path)
        cont = etree.fromstring(z.read('META-INF/container.xml'))
        full = cont.find('.//{*}rootfile').get('full-path')
        return etree.fromstring(z.read(full))
    return etree.parse(path, etree.XMLParser(remove_blank_text=True, recover=True)).getroot()


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def midi(note):
    p = note.find('pitch')
    if p is None:
        return None
    return 12 * (int(p.findtext('octave')) + 1) + STEP[p.findtext('step')] + int(float(p.findtext('alter') or 0))


def _base(key):
    """A syllable key's note id: "id@n" is line n of a note printing its word on two lines."""
    return key.split('@')[0]


def _letters(t):
    return re.sub(r'[^a-z]', '', (t or '').lower())


def lyric1(note):
    """The first lyric line's (syllabic, text), or None."""
    ls = note.findall('lyric')
    if not ls:
        return None
    ls.sort(key=lambda l: int(re.sub(r'\D', '', l.get('number') or '1') or 1))
    t = ''.join(x.text or '' for x in ls[0].findall('text'))
    return (ls[0].findtext('syllabic') or 'single', t) if t.strip() else None


def ties(note):
    ts = [t.get('type') for t in note.findall('tie')] + [t.get('type') for t in note.iter('tied')]
    return 'start' in ts, 'stop' in ts


def scan_part(pi, part, prefix='n'):
    """Assign an id to every note and return (notes, measure starts) in quarters."""
    div, pos, notes, starts, k = 1, Fr(0), [], [], 0
    for mi, m in enumerate(part.findall('measure')):
        starts.append(pos)
        t, mx, last_on = pos, pos, pos
        for e in m:
            if e.tag == 'attributes' and e.find('divisions') is not None:
                div = int(e.findtext('divisions'))
            elif e.tag == 'backup':
                t -= Fr(int(e.findtext('duration')), div)
            elif e.tag == 'forward':
                t += Fr(int(e.findtext('duration')), div)
            elif e.tag == 'note':
                nid = f'{prefix}{pi}x{k}'
                k += 1
                e.set('id', nid)
                grace = e.find('grace') is not None
                chord = e.find('chord') is not None
                d = Fr(0) if grace else Fr(int(e.findtext('duration') or 0), div)
                on = last_on if chord else t
                ts, tp = ties(e)
                notes.append(dict(id=nid, part=pi, mi=mi, el=e, on=on, dur=d, rel=on - pos,
                                  voice=e.findtext('voice') or '1', rest=e.find('rest') is not None,
                                  chord=chord, grace=grace, midi=midi(e), tie_start=ts, tie_stop=tp,
                                  lyric=lyric1(e), type=e.findtext('type'), dots=len(e.findall('dot')),
                                  tmod=e.find('time-modification') is not None))
                if not chord:
                    last_on = t
                    t += d
            mx = max(mx, t)
        pos = mx
    return notes, starts


def syllable_windows(notes):
    """Per sung note with a syllable: (start, end) in quarters, the end running on through the
    following syllable-less notes (a melisma or a tie) and stopping at a rest or the next syllable."""
    seq = [n for n in notes if not n['chord'] and not n['grace'] and n['voice'] == '1']
    out, cur = {}, None
    for n in seq:
        if n['rest']:
            cur = None
        elif n['lyric']:
            cur = n['id']
            out[cur] = [n['on'], n['on'] + n['dur']]
        elif cur:
            out[cur][1] = n['on'] + n['dur']
    return out


# ----------------------------------------------------------------------------- closed score

def lcm(a, b):
    return a * b // math.gcd(a, b)


def normalise_divisions(part, D):
    div = 1
    for m in part.findall('measure'):
        for e in m:
            if e.tag == 'attributes' and e.find('divisions') is not None:
                div = int(e.findtext('divisions'))
                e.find('divisions').text = str(D)
            for d in ([e.find('duration')] if e.tag in ('note', 'backup', 'forward') else []) + \
                     ([e.find('offset')] if e.tag in ('direction', 'harmony') else []):
                if d is not None and d.text:
                    d.text = str(int(Fr(int(float(d.text)) * D, div)))


def set_child(note, tag, text):
    old = note.find(tag)
    if old is not None:
        old.text = text
        return
    new = etree.Element(tag)
    new.text = text
    idx = NOTE_ORDER.index(tag)
    at = len(note)
    for i, c in enumerate(note):
        if c.tag in NOTE_ORDER and NOTE_ORDER.index(c.tag) > idx:
            at = i
            break
    note.insert(at, new)


def strip(note, *tags):
    for t in tags:
        for c in note.findall(t):
            note.remove(c)


def bar_events(notes, mi):
    return [n for n in notes if n['mi'] == mi]


def mergeable(eu, el):
    if len(eu) != len(el) or not eu:
        return False
    for a, b in zip(eu, el):
        if a['chord'] or b['chord'] or a['grace'] or b['grace'] or a['voice'] != '1' or b['voice'] != '1':
            return False
        for k in ('rel', 'dur', 'rest', 'type', 'dots', 'tie_start', 'tie_stop', 'lyric', 'tmod'):
            if a[k] != b[k]:
                return False
        if not a['rest'] and (a['midi'] is None or b['midi'] is None or b['midi'] > a['midi']):
            return False          # crossed parts are never chorded (SKILL.md 7.6)
    return True


SPANNERS = ('wedge', 'dashes', 'bracket', 'octave-shift', 'pedal')


def dir_key(e):
    """what a <direction> prints: its direction-type content, without placement"""
    return tuple((x.tag, (x.text or '').strip(), x.get('type')) for x in e.iter()
                 if x.tag not in ('direction', 'direction-type', 'offset', 'staff', 'voice', 'sound', 'footnote', 'level'))


def timed_dirs(meas):
    """[(time in divisions, <direction>)] in a measure"""
    t, out = 0, []
    for e in meas:
        if e.tag == 'direction':
            out.append((t, e))
        elif e.tag in ('backup', 'forward'):
            t += int(e.findtext('duration')) * (1 if e.tag == 'forward' else -1)
        elif e.tag == 'note' and e.find('chord') is None and e.find('grace') is None:
            t += int(e.findtext('duration') or 0)
    return out


def lower_dir(e):
    """a lower part's <direction> for the shared staff: its spanners renumbered clear of the upper part's"""
    d = copy.deepcopy(e)
    for x in d.iter(*SPANNERS):
        if x.get('number'):
            x.set('number', str(int(x.get('number')) + 4))
    if d.find('voice') is not None:
        d.find('voice').text = '2'
    return d


def slurs_above(part, merged):
    """An upper part's slur that starts where the two parts share stems and runs into bars where they divide goes
    above, as a print sets it: Verovio picks the side at its first note alone (a ballad TTBB's bars 11-14)."""
    open_ = {}
    for i, m in enumerate(part.findall('measure')):
        for n in m.findall('note'):
            if (n.findtext('voice') or '1') != '1':
                continue
            for sl in sorted(n.iter('slur'), key=lambda x: x.get('type') != 'stop'):
                if sl.get('type') == 'start':
                    open_[sl.get('number') or '1'] = (i, sl)
                elif sl.get('type') == 'stop' and (sl.get('number') or '1') in open_:
                    i0, st = open_.pop(sl.get('number') or '1')
                    if merged[i0] and not all(merged[i0:i + 1]) and not (st.get('placement') or st.get('orientation')):
                        st.set('placement', 'above')


def build_pair(up, lo, nu, nl, pid, name, abbr, owners, syl_holder):
    """Write parts `up` and `lo` onto one staff; return the new <part>.
    owners[note id] -> set of part indices sounding that notehead;
    syl_holder[(part, note id)] -> note id whose printed syllable that part reads."""
    D = 1
    for p in (up, lo):
        for d in p.iter('divisions'):
            D = lcm(D, int(d.text))
    normalise_divisions(up, D)
    normalise_divisions(lo, D)
    mu, ml = up.findall('measure'), lo.findall('measure')
    lo_el = {e.get('id'): e for e in lo.iter('note')}
    if len(mu) != len(ml):
        sys.exit(f'{name}: the two parts have {len(mu)} and {len(ml)} bars; cannot share a staff')
    pu, pl = nu[0]['part'] if nu else None, nl[0]['part'] if nl else None
    ev = [(bar_events(nu, i), bar_events(nl, i)) for i in range(len(mu))]
    merged = [mergeable(a, b) for a, b in ev]
    changed = True
    while changed:                            # a tie never changes voice
        changed = False
        for i, (a, b) in enumerate(ev):
            if not merged[i]:
                continue
            firsts = [x[0] for x in (a, b) if x]
            lasts = [x[-1] for x in (a, b) if x]
            if (i > 0 and not merged[i - 1] and any(n['tie_stop'] for n in firsts)) or \
               (i + 1 < len(ev) and not merged[i + 1] and any(n['tie_start'] for n in lasts)):
                merged[i] = False
                changed = True
    part = etree.Element('part', id=pid)
    lo_clef = None
    # a lower-voice extender runs on to the next syllable-less note in its voice, and 7.4 moves the
    # lower part's words to line 1 where both sing them: end it on its last held note (SKILL.md 7.6,
    # Verovio only)
    line2 = {'open': False, 'last': None, 'num': '2'}
    up_el = {e.get('id'): e for e in up.iter('note')}

    def extends(el):
        return any(ly.find('extend') is not None and ly.find('extend').get('type') != 'stop'
                   for ly in el.findall('lyric'))

    def close_line2():
        if line2['open'] and line2['last'] is not None:
            ly = etree.SubElement(line2['last'], 'lyric', number=line2['num'])
            etree.SubElement(ly, 'extend', type='stop')
        line2['open'], line2['last'] = False, None
    for i, (mU, mL) in enumerate(zip(mu, ml)):
        a, b = ev[i]
        m = etree.SubElement(part, 'measure', {k: v for k, v in mU.attrib.items() if k != 'width'})
        la = mL.find('attributes')
        if la is not None and la.find('clef') is not None:
            lo_clef = copy.deepcopy(la.find('clef'))
            lo_clef.attrib.pop('number', None)
        clef_due = la is not None and la.find('clef') is not None
        # one line only for the same words at the same moments: a staggered entrance needs its own
        # copy under its own note (SKILL.md 7.4)
        sa = [(n['rel'], n['lyric']) for n in a if n['lyric']]
        sb = [(n['rel'], n['lyric']) for n in b if n['lyric']]
        same_words = sa == sb
        # which printed syllable each part reads in this bar
        ha = [n['id'] for n in a if n['lyric']]
        hb = [n['id'] for n in b if n['lyric']]
        for h in ha:
            syl_holder[(pu, h)] = h
        # one line for both, but where only the lower part holds a syllable over more notes, print
        # its copy, with the extender (SKILL.md 7.4): the upper part reads it from there
        take = set()
        if same_words and not merged[i]:
            take = {y for x, y in zip(ha, hb) if extends(lo_el[y]) and not extends(up_el[x])}
        # a word's last syllable moved to voice 2 (with its extender, as the page prints "Cre - das.___"): Verovio
        # hyphenates a word along one voice, and "a-" (voice 1) with "-gain!" in voice 2 drew the hyphens on to voice
        # 1's next word, bars later. So the syllable before it ends its hyphen itself ("a -") and the moved one stands
        # alone. A middle syllable is not moved (its word goes on in voice 1)
        take -= {y for x, y in zip(ha, hb) if (up_el[x].findtext('lyric/syllabic') or 'single') == 'middle'}
        split_end = {y for x, y in zip(ha, hb) if y in take and (up_el[x].findtext('lyric/syllabic') or '') == 'end'}
        if merged[i] or same_words:
            for x, y in zip(ha, hb):
                if y in take:
                    syl_holder[(pu, x)] = y
                    syl_holder[(pl, y)] = y
                else:
                    syl_holder[(pl, y)] = x
        else:
            for y in hb:
                syl_holder[(pl, y)] = y
        taken_up = {x for x, y in zip(ha, hb) if y in take}
        partner_take = {x: y for x, y in zip(ha, hb) if y in take}
        partner = {x['id']: y for x, y in zip(a, b)} if merged[i] else {}
        # the lower part's directions (dynamics, hairpins, words) go on the shared staff too, except one the upper
        # part already has at the same moment (one "mp" for both); in a chorded bar each before the note it is at
        up_dirs = {(tt, dir_key(d)) for tt, d in timed_dirs(mU)}
        lo_dirs = [(tt, d) for tt, d in timed_dirs(mL) if (tt, dir_key(d)) not in up_dirs]
        pend = list(lo_dirs) if merged[i] else []
        t = Fr(0)
        placed_clef = False
        for e in mU:
            if e.tag == 'print':
                continue
            c = copy.deepcopy(e)
            if e.tag == 'attributes':
                for cl in c.findall('clef'):
                    c.remove(cl)
                if clef_due and lo_clef is not None and not placed_clef:
                    idx = len(c)
                    for j, ch in enumerate(c):
                        if ch.tag in ('staff-details', 'transpose', 'directive', 'measure-style', 'for-part'):
                            idx = j
                            break
                    c.insert(idx, copy.deepcopy(lo_clef))
                    placed_clef = True
                m.append(c)
                continue
            if e.tag != 'note':
                if e.tag in ('backup', 'forward'):
                    q = int(e.findtext('duration'))
                    t += q if e.tag == 'forward' else -q
                m.append(c)
                continue
            if c.find('chord') is None:
                while pend and pend[0][0] <= t:
                    m.append(lower_dir(pend.pop(0)[1]))
            if c.find('chord') is None and c.find('grace') is None:
                t += int(c.findtext('duration') or 0)
            n_id = c.get('id')
            owners.setdefault(n_id, set()).add(pu)
            if n_id in taken_up:
                strip(c, 'lyric')
                if partner_take.get(n_id) in split_end:
                    # the voice-1 syllable before it, already written: ends its own hyphen
                    for pn in reversed([x for x in part.iter('note') if (x.findtext('voice') or '1') == '1']):
                        ly = next((l for l in pn.findall('lyric') if (l.get('number') or '1') == '1'), None)
                        if ly is None:
                            continue
                        sy = ly.find('syllabic')
                        if sy is not None and sy.text in ('begin', 'middle'):
                            sy.text = 'single' if sy.text == 'begin' else 'end'
                            tx = ly.find('text')
                            if tx is not None:
                                tx.text = (tx.text or '') + ' -'
                        break
            if merged[i]:
                set_child(c, 'voice', '1')
                m.append(c)
                y = partner.get(n_id)
                if y is not None and not y['rest']:
                    if y['midi'] == midi(e):
                        owners[n_id].add(pl)                    # unison: one notehead, both parts
                        UNISON_OF[y['id']] = n_id
                    else:
                        lc = copy.deepcopy(lo_el[y['id']])
                        strip(lc, 'lyric', 'beam', 'stem')
                        nots = lc.find('notations')
                        if nots is not None:
                            for ch in list(nots):
                                if ch.tag != 'tied':
                                    nots.remove(ch)
                        lc.insert(0, etree.Element('chord'))
                        set_child(lc, 'voice', '1')
                        m.append(lc)
                        owners.setdefault(lc.get('id'), set()).add(pl)
                elif y is not None:
                    owners[n_id].add(pl)                        # the shared rest
            else:
                set_child(c, 'voice', str(2 * int(c.findtext('voice') or 1) - 1))
                if c.find('rest') is None:
                    set_child(c, 'stem', 'up')
                m.append(c)
        for _, d in pend:
            m.append(lower_dir(d))
        if clef_due and lo_clef is not None and not placed_clef:
            at = etree.Element('attributes')
            at.append(copy.deepcopy(lo_clef))
            m.insert(0, at)
        if merged[i]:
            if hb:
                close_line2()
            continue
        if t:
            bk = etree.SubElement(m, 'backup')
            etree.SubElement(bk, 'duration').text = str(t)
        # where both voices rest at the same moment for the same time, one rest is printed, lit
        # for both parts: two stacked copies of every rest read as clutter
        up_rests = {(x['rel'], x['dur']): x['id'] for x in a if x['rest'] and not x['chord']}
        lo_keep = {id(d) for _, d in lo_dirs}
        for e in mL:
            if e.tag == 'direction' and id(e) in lo_keep:
                m.append(lower_dir(e))
                continue
            if e.tag not in ('note', 'backup', 'forward'):
                continue
            c = copy.deepcopy(e)
            if e.tag == 'note':
                owners.setdefault(c.get('id'), set()).add(pl)
                me = next((x for x in b if x['id'] == c.get('id')), None)
                if me is not None and me['rest'] and (me['rel'], me['dur']) in up_rests:
                    c.set('print-object', 'no')
                    owners.setdefault(up_rests[(me['rel'], me['dur'])], set()).add(pl)
                set_child(c, 'voice', str(2 * int(c.findtext('voice') or 1)))
                if c.find('rest') is None:
                    set_child(c, 'stem', 'down')
                lys = c.findall('lyric')
                num = '1' if c.get('id') in take else '2'
                if lys and ((same_words and num == '2') or line2['num'] != num):
                    close_line2()                   # its words are printed on the other line from here
                for j, ly in enumerate(sorted(lys, key=lambda l: int(re.sub(r'\D', '', l.get('number') or '1') or 1))):
                    if (same_words and num == '2') or j > 0:
                        c.remove(ly)
                    else:
                        ly.set('number', num)
                        if c.get('id') in split_end and ly.find('syllabic') is not None:
                            ly.find('syllabic').text = 'single'      # its hyphen is drawn by the syllable before
                        ly.attrib.pop('placement', None)
                        ly.attrib.pop('default-y', None)
                        ext = ly.find('extend')
                        line2['open'] = ext is not None and ext.get('type') != 'stop'
                        line2['last'], line2['num'] = None, num
                if not lys and c.find('rest') is None and c.find('chord') is None and line2['open']:
                    line2['last'] = c
            m.append(c)
    slurs_above(part, merged)
    return part, sum(merged), len(merged)


ACC = {-2: 'flat-flat', -1: 'flat', 0: 'natural', 1: 'sharp', 2: 'double-sharp'}
ACC_AFTER = ('type', 'dot', 'voice', 'instrument', 'footnote', 'level', 'unpitched', 'pitch', 'rest', 'chord',
             'grace', 'cue', 'duration', 'tie')


def anchor_octave_shifts(root):
    """Verovio reads an <octave-shift> placed by <offset> loosely: a short 8vb under a piano LH ran on for bars as a
    dashed line under the RH, its notes printed at sounding pitch ("could not be set as running"). Move each start
    to just before the first note of its staff at or after its moment, and each stop to just before the last note of
    its staff that starts before its moment (the shift's last note), without the offset. Returns how many moved."""
    n = 0
    for part in root.findall('part'):
        for m in part.findall('measure'):
            ds = [d for d in m.findall('direction') if d.find('direction-type/octave-shift') is not None]
            if not ds:
                continue
            # each element's moment in the bar, in divisions (keyed by the element: an lxml proxy's id() is not stable)
            t, last, at = 0, 0, {}
            for e in m:
                if e.tag == 'direction':
                    at[e] = t + int(e.findtext('offset') or 0)
                elif e.tag in ('backup', 'forward'):
                    t += int(e.findtext('duration')) * (1 if e.tag == 'forward' else -1)
                elif e.tag == 'note':
                    on = last if e.find('chord') is not None else t
                    at[e] = on
                    if e.find('chord') is None:
                        last = t
                        if e.find('grace') is None:
                            t += int(e.findtext('duration') or 0)
            for d in ds:
                kind = d.find('direction-type/octave-shift').get('type')
                stf = d.findtext('staff') or '1'
                when = at[d]
                notes = [e for e in m if e.tag == 'note' and e.find('chord') is None and e.find('rest') is None
                         and (e.findtext('staff') or '1') == stf]
                if kind == 'stop':
                    cand = [e for e in notes if at[e] < when]
                    tgt = cand[-1] if cand else None
                else:
                    tgt = next((e for e in notes if at[e] >= when), None)
                if tgt is None:
                    continue
                m.remove(d)
                off = d.find('offset')
                if off is not None:
                    d.remove(off)
                m.insert(list(m).index(tgt), d)
                n += 1
    return n


def _melisma_end(seq, k, line, with_last=False):
    """seq: one voice's notes in order (dicts with on, dur, rest, lyrics); the end of the melisma that starts at k: the
    end of the last note before the next note with a syllable on `line`, or a rest (with_last: and that note's index)"""
    end, last = seq[k]['on'] + seq[k]['dur'], k
    for j in range(k + 1, len(seq)):
        x = seq[j]
        if x['rest'] or line in x['lyrics'] or x['on'] > end:     # a gap: the voice stops (a chorded bar)
            break
        end, last = x['on'] + x['dur'], j
        if line in x.get('stops', ()):                           # the line's explicit end
            break
    return (end, last) if with_last else end


def extender_problems(notes_by_part, sung, disp, syl_holder, names):
    """Every syllable with a melisma line (<extend>) in the file shown has one on the shown score, on the copy the
    part reads (syl_holder), ending where the file's ends. Rebuilt from both files' notes, not from the drawing."""
    # the shown score: every note's time, voice and printed lyric lines, by id
    shown, seqs = {}, {}
    for part in disp.findall('part'):
        div, pos = 1, Fr(0)
        for m in part.findall('measure'):
            t, mx, last = pos, pos, pos
            for e in m:
                if e.tag == 'attributes' and e.find('divisions') is not None:
                    div = int(e.findtext('divisions'))
                elif e.tag in ('backup', 'forward'):
                    t += Fr(int(e.findtext('duration')), div) * (1 if e.tag == 'forward' else -1)
                elif e.tag == 'note':
                    ch = e.find('chord') is not None
                    on = last if ch else t
                    d = Fr(0) if e.find('grace') is not None else Fr(int(e.findtext('duration') or 0), div)
                    lys = {(l.get('number') or '1'): l for l in e.findall('lyric') if l.get('print-object') != 'no'
                           and (l.findtext('text') or '').strip()}      # a bare <extend type="stop"> is no syllable
                    rec = dict(on=on, dur=d, rest=e.find('rest') is not None, lyrics=lys, part=part.get('id'),
                               voice=e.findtext('voice') or '1',
                               stops={(l.get('number') or '1') for l in e.findall('lyric')
                                      if l.find('extend') is not None and l.find('extend').get('type') == 'stop'})
                    if e.get('id'):
                        shown[e.get('id')] = rec
                    if not ch and e.find('grace') is None:
                        seqs.setdefault((part.get('id'), rec['voice']), []).append(rec)
                        last = t
                        t += d
                mx = max(mx, t)
            pos = mx
    out, expected = [], []
    for i in sung:
        seq = [n for n in notes_by_part[i] if not n['chord'] and not n['grace']]
        by = {}
        for k, n in enumerate(seq):
            by.setdefault(n['voice'], []).append(n)
        for v, ns in by.items():
            src = [dict(on=n['on'], dur=n['dur'], rest=n['rest'],
                        lyrics={(l.get('number') or '1') for l in n['el'].findall('lyric')
                                if (l.findtext('text') or '').strip()},
                        stops={(l.get('number') or '1') for l in n['el'].findall('lyric')
                               if l.find('extend') is not None and l.find('extend').get('type') == 'stop'}, n=n)
                   for n in ns]
            for k, r in enumerate(src):
                n = r['n']
                ly = next((l for l in n['el'].findall('lyric') if l.find('extend') is not None
                           and l.find('extend').get('type') != 'stop' and l.get('print-object') != 'no'), None)
                # a syllable written once for two staves (this part's copy unprinted, SKILL.md 7.7): the page draws
                # its melisma line on the printed row the part reads, though the hidden copy carries no <extend>
                hid = next((l for l in n['el'].findall('lyric') if l.get('print-object') == 'no'
                            and (l.findtext('text') or '').strip()), None) if ly is None else None
                if (ly is None and hid is None) or n['rest']:
                    continue
                want, lastk = _melisma_end(src, k, (ly if ly is not None else hid).get('number') or '1', True)
                if want <= n['on'] + n['dur']:
                    continue                       # a line under one note only: nothing to see
                h = syl_holder.get((i, n['id']), n['id'])
                # the printed syllable goes on with a hyphen ("o - pen"): the hyphen holds it, so no line is added for
                # a hidden copy of it (one score drew both)
                if ly is None and h in shown and any(l.findtext('syllabic') in ('begin', 'middle')
                                                     for l in shown[h]['lyrics'].values()):
                    continue
                expected.append((h, src[lastk]['n']['id'], f"{names[i]} bar {n['mi'] + 1} \"{(n['lyric'] or ('', ''))[1]}\""))
                if ly is None:
                    continue                       # drawn and checked on the engraving (fix_extenders)
                rec = shown.get(h)
                where = f"{names[i]} bar {n['mi'] + 1} \"{(n['lyric'] or ('', ''))[1]}\""
                if rec is None:
                    out.append(f'{where}: not on the shown score')
                    continue
                lys = [l for l in rec['lyrics'].values() if l.find('extend') is not None
                       and l.find('extend').get('type') != 'stop']
                if not lys:
                    out.append(f'{where}: its melisma line is not shown')
                    continue
                sq = seqs[(rec['part'], rec['voice'])]
                j = next(j for j, x in enumerate(sq) if x is rec) if any(x is rec for x in sq) else None
                if j is None:
                    continue
                got = _melisma_end([dict(x, lyrics=set(x['lyrics'])) for x in sq], j,
                                   lys[0].get('number') or '1')
                if got != want:
                    out.append(f'{where}: the shown line ends at quarter {float(got):g}, the file\'s at {float(want):g}')
    return out, expected


UNISON_OF = {}       # a lower part's note drawn as the upper part's notehead (a unison on a shared staff) -> that id


def _glyph_right(root):
    """Each music-font glyph defined in a Verovio SVG page -> its right edge in font units (largest x reached by the
    path's points, the absolute and relative commands followed), so a notehead's right edge on the page is
    translate-x + scale x that."""
    S_ = '{http://www.w3.org/2000/svg}'
    out = {}
    for g in root.iter(S_ + 'g', S_ + 'symbol'):
        gid = g.get('id') or ''
        pth = g.find(S_ + 'path')
        if not re.match(r'E[0-9A-F]{3}-', gid) or pth is None:
            continue
        x = y = 0.0
        mx = 0.0
        for cmd, args in re.findall(r'([MmLlHhVvCcSsQqTtZz])([^MmLlHhVvCcSsQqTtZz]*)', pth.get('d') or ''):
            v = [float(a) for a in re.findall(r'-?\d+(?:\.\d+)?', args)]
            step = {'M': 2, 'L': 2, 'T': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'Z': 0}[cmd.upper()]
            for k in range(0, len(v), step or 1) if step else ():
                a = v[k:k + step]
                if len(a) < step:
                    break
                rel = cmd.islower()
                if cmd.upper() == 'H':
                    x = x + a[0] if rel else a[0]
                elif cmd.upper() == 'V':
                    y = y + a[0] if rel else a[0]
                else:
                    ex, ey = a[-2], a[-1]
                    x, y = (x + ex, y + ey) if rel else (ex, ey)
                mx = max(mx, x)
        out[gid] = mx
    return out


def head_right(note_g, glyphs):
    """The right edge (page units) of a note's notehead in Verovio's SVG, or None."""
    S_ = '{http://www.w3.org/2000/svg}'
    best = None
    for hd in note_g.iter(S_ + 'g'):
        if hd.get('class') != 'notehead':
            continue
        for u in hd.iter(S_ + 'use'):
            href = u.get('{http://www.w3.org/1999/xlink}href') or u.get('href') or ''
            mt = re.search(r'translate\(([-\d.]+)[ ,]+[-\d.]+\)\s*scale\(([-\d.]+)', u.get('transform') or '')
            w = glyphs.get(href.lstrip('#'))
            if mt and w is not None:
                r = float(mt.group(1)) + float(mt.group(2)) * w
                best = r if best is None else max(best, r)
    return best


def extender_ends(svgs, expected):
    """The check that every melisma line, read from the finished pages, ends at the right edge of its melisma's last
    notehead (the engraving convention, chosen over lines running the length of the last note, 17 Dec
    2026), or just short of a following word that starts before that edge. Lines whose last note is on a later system
    are counted, not measured. Returns (measured, wrong list of (label, screen, off in page units), over a break)."""
    S_ = '{http://www.w3.org/2000/svg}'
    roots = [etree.fromstring(sv_.encode()) for sv_ in svgs]
    glyphs = [_glyph_right(r) for r in roots]
    by_id = {g.get('id'): (pi, g) for pi, r in enumerate(roots) for g in r.iter(S_ + 'g') if g.get('id')}

    def up(g, cls):
        while g is not None and g.get('class') != cls:
            g = g.getparent()
        return g
    grouped = {}
    for h, end_id, where in expected:
        grouped.setdefault(UNISON_OF.get(h, h), []).append((UNISON_OF.get(end_id, end_id), where))
    n, wrong, broken = 0, [], 0
    for h_, ends in grouped.items():
        h = _base(h_)
        if h not in by_id:
            continue
        pi, ng = by_id[h]
        syl = _verse_syl(ng, h_)
        if syl is None and ng.getparent() is not None and ng.getparent().get('class') == 'chord':
            ng = ng.getparent()
            syl = _verse_syl(ng, h_)
        tx = syl.find(S_ + 'text') if syl is not None else None
        live = [(by_id[e][0], by_id[e][1]) for e, _ in ends if e in by_id]
        if tx is None or not live:
            continue
        pe, eg = max(live, key=lambda pg: (pg[0], head_right(pg[1], glyphs[pg[0]]) or 0))
        if pe != pi or up(eg, 'system') is not up(ng, 'system'):
            broken += 1
            continue
        target = head_right(eg, glyphs[pe])
        if target is None:
            continue
        x, y = float(tx.get('x')), float(tx.get('y'))
        fs = max([float(f) for f in re.findall(r'font-size="(\d+(?:\.\d+)?)px"', etree.tostring(tx).decode())] or [405])
        nxt = [float(t_.get('x')) for t_ in roots[pi].iter(S_ + 'text') if t_ is not tx and t_.get('y') == tx.get('y')
               and float(t_.get('x')) > x and up(t_, 'system') is up(ng, 'system') and ''.join(t_.itertext()).strip()]
        if nxt and min(nxt) - 0.3 * fs < target:
            target = min(nxt) - 0.3 * fs
        rects = [rc for rc in syl.findall(S_ + 'rect') if abs(float(rc.get('y')) - (y - 22 * fs / 405)) < 6 * fs / 405]
        x0 = x + _lyric_width(''.join(tx.itertext()).strip(), fs) + 0.2 * fs
        if not rects:
            if target - x0 >= 0.15 * fs:
                n += 1
                wrong.append((ends[0][1], pi + 1, 'no line'))
            continue
        n += 1
        end = max(float(rc.get('x')) + float(rc.get('width')) for rc in rects)
        if abs(end - target) > 0.15 * fs:
            wrong.append((ends[0][1], pi + 1, round(end - target)))
    return n, wrong, broken


def caesuras_above(root):
    """Every caesura above its staff, one where two parts on a staff both have it: (left, removed). With no side given
    Verovio draws it at the top line but keeps room for it under the staff too, and each copy adds to that: a ballad
    TTBB's screen with two on the Tenors' staff had the Basses 18.2 staff spaces away instead of 13.7."""
    M_, seen, k, gone = '{http://www.music-encoding.org/ns/mei}', set(), 0, 0
    for m in root.iter(M_ + 'measure'):
        seen.clear()
        for c in m.findall(M_ + 'caesura'):
            at = (c.get('staff'), c.get('tstamp'), c.get('startid'))
            if at in seen:
                m.remove(c)
                gone += 1
                continue
            seen.add(at)
            k += 1
            if not c.get('place'):
                c.set('place', 'above')
    return k, gone


def place_breaths(svgs):
    """Every breath mark (comma) into the gap before the note it comes before, so it cannot be read as a mark on that
    note: Verovio draws a breath at the end of the note it follows (the MusicXML holds it there, rightly), which is
    over the next note's head. Centred between the right edge of the staff's last ink
    before (heads, accidentals, dots, rests) and the left edge of the next note (its accidental first), or the
    barline when the next note is in the next bar. Returns (pages, [(screen, clearance each side in staff spaces)])."""
    S_ = '{http://www.w3.org/2000/svg}'
    XL = '{http://www.w3.org/1999/xlink}href'
    out, rep = [], []
    for pi, sv_ in enumerate(svgs):
        if 'class="breath"' not in sv_:
            out.append(sv_)
            continue
        root = etree.fromstring(sv_.encode())
        gl = _glyph_right(root)

        def ext(u):
            mt = re.search(r'translate\(([-\d.]+)[ ,]+([-\d.]+)\)\s*scale\(([-\d.]+)', u.get('transform') or '')
            w = gl.get((u.get(XL) or u.get('href') or '').lstrip('#'))
            if not mt or w is None:
                return None
            x = float(mt.group(1))
            return x, x + float(mt.group(3)) * w, float(mt.group(2))
        for b in [g for g in root.iter(S_ + 'g') if g.get('class') == 'breath']:
            u = b.find(S_ + 'use')
            e = ext(u) if u is not None else None
            meas = b.getparent()
            while meas is not None and meas.get('class') != 'measure':
                meas = meas.getparent()
            if e is None or meas is None:
                continue
            bx, br, by = e
            staves = []
            for st in meas.findall(S_ + 'g'):
                if st.get('class') != 'staff':
                    continue
                ys = [float(v) for p in st.findall(S_ + 'path') for v in re.findall(r'[ML]\s*[-\d.]+\s+([-\d.]+)', p.get('d') or '')]
                if ys:
                    staves.append((max(min(ys) - by, by - max(ys), 0), min(ys), max(ys), st))
            if not staves:
                continue
            _, top, bot, st = min(staves, key=lambda s: s[0])
            sp = (bot - top) / 4                            # one staff space
            evs = []                                        # (head left, ink left, ink right) of each note/rest/chord
            for g in st.iter(S_ + 'g'):
                if g.get('class') not in ('note', 'rest', 'chord', 'mRest'):
                    continue
                if g.get('class') == 'note' and any(a.get('class') == 'chord' for a in g.iterancestors(S_ + 'g')):
                    continue
                heads, ink = [], []
                for d in g.iter(S_ + 'g'):
                    c = d.get('class')
                    if c in ('notehead', 'accid', 'rest') or (d is g and c in ('rest', 'mRest')):
                        for uu in d.findall(S_ + 'use'):
                            x_ = ext(uu)
                            if x_:
                                ink.append(x_[:2])
                                if c != 'accid':
                                    heads.append(x_[0])
                    if c == 'dots':
                        for el in d.findall(S_ + 'ellipse'):
                            cx, rx = float(el.get('cx')), float(el.get('rx') or 0)
                            ink.append((cx - rx, cx + rx))
                if heads and ink:
                    evs.append((min(heads), min(i[0] for i in ink), max(i[1] for i in ink)))
            nxt = sorted([ev for ev in evs if ev[0] >= bx - 1.5 * sp], key=lambda ev: ev[0])
            bars = [float(v) for bl in meas.iter(S_ + 'g') if bl.get('class') == 'barLine'
                    for p in bl.findall(S_ + 'path') for v in re.findall(r'M\s*([-\d.]+)', p.get('d') or '') if float(v) > bx - sp]
            right = nxt[0][1] if nxt else (min(bars) if bars else None)
            before = [ev for ev in evs if ev[0] < (nxt[0][0] if nxt else (right or bx)) - 1]
            if right is None or not before:
                continue
            left = max(ev[2] for ev in before)
            w = br - bx
            nx = (left + right) / 2 - w / 2
            u.set('transform', re.sub(r'translate\([-\d.]+', f'translate({nx:.0f}', u.get('transform'), count=1))
            rep.append((pi + 1, round(((right - left) - w) / 2 / sp, 2)))
        out.append(etree.tostring(root).decode())
    return out, rep


def fix_extenders(svgs, expected):
    """On the engraving itself: each melisma line the file has (expected: (note id of the printed syllable, id of the
    melisma's last note, label)) runs from the end of its syllable to the right edge of that last note's notehead,
    the engraving convention (to the end of the system when the note is on the next one; until 17 Dec 2026 it ran the
    length of the last note, dropped for the convention), whatever Verovio drew (it leaves some lines out, and stops some at the notehead, a stub
    under a word that already reaches it). Only where a following syllable on the same row starts before that end
    does the line stop just short of it; those are returned as collisions. Returns the pages (SVG text), how many lines
    were already right, how many were added or changed, the lines not on the picture, and the collisions
    (label, page, x, y)."""
    S_ = '{http://www.w3.org/2000/svg}'
    roots = [etree.fromstring(sv_.encode()) for sv_ in svgs]
    glyphs = [_glyph_right(r) for r in roots]
    by_id = {}
    for pi, r in enumerate(roots):
        for g in r.iter(S_ + 'g'):
            if g.get('id'):
                by_id[g.get('id')] = (pi, g)

    def up(g, cls):
        while g is not None and g.get('class') != cls:
            g = g.getparent()
        return g

    def xpos(g):
        use = next(g.iter(S_ + 'use'), None)
        mt = re.search(r'translate\(([-\d.]+)', use.get('transform') or '') if use is not None else None
        return float(mt.group(1)) if mt else None

    def barline_x(meas):
        xs = [float(v) for b in meas.iter(S_ + 'g') if b.get('class') == 'barLine'
              for pth in b.iter(S_ + 'path') for v in re.findall(r'M\s*([-\d.]+)', pth.get('d') or '')]
        return max(xs) if xs else None

    def note_end_x(eg, fs):
        """where the last note's length ends on the page: before the next note or rest of its layer in its bar, else
        the bar's end"""
        lay = up(eg, 'layer')
        head = eg if eg.getparent() is None or eg.getparent().get('class') != 'chord' else eg.getparent()
        evs = [g for g in lay.iter(S_ + 'g') if g.get('class') in ('note', 'chord', 'rest', 'mRest', 'space')
               and (g.get('class') != 'note' or g.getparent().get('class') != 'chord')] if lay is not None else []
        k = next((j for j, g in enumerate(evs) if g is head), None)
        if k is not None:
            for g in evs[k + 1:]:
                gx = xpos(g)
                if gx is not None:
                    return gx - 0.25 * fs
        bx = barline_x(up(eg, 'measure'))
        return (bx - 0.2 * fs) if bx is not None else None

    def system_end_x(g, fs):
        sy = up(g, 'system')
        xs = [barline_x(m) for m in sy.iter(S_ + 'g') if m.get('class') == 'measure'] if sy is not None else []
        xs = [v for v in xs if v is not None]
        return max(xs) - 0.2 * fs if xs else None
    right, changed_n, missing, changed, collide, nolen = 0, 0, [], set(), [], 0
    # several parts reading one printed syllable (words written once): one line, as long as the longest melisma
    grouped = {}
    for h, end_id, where in expected:
        h, end_id = UNISON_OF.get(h, h), UNISON_OF.get(end_id, end_id)
        grouped.setdefault(h, []).append((end_id, where))
    for h_, ends in grouped.items():
        h = _base(h_)
        where = ends[0][1] + (f' (and {len(ends) - 1} more reading it)' if len(ends) > 1 else '')
        end_id = None
        best = None
        for e_id, _ in ends:
            if e_id in by_id:
                pe_, eg_ = by_id[e_id]
                key = (pe_, xpos(eg_) or 0)
                if best is None or key > best:
                    best, end_id = key, e_id
        end_id = end_id or ends[0][0]
        if h not in by_id or end_id not in by_id:
            missing.append(f'{where}: not on the engraving')
            continue
        pi, ng = by_id[h]
        syl = _verse_syl(ng, h_)
        if syl is None and ng.getparent() is not None and ng.getparent().get('class') == 'chord':
            ng = ng.getparent()                   # a chord's words hang on the chord
            syl = _verse_syl(ng, h_)
        tx = syl.find(S_ + 'text') if syl is not None else None
        if tx is None:
            missing.append(f'{where}: no printed syllable')
            continue
        x, y = float(tx.get('x')), float(tx.get('y'))
        fs = max([float(f) for f in re.findall(r'font-size="(\d+(?:\.\d+)?)px"', etree.tostring(tx).decode())] or [405])
        x0 = x + _lyric_width(''.join(tx.itertext()).strip(), fs) + 0.2 * fs
        pe, eg = by_id[end_id]
        same = pe == pi and up(eg, 'system') is up(ng, 'system')
        # the engraving convention (chosen 17 Dec 2026): the line ends at the right edge of the melisma's last
        # notehead, not the length of that note; over a system break, at the system's end
        xe = (head_right(eg, glyphs[pe]) or note_end_x(eg, fs)) if same else system_end_x(ng, fs)
        if xe is None:
            missing.append(f'{where}: its last note has no place on the engraving')
            continue
        # a following syllable on the same row that starts before that end: the line stops short of it
        nxt = [float(t_.get('x')) for t_ in roots[pi].iter(S_ + 'text') if t_ is not tx and t_.get('y') == tx.get('y')
               and float(t_.get('x')) > x and up(t_, 'system') is up(ng, 'system')
               and ''.join(t_.itertext()).strip()]          # an empty text (a bare line end) is no word
        if nxt and min(nxt) - 0.3 * fs < xe:
            # a word on the next note starts a little left of it: the line simply stops short of it. A word starting
            # well before the next note (over the held note itself, a staggered entry) is a collision, listed
            if min(nxt) < xe + 0.25 * fs - 0.8 * fs:
                collide.append((where, pi, x, y))
            xe = min(nxt) - 0.3 * fs
        ext = [rc for rc in syl.findall(S_ + 'rect') if abs(float(rc.get('y')) - (y - 22 * fs / 405)) < 6 * fs / 405]
        if xe - x0 < 0.15 * fs:
            nolen += 1                             # the word is as long as its note: no line to see
            if ext:                                # no length to show: Verovio's stub goes
                for rc in ext:
                    syl.remove(rc)
                changed.add(pi)
            continue
        if ext:
            rc = max(ext, key=lambda r_: float(r_.get('x')) + float(r_.get('width')))
            if abs(float(rc.get('x')) + float(rc.get('width')) - xe) <= 0.15 * fs:
                right += 1
                continue
            rc.set('width', f'{xe - float(rc.get("x")):.0f}')
        else:
            etree.SubElement(syl, S_ + 'rect', x=f'{x0:.0f}', y=f'{y - 22 * fs / 405:.0f}',
                             height=f'{22 * fs / 405:.0f}', width=f'{xe - x0:.0f}')
        changed_n += 1
        changed.add(pi)
    out = [etree.tostring(r).decode() if pi in changed else sv_ for pi, (r, sv_) in enumerate(zip(roots, svgs))]
    return out, right, changed_n, missing, collide, nolen


def mark_accidentals(root):
    """Verovio prints only the accidentals a MusicXML writes as <accidental>; it does not work them
    out from <alter>, and a file that leaves them to the reader (Sibelius does) shows B-flat for
    B-natural (SKILL.md 8.1). Write the ones the score needs: per staff, both voices together,
    against the key signature and what earlier notes in the bar have already altered; a note tied
    over from the last bar shows none. Returns how many were added."""
    added = 0
    for part in root.findall('part'):
        fifths, div = 0, 1
        for m in part.findall('measure'):
            key = {}
            for e in m:
                if e.tag == 'attributes':
                    if e.find('key/fifths') is not None:
                        fifths = int(e.findtext('key/fifths'))
                    if e.find('divisions') is not None:
                        div = int(e.findtext('divisions'))
            order = 'FCGDAEB' if fifths >= 0 else 'BEADGCF'
            key = {st: (1 if fifths > 0 else -1) for st in order[:abs(fifths)]}
            evs, t, k = [], Fr(0), 0
            for e in m:
                if e.tag == 'backup':
                    t -= Fr(int(e.findtext('duration')), div)
                elif e.tag == 'forward':
                    t += Fr(int(e.findtext('duration')), div)
                elif e.tag == 'note':
                    on = evs[-1][0] if (e.find('chord') is not None and evs) else t
                    evs.append((on, k, e))
                    k += 1
                    if e.find('chord') is None and e.find('grace') is None:
                        t += Fr(int(e.findtext('duration') or 0), div)
            state = {}
            for _, _, n in sorted(evs, key=lambda x: (x[0], x[1])):
                p = n.find('pitch')
                if p is None:
                    continue
                # an accidental holds on its own staff only (a piano RH E-natural does not touch the LH's E-flat)
                st, octv = p.findtext('step'), (n.findtext('staff') or '1', p.findtext('octave'))
                alt = int(float(p.findtext('alter') or 0))
                held = any(x.get('type') == 'stop' for x in n.findall('tie'))
                have = n.find('accidental')
                now = state.get((st, octv), key.get(st, 0))
                if have is not None:
                    state[(st, octv)] = alt
                    continue
                if held or alt == now or alt not in ACC:
                    if not held:
                        state[(st, octv)] = alt
                    continue
                acc = etree.Element('accidental')
                acc.text = ACC[alt]
                at = 0
                for j, ch in enumerate(n):
                    if ch.tag in ACC_AFTER:
                        at = j + 1
                n.insert(at, acc)
                state[(st, octv)] = alt
                added += 1
    return added


MEI_ACC = {'s': 1, 'f': -1, 'n': 0, 'x': 2, 'ss': 2, 'ff': -2, 'ns': 1, 'nf': -1}


def pitch_readback(tk):
    """Every note as a singer would read it off the page Verovio draws, against the pitch it
    plays: written accidentals, else the key signature and what earlier notes in the bar on that
    staff have altered. Returns [(bar, staff, note name, reads, sounds)] where they differ."""
    M = '{http://www.music-encoding.org/ns/mei}'
    X = '{http://www.w3.org/XML/1998/namespace}id'
    root = etree.fromstring(tk.getMEI().encode())
    q = {}
    for ev in tk.renderToTimemap():
        for i in ev.get('on', []):
            q.setdefault(i, ev['qstamp'])
    key, bad = {}, []
    held = {t.get('endid', '').lstrip('#') for t in root.iter(M + 'tie')}   # tied over: reads as its first note

    def setkey(el, n=None):
        sig = el.get('keysig') or next((k.get('sig') for k in el.iter(M + 'keySig')), None)
        if sig is None:
            return
        d = {}
        if sig not in ('0', 'mixed'):
            k, a = int(sig[:-1]), (1 if sig[-1] == 's' else -1)
            d = {st: a for st in ('fcgdaeb' if a > 0 else 'beadgcf')[:k]}
        if n is None:
            for s_ in list(key) or ['*']:
                key[s_] = d
            key['*'] = d
        else:
            key[n] = d
    for el in root.iter(M + 'scoreDef', M + 'staffDef', M + 'measure'):
        if el.tag == M + 'scoreDef':
            setkey(el)
        elif el.tag == M + 'staffDef':
            setkey(el, el.get('n'))
        else:
            for st in el.findall(M + 'staff'):
                n = st.get('n')
                kd = key.get(n, key.get('*', {}))
                notes = [(q.get(nt.get(X)), k, nt) for k, nt in enumerate(st.iter(M + 'note'))
                         if nt.get(X) not in held and nt.get('tie') not in ('m', 't')]
                state = {}
                for qs, _, nt in sorted((x for x in notes if x[0] is not None), key=lambda x: (x[0], x[1])):
                    pn, oc = nt.get('pname'), nt.get('oct')
                    w = nt.get('accid') or next((a.get('accid') for a in nt.findall(M + 'accid') if a.get('accid')), None)
                    g = nt.get('accid.ges') or next((a.get('accid.ges') for a in nt.findall(M + 'accid') if a.get('accid.ges')), None)
                    sounds = MEI_ACC.get(g, MEI_ACC.get(w, 0)) if (g or w) else 0
                    reads = MEI_ACC[w] if w in MEI_ACC else state.get((pn, oc), kd.get(pn, 0))
                    state[(pn, oc)] = reads
                    if reads != sounds:
                        nm = lambda a: pn.upper() + {-2: 'bb', -1: 'b', 0: '', 1: '#', 2: '##'}[a] + oc
                        bad.append((el.get('n'), n, nm(sounds), nm(reads), nm(sounds)))
    return bad


def mark_tuplets(root):
    """Notes timed as tuplets (<time-modification>) but with no <tuplet> marking print with no
    bracket or number, so a triplet looks like a misprint. Group each voice's run of them into
    tuplets (a group is complete when it fills its normal notes' worth) and mark the ends.
    Returns how many groups were marked."""
    count = 0
    for part in root.findall('part'):
        for m in part.findall('measure'):
            notes = [e for e in m if e.tag == 'note' and e.find('chord') is None and e.find('grace') is None]
            if any(e.find('.//tuplet') is not None for e in notes):
                continue
            by_voice = {}
            for e in notes:
                by_voice.setdefault((e.findtext('voice') or '1', e.findtext('staff') or '1'), []).append(e)
            for vs in by_voice.values():
                group, total, need = [], 0, None
                for e in vs + [None]:
                    tm = e.find('time-modification') if e is not None else None
                    if tm is None:
                        group, total, need = [], 0, None
                        continue
                    act, nor = int(tm.findtext('actual-notes') or 3), int(tm.findtext('normal-notes') or 2)
                    d = int(e.findtext('duration') or 0)
                    if not group:
                        need = Fr(nor) * Fr(d * act, nor)       # the group's length: nor normal notes
                    group.append(e)
                    total += d
                    if total >= need:
                        if total == need and len(group) > 1:
                            for el, kind in ((group[0], 'start'), (group[-1], 'stop')):
                                nots = el.find('notations')
                                if nots is None:
                                    nots = etree.Element('notations')
                                    at = len(el)
                                    for i2, ch in enumerate(el):
                                        if ch.tag in ('lyric', 'play', 'listen'):
                                            at = i2
                                            break
                                    el.insert(at, nots)
                                t = etree.SubElement(nots, 'tuplet', type=kind)
                                if kind == 'start':
                                    t.set('bracket', 'yes')
                            count += 1
                        group, total, need = [], 0, None
    return count


def default_pairs(names, sung):
    order = [i for i in range(len(names)) if i in sung and not names[i].lower().startswith('solo')]
    return [tuple(order[k:k + 2]) for k in range(0, len(order) - 1, 2)]


def display_score(root, parts, notes_by_part, pairs, sung):
    """Return (display root, owners, syl_holder, staff names)."""
    owners, syl_holder = {}, {}
    pl = root.find('part-list')
    sps = {sp.get('id'): sp for sp in pl.findall('score-part')}
    names = [(sps[p.get('id')].findtext('part-name') or p.get('id')).strip() for p in parts]
    abbrs = [(sps[p.get('id')].findtext('part-abbreviation') or '').strip() for p in parts]
    pair_of = {}
    for a, b in pairs:
        pair_of[a] = (a, b)
        pair_of[b] = None
    out = etree.Element('score-partwise', version='4.0')
    new_pl = etree.SubElement(out, 'part-list')
    for i, p in enumerate(parts):
        if i in pair_of and pair_of[i] is None:
            continue
        if i in pair_of:
            a, b = pair_of[i]
            pid = f'PX{a}'
            nm = f'{names[a]}\n{names[b]}'
            ab = f'{abbrs[a] or names[a]}\n{abbrs[b] or names[b]}'
            newp, nmerged, nbars = build_pair(copy.deepcopy(parts[a]), copy.deepcopy(parts[b]),
                                              notes_by_part[a], notes_by_part[b], pid, nm, ab, owners, syl_holder)
            # the copies carry the ids given by scan_part, and the notes' 'el' point at the originals;
            # re-link merged chord partners' ids is not needed: ids are attributes, copied verbatim
            print(f'   staff "{names[a]} + {names[b]}": {nmerged} of {nbars} bars as chords, the rest divided')
            sp = etree.SubElement(new_pl, 'score-part', id=pid)
            etree.SubElement(sp, 'part-name').text = nm
            etree.SubElement(sp, 'part-abbreviation').text = ab
            out.append(newp)
        else:
            sp = copy.deepcopy(sps[p.get('id')])
            new_pl.append(sp)
            c = copy.deepcopy(p)
            for pr in c.iter('print'):
                pr.getparent().remove(pr)
            out.append(c)
            if i in sung:
                for n in notes_by_part[i]:
                    owners.setdefault(n['id'], set()).add(i)
                    if n['lyric']:
                        syl_holder[(i, n['id'])] = n['id']
    return out, owners, syl_holder


# ----------------------------------------------------------------------------- audio and timing

def decode(path, sr=22050):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(sr),
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def audio_onsets(x, sr=22050, n=1024, hop=128):
    """Spectral-flux onsets (seconds)."""
    win = np.hanning(n).astype(np.float32)
    nfr = 1 + max(0, (len(x) - n) // hop)
    prev, flux = None, np.zeros(nfr, np.float32)
    for c0 in range(0, nfr, 4096):
        c1 = min(nfr, c0 + 4096)
        idx = np.arange(c0, c1)[:, None] * hop + np.arange(n)[None, :]
        L = np.log1p(100 * np.abs(np.fft.rfft(x[idx] * win, axis=1))).astype(np.float32)
        if prev is not None:
            L = np.vstack([prev[None], L])
            d = np.maximum(0, np.diff(L, axis=0)).sum(1)
            flux[c0:c1] = d
        else:
            d = np.maximum(0, np.diff(L, axis=0)).sum(1)
            flux[c0 + 1:c1] = d
        prev = L[-1]
    k = int(0.4 * sr / hop)
    pad = np.pad(flux, k, mode='edge')
    from numpy.lib.stride_tricks import sliding_window_view
    med = np.median(sliding_window_view(pad, 2 * k + 1), axis=1)[:nfr]
    thr = med + 0.25 * np.percentile(flux, 95)
    w = 4
    padm = np.pad(flux, w, mode='constant')
    mx = sliding_window_view(padm, 2 * w + 1).max(1)[:nfr]
    peaks = np.flatnonzero((flux >= mx) & (flux > thr))
    t = (peaks * hop + n / 2) / sr
    keep, last = [], -1
    for v in t:
        if v - last > 0.05:
            keep.append(v)
            last = v
    return np.array(keep)


HOP_C = 0.05          # seconds per chroma frame


def chroma_audio(x, sr=22050):
    """Pitch-class profile of the audio every HOP_C s (55 Hz - 2 kHz, log magnitude)."""
    n, h = 4096, int(sr * HOP_C)
    nfr = max(0, (len(x) - n) // h)
    f = np.fft.rfftfreq(n, 1 / sr)
    sel = (f > 55) & (f < 2000)
    pc = ((np.round(12 * np.log2(f[sel] / 440)) + 9) % 12).astype(int)
    M = np.zeros((12, sel.sum()), np.float32)
    M[pc, np.arange(sel.sum())] = 1
    win = np.hanning(n).astype(np.float32)
    A = np.zeros((nfr, 12), np.float32)
    for c0 in range(0, nfr, 1000):
        idx = np.arange(c0, min(nfr, c0 + 1000))[:, None] * h + np.arange(n)[None, :]
        A[c0:c0 + len(idx)] = np.log1p(1000 * np.abs(np.fft.rfft(x[idx] * win, axis=1))[:, sel]) @ M.T
    return A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)


def chroma_score(notes, to_audio, nfr):
    """The same profile built from the score's notes (with a little of each note's fifth and third,
    as a voice's overtones put there), placed on the audio timeline by `to_audio`."""
    S = np.zeros((nfr, 12), np.float32)
    for a, b, m in notes:
        i0 = int(to_audio(a) / HOP_C)
        i1 = max(i0 + 1, int(to_audio(b) / HOP_C))
        for hh, w in ((0, 1.0), (7, 0.35), (4, 0.15)):
            S[max(i0, 0):min(i1, nfr), (m + hh) % 12] += w
    return S / (np.linalg.norm(S, axis=1, keepdims=True) + 1e-9)


def dtw_offset(A, S, band):
    """Dynamic time warping of the score's profile S against the audio's A, within +-band frames of
    the straight line. Returns, per frame of S, how far (s) the audio has it from the straight line."""
    n = min(len(A), len(S))
    W = 2 * band + 1
    D = np.full(W, np.inf)
    P = np.zeros((n, W), np.int8)
    ks = np.arange(W)
    for i in range(n):
        c = 1.0 - A[np.clip(i + ks - band, 0, len(A) - 1)] @ S[i]
        if i == 0:
            row = c.copy()
        else:
            up = np.append(D[1:], np.inf)        # the audio holds while the score moves on
            best = np.minimum(D, up)
            P[i] = np.where(D <= up, 0, 1)
            row = c + best
        for k in range(1, W):                    # the audio moves on while the score holds
            v = row[k - 1] + c[k]
            if v < row[k]:
                row[k] = v
                P[i, k] = 2
        D = row
    k, i, off = int(np.argmin(D)), n - 1, np.zeros(n)
    seen = np.zeros(n, bool)
    while i > 0:
        if not seen[i]:
            off[i], seen[i] = (k - band) * HOP_C, True
        p = P[i, k]
        if p == 0:
            i -= 1
        elif p == 1:
            i, k = i - 1, k + 1
        else:
            k -= 1
    return off


class Nominal:
    """Score seconds -> audio seconds before there is audio (--proof and --stills with no mp3): the same
    seconds, at the tempo marks as written from the first downbeat, every fermata its written length."""
    breaks = so = np.zeros(0)

    def __init__(self, end):
        self.dur = self.last_audio = end              # the last notes stay lit to the end of the last bar
        self.cum, self.steps, self.hand = np.zeros(1), [], set()

    def __call__(self, s):
        return np.asarray(s, float)

    def report(self, bar_at, label):
        print(f'\n{label}\n   timing: nominal, the score\'s tempo marks as written (no audio); still times are '
              f'score seconds from the first downbeat, fermatas not held; {self.dur:.1f} s in all')


def save_times(mp3, ref, a, T, ubars, secs, blen, numbers):
    """The timing the lights use, as JSON (steps/10-video-timing.md, "Timings are saved"): "times (<mp3 name>).json" in
    _build/times under the output folder, or in times under it when that folder is itself inside a _build. For every bar
    in the order played: its printed number, its index in the score, its length in quarters, and the audio second at every
    twelfth of a quarter, both ends. With --swing the twelfths are straight and "swing" holds the fraction.
    Rewritten by every run with an mp3, so the file says what the last run's lights did; the hashes say which mp3 and
    score it belongs to, and "timed_by" which audio was measured (a part's mix can be timed by its Balanced track).
    player/make_map.py --times reads it."""
    import datetime, hashlib
    def sha(p):
        with open(p, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    out = os.path.abspath(a.out or os.path.dirname(os.path.abspath(mp3)))
    out = os.path.join(out, 'times') if '_build' in out.split(os.sep) else os.path.join(out, '_build', 'times')
    os.makedirs(out, exist_ok=True)
    bars = []
    for mi, u in ubars:
        n = int(round(float(blen[mi]) * 12))
        bars.append(dict(num=str(numbers[mi]), mi=mi, q=float(blen[mi]), t=[round(float(T(secs(float(u + Fr(k, 12))))), 4) for k in range(n + 1)]))
    stem = os.path.splitext(os.path.basename(mp3))[0]
    path = os.path.join(out, f'times ({stem}).json')
    tmp = f'{path}.{os.getpid()}.tmp'          # the score and lyric videos of one mp3 can be made by two runs at once
    with open(tmp, 'w') as f:
        json.dump(dict(audio=os.path.basename(mp3), audio_sha256=sha(mp3), timed_by=os.path.basename(ref), timed_by_sha256=sha(ref),
                       score=os.path.basename(a.score), score_sha256=sha(a.score),
                       made=datetime.datetime.now().isoformat(timespec='seconds'), by='score_video.py',
                       **({'swing': a.swing} if a.swing else {}), bars=bars), f)
    os.replace(tmp, path)
    print(f'   timing saved: {path}')


class Timing:
    """Score seconds -> audio seconds.

    Anchored as stem_vs_score.py does it: the offset from where the audio first sounds against the
    score's first note, only the tempo refined on onsets. Then re-anchored after every fermata:
    playback holds a fermata longer than written, by an amount the file does not say (Sibelius
    held the two-soloist TTBB's by 0.25 s and 0.45 s), and everything after it runs that much
    late. The hold is measured by aligning the score's pitch content with the audio's (chroma,
    dynamic time warping), which a steady groove cannot fool, and refined to the millisecond on
    the onsets of the stretch that follows."""

    def __init__(self, mp3, notes, first_score, breaks):
        self.x = decode(mp3)
        self.dur = len(self.x) / 22050
        env = envelope(mp3, -50.0)
        sounding = [r for r in runs(env) if r[1] - r[0] >= 0.3]
        if not sounding:
            sys.exit(f'{mp3}: no sound above -50 dBFS')
        self.first_audio = sounding[0][0]
        self.last_audio = sounding[-1][1]
        self.off = self.first_audio - first_score           # anchored at the first entrance
        self.aon = audio_onsets(self.x)
        so = np.array(sorted(set(round(a, 3) for a, _, _ in notes)))
        self.so = so
        self.fit_tempo(so)
        self.breaks = np.array(sorted(breaks))
        self.hand = set()                                   # stretch starts set by --anchor, not fermatas
        self.cum = np.zeros(len(self.breaks) + 1)
        A = chroma_audio(self.x)
        self.A, self.notes = A, notes
        self.fit_holds(A, notes, so)
        # the first entrance can be too quiet to trip the level threshold (a predominant mix with
        # the entering voice 21 dB down started 0.1 s late): the pitch alignment of the first
        # stretch overrules the anchor when they disagree by a frame or more
        self.moved = 0.0
        if abs(self.base) >= 0.03:
            self.moved, self.off = self.base, self.off + self.base
            self.fit_tempo(so)
            self.fit_holds(A, notes, so)
        # then the tempo and every hold together, by least squares on the onsets each lands near:
        # fitted one after the other, a hold left in the tempo spreads over the whole piece (a
        # 0.6 s hold measured 0.49 s), and the tempo refitted round the holds overshoots
        if len(self.breaks):
            for win in (0.15, 0.1, 0.06):
                H = (so[:, None] >= self.breaks[None, :]).astype(float)
                g = self(so)
                ok, near = self.nearest(g, win)
                if ok.sum() < len(self.breaks) + 8:
                    break
                X = np.column_stack([so, H])[ok]
                sol = np.linalg.lstsq(X, near[ok] - self.off, rcond=None)[0]
                self.scale = float(np.clip(sol[0], 0.9, 1.1))
                self.steps = [float(v) for v in sol[1:]]     # one column per fermata: its hold
                self.cum = np.concatenate([[0.0], np.cumsum(self.steps)])
            # the check in the report is against a pitch alignment on the final straight line
            self.dtw = dtw_offset(A, chroma_score(notes, self.straight, len(A)), band=int(3.0 / HOP_C))

    def fit_tempo(self, so):
        scale = 1.0
        for win in (0.5, 0.3, 0.15):                         # refine the tempo only; the anchor stays put
            g = self.off + scale * so
            ok, near = self.nearest(g, win)
            if ok.sum() >= 8:
                X, Y = so[ok], near[ok] - self.off
                scale = float(np.clip(np.dot(X, Y) / max(np.dot(X, X), 1e-9), 0.9, 1.1))
        self.scale = scale

    def fit_holds(self, A, notes, so):
        """One offset per stretch between fermatas: coarse from the pitch alignment, fine from onsets."""
        S = chroma_score(notes, self.straight, len(A))
        self.dtw = dtw_offset(A, S, band=int(3.0 / HOP_C))
        edges = [-1e9] + list(self.breaks) + [1e9]
        # the alignment's own ends are loose: judge from 5 s in to 5 s before the last written note
        self.lo = 5.0
        self.hi = min(self.dur, float(self.straight(max(b for _, b, _ in notes)))) - 5.0
        lo, hi = self.lo, self.hi
        seg = []
        for a, b in zip(edges[:-1], edges[1:]):
            t0, t1 = max(float(self.straight(a)) + 1.0, lo), min(float(self.straight(b)) - 1.0, hi)
            if t1 - t0 < 2.0:
                seg.append(None)
                continue
            coarse = float(np.median(self.dtw[int(t0 / HOP_C):int(t1 / HOP_C)]))
            inside = so[(so >= a) & (so < b)]
            g = self.straight(inside) + coarse
            g = g[(g > t0) & (g < t1)]
            ok, near = self.nearest(g, 0.1)
            if ok.sum() >= 6:
                seg.append(coarse + float(np.median(near[ok] - g[ok])))
            elif len(inside) and seg and a > -1e8:
                # too few onsets to refine, and held chords leave the pitch alignment free to slide
                # (a ballad's last three bars, one chord: -1.1 s where playback held +0.75 s): after
                # a fermata the sound comes back with the next note, so take the first onset after it
                # (a hold is never negative: an onset before the written end is the held note's own)
                prev = seg[-1] if seg[-1] is not None else 0.0
                g0 = float(self.straight(inside.min()))
                later = self.aon[(self.aon > g0 + prev - 0.03) & (self.aon < g0 + prev + 3.0)]
                seg.append(float(later[0]) - g0 if len(later) else coarse)
            else:
                seg.append(coarse)
        base = seg[0] if seg[0] is not None else 0.0
        self.base = base
        self.steps, prev = [], base
        for v in seg[1:]:
            v = prev if v is None else v
            self.steps.append(v - prev)
            prev = v
        self.cum = np.concatenate([[0.0], np.cumsum(self.steps)])

    def nearest(self, g, win):
        g = np.asarray(g, float)
        if not len(g) or len(self.aon) < 2:
            return np.zeros(len(g), bool), g
        k = np.clip(np.searchsorted(self.aon, g), 1, len(self.aon) - 1)
        near = np.where(np.abs(self.aon[k - 1] - g) < np.abs(self.aon[k] - g), self.aon[k - 1], self.aon[k])
        return np.abs(near - g) < win, near

    def straight(self, s):
        return self.off + self.scale * np.asarray(s, float)

    def __call__(self, s):
        s = np.asarray(s, float)
        return self.straight(s) + self.cum[np.searchsorted(self.breaks, s, side='right')]

    def report(self, bar_at, label, seg=15.0):
        fmt = lambda t: (lambda r: f'{int(r // 60)}:{r % 60:04.1f}')(round(t, 1))
        print(f'\n{label}')
        print(f'   anchor: audio first sounds at {fmt(self.first_audio)}; audio = {self.off:+.3f} s + '
              f'{self.scale:.4f} x score time')
        if self.moved:
            print(f'   (moved {1000 * self.moved:+.0f} ms from where the audio first sounds, to agree with the '
                  f'pitch alignment of the opening)')
        for b, d in zip(self.breaks, self.steps):
            if float(b) in self.hand:
                print(f'   bar {bar_at(float(self(b)))} at {fmt(float(self(b)))}: anchored by hand, {1000 * d:+.0f} ms '
                      f'against the stretch before it (no fermata there)')
                continue
            if b >= self.so.max() - 1e-6:
                print(f'   fermata ending at {fmt(float(self.straight(b)))}: the last; nothing after it to re-anchor, '
                      f'and the last notes stay lit until the sound stops at {fmt(self.last_audio)}')
                continue
            print(f'   fermata ending at {fmt(float(self.straight(b)))} (bar {bar_at(float(self(b)))}): playback '
                  f'holds it {1000 * d:+.0f} ms beyond the written length; the lights after it follow')
            if d < -0.1:
                print(f'   <- a hold cannot be negative: the fit is wrong here; check the lights after bar '
                      f'{bar_at(float(self(b)))} by eye')
        # the check: the pitch alignment against the lights, per stretch. Aligned around the lights
        # themselves, not around the straight line: the alignment only looks +-3 s either side, and
        # after a few long holds the lights can be further than that from the straight line (a TTBB
        # with piano: 3.5 s by bar 52), where it locks on to the wrong bar of a repeated figure
        err = dtw_offset(self.A, chroma_score(self.notes, self, len(self.A)), band=int(3.0 / HOP_C))
        t = np.arange(len(err)) * HOP_C
        rows = []
        for a in np.arange(self.lo, self.hi, seg):
            sel = (t >= a) & (t < min(a + seg, self.hi))
            if sel.sum() > 20:
                rows.append((a, float(np.median(err[sel]))))
        g = self(self.so)
        ok, near = self.nearest(g, 0.1)
        r = (near - g)[ok]
        print(f'   check against the pitch alignment, per {seg:.0f} s (to its {1000 * HOP_C:.0f} ms step): ' +
              '  '.join(f'{fmt(a)} {1000 * m:+.0f}' for a, m in rows))
        bad = [(a, m) for a, m in rows if abs(m) >= 0.1]
        for a, m in bad:
            print(f'   <- the lights are {1000 * abs(m):.0f} ms {"ahead of" if m > 0 else "behind"} the audio around '
                  f'{fmt(a)} (bar {bar_at(a)}), with no fermata to explain it')
        if not bad:
            print('   every stretch within 100 ms of the pitch alignment')
        if len(r):
            print(f'   onsets within 100 ms of a light: {len(r)} of {len(g)}; median {1000 * np.median(r):+.0f} ms '
                  f'(positive = the sound comes after the light)')


# ----------------------------------------------------------------------------- rendering

# note symbols typed in words ("Prayerfully (\u2669 = ca. 48)"): the text font has none and drew a box; SMuFL metronome
# glyphs from the music font (installed by install_smufl_font) instead, a dot after one as the metronome dot
MET = {'\u2669': '\uECA5', '\u266A': '\uECA7', '\U0001D15D': '\uECA2', '\U0001D15E': '\uECA3',
       '\U0001D15F': '\uECA5', '\U0001D160': '\uECA7', '\U0001D161': '\uECA9'}


def met_glyphs(root):
    """In the MEI's tempo marks and directions, put each note symbol in a <rend glyph.auth="smufl"> as its SMuFL
    glyph (a "." right after it as the metronome dot). Returns how many."""
    M = '{http://www.music-encoding.org/ns/mei}'
    pat = re.compile('([' + ''.join(MET) + '])(\\.?)')
    n = 0

    def pieces(txt):
        out, at = [], 0
        for mt in pat.finditer(txt):
            out.append(txt[at:mt.start()])
            out.append(MET[mt.group(1)] + ('\uECB7' if mt.group(2) else ''))
            at = mt.end()
        out.append(txt[at:])
        return out            # text, glyph, text, glyph, ..., text

    def rend(g):
        r = etree.Element(M + 'rend', {'glyph.auth': 'smufl'})     # Verovio draws it in the music font
        r.text = g
        return r
    for top in list(root.iter(M + 'tempo')) + list(root.iter(M + 'dir')):
        for el in [top] + list(top.iter()):
            if el is not top and el.tag not in (M + 'rend', M + 'lb'):
                continue
            # the element's own text, then each child's tail
            if el.text and pat.search(el.text):
                ps = pieces(el.text)
                el.text = ps[0]
                for j in range(1, len(ps), 2):
                    r = rend(ps[j])
                    r.tail = ps[j + 1]
                    el.insert((j - 1) // 2, r)
                    n += 1
            for ch in list(el):
                if ch.tail and pat.search(ch.tail):
                    ps = pieces(ch.tail)
                    ch.tail = ps[0]
                    at = list(el).index(ch) + 1
                    for j in range(1, len(ps), 2):
                        r = rend(ps[j])
                        r.tail = ps[j + 1]
                        el.insert(at, r)
                        at += 1
                        n += 1
    return n


class Pinned:
    """A Timing with pins: measured (score seconds in played order, audio seconds) moments. Between two pins the
    map is a straight line, so the moments between fall in proportion; before the first pin and after the last,
    the fit (holds and anchors included) shifted to meet them. Every pass of a repeat is its own stretch of played
    order, so each is pinned on its own (SKILL.md Step 10, "Every pass of a repeat is timed on its own"). Everything else (the audio, the report) is the fit's."""

    def __init__(self, base, pins):
        object.__setattr__(self, 'base', base)
        object.__setattr__(self, 'ps', np.array([p[0] for p in pins], float))
        object.__setattr__(self, 'pa', np.array([p[1] for p in pins], float))
        object.__setattr__(self, 'labels', [p[2] for p in pins])

    def __getattr__(self, k):
        return getattr(self.base, k)

    def __setattr__(self, k, v):
        setattr(self.base, k, v)

    def __call__(self, s):
        s = np.asarray(s, float)
        b = self.base(s)
        lo = b + (self.pa[0] - float(self.base(self.ps[0])))
        hi = b + (self.pa[-1] - float(self.base(self.ps[-1])))
        return np.where(s < self.ps[0], lo, np.where(s > self.ps[-1], hi, np.interp(s, self.ps, self.pa)))

    def report(self, bar_at, label, seg=15.0):
        # the fit's report, run on the pinned map: its checks against the pitch alignment and the onsets then
        # measure the lights as drawn, not the fit the pins override
        type(self.base).report(self, bar_at, label, seg)
        d = self.pa - np.asarray(self.base(self.ps), float)
        k = int(np.argmax(np.abs(d)))
        print(f'   pinned: {len(self.ps)} moments from {self.pa[0]:.2f} s to {self.pa[-1]:.2f} s override the fit there '
              f'(largest difference from it {1000 * d[k]:+.0f} ms, at {self.labels[k]}); between pins the lights '
              f'move in proportion')


def load_score_all(path):
    """stem_vs_score.load_score, with the tempo marks of every part: a mark written on a lower part only (a soloist's
    staff, the descants above it resting) was not read, and a piece timed at 120 ran 64 s instead of 139 s. Where
    two parts mark one moment, the first part's mark stands. A file whose marks are all on its first part reads as
    before."""
    import xml.etree.ElementTree as ET_
    phr, bars, tempos = load_score(path)
    root = ET_.parse(path).getroot()
    marks = []                                    # (part index, time, bpm)
    for pi, part in enumerate(root.findall('part')):
        div, pos = 1, 0.0
        for m in part.findall('measure'):
            t, mx = pos, pos
            for e in m:
                if e.tag == 'attributes' and e.find('divisions') is not None:
                    div = int(e.findtext('divisions'))
                elif e.tag in ('direction', 'sound'):
                    sd = e if e.tag == 'sound' else e.find('sound')
                    if sd is not None and sd.get('tempo'):
                        off = e.findtext('offset')
                        marks.append((pi, t + (int(off) / div if off else 0.0), float(sd.get('tempo'))))
                elif e.tag == 'backup':
                    t -= int(e.findtext('duration')) / div
                elif e.tag == 'forward':
                    t += int(e.findtext('duration')) / div
                elif e.tag == 'note' and e.find('grace') is None and e.find('chord') is None:
                    t += int(e.findtext('duration') or 0) / div
                mx = max(mx, t)
            pos = mx
    first = {round(b, 6) for pi, b, _ in marks if pi == 0}
    extra = {}
    for pi, b, v in marks:
        if pi and round(b, 6) not in first:
            extra.setdefault(round(b, 6), (b, v))
    if not extra:
        return phr, bars, tempos
    # load_score's own list without the default it put at the start, then the other parts' marks, then that rule
    own = tempos[1:] if 0.0 not in first and tempos and tempos[0][0] == 0.0 else tempos
    out = sorted(own + list(extra.values()), key=lambda bt: bt[0])
    if out[0][0] > 0.0:
        out.insert(0, (0.0, out[0][1]))
    return phr, bars, out


def no_chord_harms(disp, mei_root):
    """A chord symbol of kind "none" (N.C.) comes through Verovio as its root alone ("C"): write its own text into
    the MEI <harm> at the same bar, staff and beat. Returns (how many, those with no <harm> found there)."""
    M = '{http://www.music-encoding.org/ns/mei}'
    want, base = {}, 0
    for part in disp.findall('part'):
        nst, div, bt = 1, 1, 4
        for m in part.findall('measure'):
            t = 0
            for e in m:
                if e.tag == 'attributes':
                    if e.find('divisions') is not None:
                        div = int(e.findtext('divisions'))
                    if e.find('staves') is not None:
                        nst = int(e.findtext('staves'))
                    if e.find('time/beat-type') is not None:
                        bt = int(e.findtext('time/beat-type'))
                elif e.tag in ('backup', 'forward'):
                    t += int(e.findtext('duration')) * (1 if e.tag == 'forward' else -1)
                elif e.tag == 'note' and e.find('chord') is None and e.find('grace') is None:
                    t += int(e.findtext('duration') or 0)
                elif e.tag == 'harmony' and (e.findtext('kind') or '').strip() == 'none':
                    q = (t + int(e.findtext('offset') or 0)) / div
                    key = (m.get('number'), base + int(e.findtext('staff') or 1), round(q * bt / 4 + 1, 2))
                    want[key] = (e.find('kind').get('text') or 'N.C.')
        base += nst
    done = set()
    for ms in mei_root.iter(M + 'measure'):
        for h in ms.iter(M + 'harm'):
            try:
                key = (ms.get('n'), int((h.get('staff') or '1').split()[0]), round(float(h.get('tstamp') or 1), 2))
            except ValueError:
                continue
            if key in want:
                for ch in list(h):
                    h.remove(ch)
                h.text = want[key]
                done.add(key)
    return len(done), [f'bar {k[0]}' for k in want if k not in done]


def install_smufl_font():
    """cairosvg ignores @font-face, so Verovio's text glyphs (the note in a metronome mark,
    chord-symbol accidentals) print as boxes unless Leipzig is installed for fontconfig
    (SKILL.md 8.4). Needs fonttools and brotli; without them the boxes stay."""
    import verovio, base64
    # fontconfig reads ~/.fonts; cairo on a Mac finds fonts through the system, in ~/Library/Fonts
    dest = os.path.expanduser('~/Library/Fonts/Leipzig.ttf' if sys.platform == 'darwin' else '~/.fonts/Leipzig.ttf')
    if os.path.exists(dest):
        return
    try:
        from fontTools.ttLib import TTFont
        css = open(os.path.join(os.path.dirname(verovio.__file__), 'data', 'Leipzig.css')).read()
        f = TTFont(io.BytesIO(base64.b64decode(re.search(r'base64,([A-Za-z0-9+/=]+)', css).group(1))))
        f.flavor = None
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        f.save(dest)
        subprocess.run(['fc-cache', '-f'], check=False, capture_output=True)
    except Exception as e:                                   # a box in a tempo mark is not fatal
        print(f'note: could not install the Leipzig font ({e}); metronome marks may show a box')


_ADV = {}


def _font_advances(ctx):
    """The (cmap, hmtx, unitsPerEm) of the font file cairo's current toy face stands for, found by fc-match;
    None when fc-match answers with another family (a fallback), so cairo's own figures are kept."""
    ff = ctx.get_font_face()
    try:
        key = (ff.get_family(), ff.get_slant(), ff.get_weight())
    except Exception:                                           # not a toy face
        return None
    if key not in _ADV:
        _ADV[key] = None
        try:
            from fontTools.ttLib import TTFont
            pat = f"{key[0]}:{'italic' if key[1] else 'roman'}:{'bold' if key[2] else 'regular'}"
            fam, path, idx = subprocess.run(['fc-match', '-f', '%{family}|%{file}|%{index}', pat],
                                            capture_output=True, text=True).stdout.split('|')
            if key[0].lower() in [f.strip().lower() for f in fam.split(',')]:
                f = TTFont(path, fontNumber=int(idx or 0), lazy=True)
                _ADV[key] = (f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm)
        except Exception:
            pass
    return _ADV[key]


def _fix_text_advances():
    """cairosvg sets text a letter at a time, moving on by cairo's x_advance. Homebrew cairo 1.18 on a Mac
    (Quartz fonts) reports a glyph's ink width there whenever the ink sticks out past the advance: Times Italic
    f came out 0.572 em instead of 0.278, so "al fine" printed "al f ine" (17 Dec 2026; also italic j d p x y,
    many italic capitals, roman f a little). Take each letter's advance from the font file instead, and correct a
    whole string's width the same way, since centred text (lyrics, tempo words) is centred on it."""
    import cairocffi
    if getattr(cairocffi.Context, '_advances_fixed', False):
        return
    orig = cairocffi.Context.text_extents

    def text_extents(self, text):
        e = orig(self, text)
        fa = _font_advances(self) if text else None
        if not fa:
            return e
        cmap, hmtx, u = fa
        size = self.get_font_matrix()[0]
        over = []
        for ch in text:
            g = cmap.get(ord(ch))
            if g is None:
                return e
            over.append(orig(self, ch)[4] - hmtx[g][0] / u * size)
        # the last letter's excess moves only the pen, not the ink
        return (e[0], e[1], e[2] - sum(over[:-1]), e[3], e[4] - sum(over), e[5])

    cairocffi.Context.text_extents = text_extents
    cairocffi.Context._advances_fixed = True


def render_png(svg_bytes, W, H):
    import cairosvg
    from PIL import Image
    _fix_text_advances()
    png = cairosvg.svg2png(bytestring=svg_bytes, output_width=W, output_height=H, background_color='white')
    return np.asarray(Image.open(io.BytesIO(png)).convert('RGB'))


_LYRIC_FONT = []


def _lyric_width(text, size):
    """The printed width of a syllable, in the SVG's units: measured in the serif font cairo
    draws Verovio's "Times, serif" with, or estimated when that cannot be found."""
    if not _LYRIC_FONT:
        try:
            from PIL import ImageFont
            path = subprocess.run(['fc-match', '-f', '%{file}', 'Times'], capture_output=True,
                                  text=True).stdout.strip()
            _LYRIC_FONT.append(ImageFont.truetype(path, 400) if path else None)
        except Exception:
            _LYRIC_FONT.append(None)
    f = _LYRIC_FONT[0]
    if f is None:
        return sum(size * (0.30 if c in "ijltfr.,'’ " else 0.56) for c in text)
    return f.getlength(text) * size / 400


def nudge_syllables(syls, ns):
    """Verovio spaces a line's syllables apart only within one layer, so where the words on one
    line come from two voices (the upper part's chord, then the lower part's own note) the next
    bar's first syllable can print over the last one. Move each such syllable right until it
    clears its neighbour by a space's width, as an engraver would, and shorten its line to match."""
    rows = {}
    for g in syls:
        if 'spanning' in (g.get('class') or ''):
            continue
        t = g.find(ns + 'text')
        inner = [x for x in g.iter(ns + 'tspan') if x.get('font-size')]
        if t is None or not inner or t.get('x') is None:
            continue
        txt = ''.join(t.itertext()).strip()
        if not txt:
            continue
        size = float(inner[-1].get('font-size').rstrip('px'))
        rows.setdefault(t.get('y'), []).append([float(t.get('x')), txt, size, g, t])
    moved = 0
    for row in rows.values():
        row.sort(key=lambda r: r[0])
        for prev, cur in zip(row, row[1:]):
            need = prev[0] + _lyric_width(prev[1], prev[2]) + 0.15 * prev[2]
            if cur[0] < need:
                dx = need - cur[0]
                cur[0] = need
                cur[4].set('x', f'{need:.0f}')
                for r_ in cur[3].findall(ns + 'rect'):          # its own line or hyphen moves with it
                    x0, w0 = float(r_.get('x')), float(r_.get('width'))
                    r_.set('x', f'{x0 + dx:.0f}')
                    if w0 - dx > 0.5 * cur[2]:            # a line ends where it did; a hyphen keeps its length
                        r_.set('width', f'{w0 - dx:.0f}')
                moved += 1
    return moved


def chord_ink_to_notes(root, owners, views):
    """Verovio draws a chord's dots and stem beside its notes, not in them; the lights are per note, so two notes of one
    part on a stem lit without their dots and stem. Each dot moves into the
    note it belongs to, as on a single note (so a --lane video greys the other note's dot), and the stem into the first
    note this view's part sings (with every part shown, only a stem that is one part's own).
    Returns [(note id, x, y)]: the centre of every dot of a sung note, single notes' too, for Page.raster's check."""
    ns = '{http://www.w3.org/2000/svg}'
    cls = lambda e: (e.get('class') or '').split()
    for ch in [g for g in root.iter(ns + 'g') if 'chord' in cls(g)]:
        at = []
        for g in ch:
            u = next((u for h in g if 'notehead' in cls(h) for u in h.iter(ns + 'use') if u.get('transform')), None) \
                if 'note' in cls(g) else None
            if u is not None:
                at.append((float(re.findall(r'-?[\d.]+', u.get('transform'))[1]), g))
        if not any(g.get('id') in owners for _, g in at):
            continue                           # nobody's light: piano
        at.sort(key=lambda v: v[0])
        for d in [g for g in ch if 'dots' in cls(g)]:
            dots = d.findall(ns + 'ellipse')
            rows = sorted({float(e.get('cy')) for e in dots})
            for e in dots:
                y = float(e.get('cy'))
                # one row of dots per note: in order (a line note's dot sits in the space above); else the nearest note
                g = at[rows.index(y)][1] if len(rows) == len(at) else min(at, key=lambda v: abs(v[0] - y))[1]
                own = next((h for h in g if 'dots' in cls(h)), None)
                if own is None:
                    own = etree.SubElement(g, ns + 'g', {'class': 'dots'})
                own.append(e)
            if not len(d):
                ch.remove(d)
        mine = [g for _, g in at if any(v != 'all' and v in owners.get(g.get('id'), ()) for v in views)] \
            or [g for _, g in at if owners.get(g.get('id'))]
        # every part shown: a stem two parts share is neither's, and stays black
        if 'all' in views and len({frozenset(owners.get(g.get('id'), ())) for _, g in at}) > 1:
            mine = []
        if mine:
            for st in [g for g in ch if 'stem' in cls(g)]:
                mine[0].insert(0, st)
    return [(g.get('id'), float(e.get('cx')), float(e.get('cy'))) for g in root.iter(ns + 'g')
            if 'note' in cls(g) and g.get('id') in owners for d in g if 'dots' in cls(d) for e in d.findall(ns + 'ellipse')]


def dots_report(pages):
    """One line: every dot of a sung note on the screens drawn lights with its note (its centre is in the note's lit pixels)."""
    got = [p.dots_lit for p in pages if p.ready]
    n, bad = sum(g[0] for g in got), [b for g in got for b in g[1]]
    if n:
        print(f'   check, dots: {n} dot(s) of sung notes on the screens drawn, ' +
              ('each lights with its note' if not bad else f'{len(bad)} NOT lit with their note: ' + ', '.join(bad[:12])))


class Page:
    """One rendered page: base images per view, and every lightable element's pixels."""

    def __init__(self, svg, W, H, owners, syl_holder, colours, views, names, label_px, times, bar_end, ctrl):
        self.W, self.H, self.names, self.label_px = W, H, names, label_px
        root = etree.fromstring(svg.encode())
        ns = '{http://www.w3.org/2000/svg}'
        self.dots = chord_ink_to_notes(root, owners, views)
        self.root = root
        cls = lambda e: (e.get('class') or '').split()
        # SVG drawing units -> pixels, for noteheads placed straight from the SVG
        inner = root.find(ns + 'svg')
        vb = [float(v) for v in inner.get('viewBox').split()]
        kx, ky = W / vb[2], H / vb[3]
        pm = next(g for g in inner.iter(ns + 'g') if 'page-margin' in cls(g))
        mx, my = (float(v) for v in re.findall(r'-?[\d.]+', pm.get('transform'))[:2])
        notes, syls, rests = [], [], []
        self.ctrl, self.ctrl_g = ctrl, []
        self.kxy, self.mxy = (kx, ky), (mx, my)
        for g in root.iter(ns + 'g'):
            c = cls(g)
            if 'note' in c and g.get('id') in owners:
                notes.append(g)
            elif ('rest' in c or 'mRest' in c) and g.get('id') in owners:
                rests.append(g)
            elif 'syl' in c:
                syls.append(g)
            elif {'tie', 'slur', 'fermata', 'dir', 'dynam', 'hairpin'} & set(c) or (
                    g.get('id') in ctrl and not {'note', 'rest', 'mRest', 'chord', 'syl', 'measure', 'staff', 'layer'} & set(c)):
                # a tie or slur carried over a system break is drawn again at the next system's
                # start with no id, naming the original in a class "id-<its id>"
                cid = g.get('id') or next((x[3:] for x in c if x.startswith('id-')), None)
                if cid in ctrl:
                    self.ctrl_g.append((cid, g))
        # elements: (kind, key, g); heads get their own entry for the halo
        self.elems = []
        self.heads = {}
        space = 180.0                     # a staff space in drawing units (Verovio's unit 9, x10)
        self.space_px = space * ky
        widths = {'E0A0': 2.0, 'E0A2': 1.69, 'E0A3': 1.18, 'E0A4': 1.18}
        for g in notes:
            head = next((h for h in g if 'notehead' in cls(h)), None)
            self.elems.append(('body', g.get('id'), g))
            if head is not None:
                self.elems.append(('head', g.get('id'), head))
                use = head.find(ns + 'use')
                if use is not None and use.get('transform'):
                    tx, ty = (float(v) for v in re.findall(r'-?[\d.]+', use.get('transform'))[:2])
                    href = use.get('{http://www.w3.org/1999/xlink}href') or ''
                    sc = float((re.findall(r'scale\(([\d.]+)', use.get('transform')) or ['0.72'])[0]) / 0.72
                    w = widths.get(href[1:5], 1.18) * space * sc
                    self.heads[g.get('id')] = ((tx + mx + w / 2) * kx, (ty + my) * ky,
                                               w / 2 * kx, space * sc / 2 * ky)
        for g in rests:
            self.elems.append(('rest', g.get('id'), g))
        for cid, g in self.ctrl_g:                     # a tie lights while either of its notes sounds
            if ctrl[cid][0] == 'tie':
                self.elems.append(('tie', f'{cid}#{len(self.elems)}', g))
        self.nudged = nudge_syllables(syls, ns)
        for s in syls:
            # an extender squeezed to a stub (the next note sits right under the word's end) would
            # read as a full stop after the word; a print has room for the line, this has not
            for r_ in s.findall(ns + 'rect'):
                if float(r_.get('width') or 0) < 0.6 * space:
                    s.remove(r_)
            if 'spanning' in cls(s):
                # an extender carried over a system break: Verovio draws the rest of the line at
                # the start of the next system, outside any note, naming its syllable only in a
                # class "id-<syllable's svg id>". It lights with that syllable, with a halo of its own
                ref = next((c[3:] for c in cls(s) if c.startswith('id-')), None)
                holder = _SYL_SVG.get(ref)
                if holder is not None:
                    self.elems.append(('sylx', f'{holder}#{len(self.elems)}', s))
                continue
            a = s.getparent()
            while a is not None and not ({'note', 'chord'} & set(cls(a))):
                a = a.getparent()
            if a is None:
                continue
            ids = [a.get('id')] if 'note' in cls(a) else [n.get('id') for n in a.iter(ns + 'g') if 'note' in cls(n)]
            vg = s.getparent()
            vn = next((c[2:] for c in cls(vg) if c.startswith('vn')), None) if vg is not None else None
            holder = next((k for i in ids for k in (f'{i}@{vn}', i) if k in _SYL_INDEX), None)
            if holder is None:
                continue
            self.elems.append(('syl', holder, s))
            lab_ = vg.getprevious() if vg is not None and '@' in holder else None
            if lab_ is not None and 'label' in cls(lab_):
                self.elems.append(('vnum', holder, lab_))
            _SYL_SVG[s.get('id')] = holder
        self.ids_on_page = {g.get('id') for g in root.iter(ns + 'g')
                            if {'note', 'rest', 'mRest'} & set(cls(g)) and g.get('id')}
        # score time -> x on each system, from every note and rest printed on it (any staff) and
        # its barlines: a rest's progress bar runs across what the other staves play meanwhile
        first_x = lambda e: next((float(re.findall(r'-?[\d.]+', u.get('transform'))[0])
                                  for u in e.iter(ns + 'use') if u.get('transform')), None)
        self.timemap, self.rest_bar = [], {}
        for si, sysg in enumerate(g for g in root.iter(ns + 'g') if 'system' in cls(g)):
            pts = []
            for m in (g for g in sysg.iter(ns + 'g') if 'measure' in cls(g)):
                mend = None
                for e in m.iter(ns + 'g'):
                    c, i = set(cls(e)), e.get('id')
                    if i not in bar_end or not ({'note', 'rest', 'mRest'} & c):
                        continue
                    mend = bar_end.get(i, mend)
                    if c & {'note', 'rest'} and i in times:
                        x = first_x(e)
                        if x is not None:
                            pts.append((times[i], (x + mx) * kx))
                # the bar's right barline: a bar opening with a repeat sign has its left one too
                bl = next((b for b in reversed(list(m)) if 'barLine' in cls(b)), None)
                d = bl.find(ns + 'path') if bl is not None else None
                if mend is not None and d is not None:
                    pts.append((mend, (float(re.findall(r'-?[\d.]+', d.get('d'))[0]) + mx) * kx))
            first = {}
            for t_, x_ in pts:                   # one x per time: the leftmost (a barline before
                first[round(t_, 4)] = min(x_, first.get(round(t_, 4), x_))   # the next bar's downbeat)
            ts = np.array(sorted(first)) if first else np.zeros(1)
            xs = np.maximum.accumulate(np.array([first[t_] for t_ in sorted(first)])) if first else np.zeros(1)
            self.timemap.append((ts, xs))
            # where each rest's bar goes: under its staff, or above it for the upper of two voices
            for st in (g for g in sysg.iter(ns + 'g') if 'staff' in cls(g)):
                ys = [float(v) for pth in st.findall(ns + 'path') for v in re.findall(r'-?[\d.]+', pth.get('d'))[1::2]]
                if not ys:
                    continue
                top, bot = (min(ys) + my) * ky, (max(ys) + my) * ky
                # a layer that draws nothing (the invisible note keeping a part's staff) is no voice
                layers = [l for l in st if 'layer' in cls(l) and any(e.get('id') in owners for e in l.iter(ns + 'g'))]
                for li, l in enumerate(layers):
                    for e in l.iter(ns + 'g'):
                        if e.get('id') in owners and {'rest', 'mRest'} & set(cls(e)):
                            above = len(layers) > 1 and li == 0
                            self.rest_bar[e.get('id')] = (si, above, top, bot)
        # noteheads drawn on the same spot are one lit note: its ink is whatever is drawn
        # inside the notehead, and it lights in every colour singing it
        spots = {}
        for nid, (cx, cy, rx, ry) in self.heads.items():
            spots.setdefault((round(cx), round(cy)), []).append(nid)
        self.alias = {}
        self.spots = [ids for ids in spots.values() if len(ids) > 1]
        for ids in self.spots:
            for i in ids:
                self.alias[i] = ids[0]
        self.args = (owners, syl_holder, colours, views)
        self.ready = False

    def raster(self):
        """Render the ownership planes and the base images (slow; done only for screens shown)."""
        if self.ready:
            return
        owners, syl_holder, colours, views = self.args
        W, H, root = self.W, self.H, self.root
        # ownership planes
        n = len(self.elems)
        K = max(1, int(math.ceil(math.log2(n + 2))))
        top = root
        def plane(group):
            """group None: every piece black (the ink). Otherwise every piece drawn in a colour that
            spells three bits of its index (red, green, blue = bits 3g, 3g+1, 3g+2): where pieces
            overlap the one on top wins, as on the screen, so no bits mix."""
            top.set('visibility', 'hidden')
            for j, (_, _, g) in enumerate(self.elems):
                g.set('visibility', 'visible')
                if group is None:
                    col = '#000000'
                else:
                    b = ((j + 1) >> (3 * group)) & 7
                    col = '#' + ''.join('00' if b >> c & 1 else 'ff' for c in range(3))
                g.set('fill', col)
                g.set('color', col)
            img = render_png(etree.tostring(root), W, H)
            for _, _, g in self.elems:
                for a in ('visibility', 'fill', 'color'):
                    g.attrib.pop(a, None)
            top.attrib.pop('visibility', None)
            return img
        # coverage per channel: cairosvg antialiases text with colour fringes, so a letter's edge
        # covers red, green and blue by different amounts
        au3 = 1.0 - plane(None).astype(np.float32) / 255.0
        au = au3.max(2)
        self.alpha_mean = au3.mean(2)
        owner = np.zeros(au.shape, np.int32)
        unsure = au <= 0.06
        cov = np.maximum(au3, 1e-6)
        for grp in range((K + 2) // 3):
            # a channel at 255 is a 0 bit; one darkened by the ink's own coverage is a 1 bit;
            # anything in between is an edge where two pieces blend: it belongs to neither
            r = (1.0 - plane(grp).astype(np.float32) / 255.0) / cov
            bits = r > 0.5
            unsure |= (((r > 0.25) & (r < 0.75)) | (au3 < 0.03) & (au[..., None] > 0.06)).any(2)
            for c in range(3):
                owner |= bits[..., c].astype(np.int32) << (3 * grp + c)
        owner[unsure] = 0
        owner[owner > n] = 0
        flat = owner.ravel()
        order = np.argsort(flat, kind='stable')
        sorted_ids = flat[order]
        bounds = np.searchsorted(sorted_ids, np.arange(n + 2))
        self.alpha = self.alpha_mean.ravel()      # how much ink, for blending a lit piece's colour
        self.free_ink = ((flat == 0) & (au.ravel() > 0.06)).reshape(H, W)   # lightable ink no piece claimed
        self.pix = [order[bounds[j + 1]:bounds[j + 2]] for j in range(n)]
        self.shared_ink = {}
        for ids in self.spots:
            cx, cy, rx, ry = self.heads[ids[0]]
            y0, y1 = int(max(0, cy - ry)), int(min(H - 1, cy + ry))
            x0, x1 = int(max(0, cx - rx)), int(min(W - 1, cx + rx))
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            inside = ((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2 <= 1.1
            cand = (yy[inside] * W + xx[inside]).ravel()
            self.shared_ink[ids[0]] = cand[self.alpha[cand] > 0.06]
        # base images per view
        self.base = {}
        for v in views:
            self.base[v] = self.render_base(v, owners, syl_holder, colours)

        for v in views:
            items = [(self.names[i], colours[i]) for i in sorted(colours)] if v == 'all' \
                else [(self.names[v], colours[v])]
            self.base[v] = label_band(self.base[v], items, self.label_px)
            if CREDIT:
                self.base[v] = credit.stamp(self.base[v], CREDIT, THEME['bg'], (.65,) * 3 if THEME['dark'] else (.35,) * 3)
        self.lights = Lights(self)
        (kx, ky), (mx, my) = self.kxy, self.mxy
        mine = [d for d in self.dots if any(owners.get(d[0]) if v == 'all' else v in owners.get(d[0], ()) for v in views)]
        lit = {}
        for i, _, _ in mine:
            g = self.lights.geom.get(self.lights.key('note', i))
            lit[i] = set(g[0].tolist()) if g is not None else set()
        self.dots_lit = (len(mine), [i for i, x, y in mine if int((y + my) * ky) * W + int((x + mx) * kx) not in lit[i]])
        self.ready = True

    def grey_leaks(self, view, img, owners):
        """Dark ink inside a staff that is grey in this part's own view (none of its notes or rests the part's), other
        than what is black by design there (staff lines, barlines, clefs, key and time signatures, bracket, labels,
        tempo and rehearsal marks):
        [(system, staff, pixels)]. Rebuilt from which part owns each note, not from the painting."""
        ns = '{http://www.w3.org/2000/svg}'
        cls = lambda e: (e.get('class') or '').split()
        kx, ky = self.kxy
        mx, my = self.mxy
        grey_staves = []
        for si, sy in enumerate(g for g in self.root.iter(ns + 'g') if 'system' in cls(g)):
            byn = {}
            for st in (g for g in sy.iter(ns + 'g') if 'staff' in cls(g)):
                ys = [float(v) for pth in st.findall(ns + 'path') for v in re.findall(r'M\s*[-\d.]+\s+([-\d.]+)', pth.get('d') or '')]
                xs = [float(v) for pth in st.findall(ns + 'path') for v in re.findall(r'[ML]\s*([-\d.]+)', pth.get('d') or '')]
                own = any(view in owners.get(n.get('id'), ()) for n in st.iter(ns + 'g')
                          if {'note', 'rest', 'mRest'} & set(cls(n)) and n.get('id'))
                if ys and xs:
                    k = (round(min(ys)), round(max(ys)))
                    e = byn.setdefault(k, [min(xs), max(xs), False])
                    e[0], e[1], e[2] = min(e[0], min(xs)), max(e[1], max(xs)), e[2] or own
            for k, (x0, x1, own) in byn.items():
                if not own:
                    grey_staves.append((si, k, x0, x1))
        if not grey_staves:
            return []
        # what may be black there: the staff's own frame
        top = self.root
        saved = []
        for g in top.iter(ns + 'g'):
            saved.append((g, g.get('visibility')))
        top.set('visibility', 'hidden')
        for g in top.iter(ns + 'g'):
            c = cls(g)
            if {'staff', 'barLine', 'grpSym', 'label', 'labelAbbr', 'tempo', 'reh'} & set(c):   # tempo, marks: everyone's
                g.set('visibility', 'visible')
            if {'layer', 'syl', 'verse', 'ledgerLines'} & set(c):
                g.set('visibility', 'hidden')
            if 'system' in c:                      # the line joining the staves at the system's left
                for pth in g.findall(ns + 'path'):
                    saved.append((pth, pth.get('visibility')))
                    pth.set('visibility', 'visible')
        frame = render_png(etree.tostring(top), self.W, self.H)
        for g, v in saved:
            if v is None:
                g.attrib.pop('visibility', None)
            else:
                g.set('visibility', v)
        top.attrib.pop('visibility', None)
        allowed = frame.min(2) < 200
        from scipy.ndimage import binary_dilation
        allowed = binary_dilation(allowed, iterations=2)
        bg, ink = THEME['bg'].astype(float), THEME['ink'].astype(float)
        a = np.abs(img.astype(float) - bg).max(2) / max(1.0, np.abs(ink - bg).max())
        dark = (a > 0.75) & ~allowed
        out = []
        sp = 180.0 * ky
        for si, (ya, yb), x0, x1 in grey_staves:
            # the staff itself and half a space round it: words hanging below the staff above (a part's own, black)
            # stay outside
            r0, r1 = int((ya + my) * ky - 0.6 * sp), int((yb + my) * ky + 0.6 * sp)
            c0, c1 = int((x0 + mx) * kx), int((x1 + mx) * kx)
            n = int(dark[max(0, r0):r1, max(0, c0):c1].sum())
            if n > 25:
                out.append((si + 1, round((ya + my) * ky), n))
        return out

    def render_base(self, view, owners, syl_holder, colours):
        ns = '{http://www.w3.org/2000/svg}'
        cls = lambda e: (e.get('class') or '').split()
        touched = []
        def paint(g, col):
            g.set('fill', col)
            g.set('color', col)
            touched.append(g)
        if view != 'all':
            for g in self.root.iter(ns + 'g'):
                c = cls(g)
                if 'layer' in c:
                    paint(g, THEME['grey'])
            for g in self.root.iter(ns + 'g'):
                c = cls(g)
                # a tuplet's bracket and number sit in its own group, outside any note: black with its notes too
                if 'chord' in c or 'beam' in c or 'tuplet' in c:
                    ids = [n.get('id') for n in g.iter(ns + 'g') if 'note' in cls(n)]
                    paint(g, '#000000' if any(view in owners.get(i, ()) for i in ids) else THEME['grey'])
                elif ({'note', 'rest', 'mRest'} & set(c)) and g.get('id'):
                    paint(g, '#000000' if view in owners.get(g.get('id'), ()) else THEME['grey'])
            for cid, g in self.ctrl_g:
                paint(g, '#000000' if view in self.ctrl[cid][3] else THEME['grey'])
            for st in self.root.iter(ns + 'g'):           # ledger lines go with their staff's notes
                if 'staff' in cls(st):
                    own = any(view in owners.get(n.get('id'), ()) for n in st.iter(ns + 'g')
                              if {'note', 'rest', 'mRest'} & set(cls(n)) and n.get('id'))
                    for lg in st.iter(ns + 'g'):
                        if 'ledgerLines' in cls(lg):
                            paint(lg, '#000000' if own else THEME['grey'])
            for kind, key, g in self.elems:
                if kind in ('syl', 'sylx'):
                    k0 = key.split('#')[0]
                    paint(g, '#000000' if (view, k0) in syl_readers(syl_holder, k0) else THEME['grey'])
            # check, tuplet marks: a tuplet's bracket and number take the colour of its notes (black where any is this
            # part's), read back as the colour each one inherits on the painted page
            def inherited(e):
                while e is not None:
                    if e.get('color'):
                        return e.get('color')
                    e = e.getparent()
                return '#000000'
            n_t = bad_t = 0
            for g in self.root.iter(ns + 'g'):
                if {'tupletBracket', 'tupletNum'} & set(cls(g)):
                    tg = g.getparent()
                    while tg is not None and 'tuplet' not in cls(tg):
                        tg = tg.getparent()
                    ids = [x.get('id') for x in (tg.iter(ns + 'g') if tg is not None else ()) if 'note' in cls(x)]
                    want = '#000000' if any(view in owners.get(i, ()) for i in ids) else THEME['grey']
                    n_t += 1
                    bad_t += inherited(g) != want
            if n_t:
                print(f'   check, tuplet marks ({self.names[view]}): {n_t} bracket(s)/number(s) on this screen, '
                      + (f'{bad_t} NOT in the colour of their notes' if bad_t else 'each in the colour of its notes'))
        img = render_png(etree.tostring(self.root), self.W, self.H).copy()
        # the engraving is black, grey and white: drop cairosvg's coloured subpixel text fringes,
        # which a lit syllable's unclaimed edge pixels would otherwise show as blue and orange
        img[:] = img.mean(2, keepdims=True).astype(np.uint8)
        if THEME['dark']:                 # engraved black on white; ink becomes light on dark
            a = 1.0 - img.min(2, keepdims=True).astype(np.float32) / 255.0
            img = (THEME['bg'] + (THEME['ink'] - THEME['bg']) * a).astype(np.uint8)
        for g in touched:
            g.attrib.pop('fill', None)
            g.attrib.pop('color', None)
        return img


_SYL_INDEX = {}
_SYL_SVG = {}          # a syllable's svg id -> the note holding it, for extenders over a system break


class Passes:
    """Which of several stacked lyric lines each pass sings (--passes FILE.json):
      "jumps": 4                      how many times the D.C./D.S. is taken before the Fine
      "lines": [{"bars": ["1", "16"], "parts": ["I", "III"], "lines": {"1": 1, "2-5": 2}}, ...]
                                      on those passes of those bars these parts sing that lyric line (default: line 1)
      "spoken": [{"pass": 3, "from": ["24", 2.5], "to": ["32", 3], "words_to": ["31", 1], "part": "II", "line": 3}]
                                      nobody sings there on that pass: no note or rest lights in any part, and only that
                                      part's words of that line light, in every view
    A syllable in brackets ("(sim.)", "(spoken*)") is an instruction: never lit. Lines not being sung are grey."""

    def __init__(self, path, parts, names, starts, blen):
        P = json.load(open(path))
        nums = [m.get('number') for m in parts[0].findall('measure')]
        self.jumps, self.names = int(P.get('jumps', 1)), names
        unknown = {p for r in P.get('lines', []) for p in r['parts']} | {r['part'] for r in P.get('spoken', [])}
        if unknown - set(names):
            sys.exit(f'--passes: no part {sorted(unknown - set(names))}; parts are {names}')
        self.rules = []
        for r in P.get('lines', []):
            ks = {}
            for k, ln in r['lines'].items():
                a_, _, b_ = k.partition('-')
                for x in range(int(a_), int(b_ or a_) + 1):
                    ks[x] = int(ln)
            self.rules.append((nums.index(r['bars'][0]), nums.index(r['bars'][1]), {names.index(p) for p in r['parts']}, ks))
        at = lambda w: starts[nums.index(str(w[0]))] + Fr(w[1]).limit_denominator(96)
        self.spoken = [(int(r['pass']), at(r['from']), at(r['to']), at(r.get('words_to', r['to'])), names.index(r['part']),
                        int(r['line'])) for r in P.get('spoken', [])]

    def talk(self, k, q):
        """the spoken stretch written quarter q is in on pass k (1, 2, ...), or None"""
        return next((s for s in self.spoken if s[0] == k and s[1] <= q < s[2]), None)

    def line(self, part, mi, k, q=None):
        """the lyric line this part sings in bar mi on pass k (None: it is silent there)"""
        s = self.talk(k, q) if q is not None else None
        if s:
            return s[5] if part == s[4] and q < s[3] else None
        for a_, b_, ps, ks in self.rules:
            if a_ <= mi <= b_ and part in ps:
                return ks.get(k)
        return 1


def verse_lyrics(note):
    """{lyric line: (text, is an instruction in brackets)} of one note"""
    out = {}
    for l in note.findall('lyric'):
        t = ''.join(x.text or '' for x in l.findall('text')).strip()
        if t and l.get('print-object') != 'no':
            out[int(re.sub(r'\D', '', l.get('number') or '1') or 1)] = (t, t.startswith('('))
    return out


def verse_windows(notes):
    """syllable_windows line by line: {(note id, line): [q0, q1]}; instructions in brackets end nothing and light nothing"""
    seq = [n for n in notes if not n['chord'] and not n['grace'] and n['voice'] == '1']
    out, cur = {}, {}
    for n in seq:
        if n['rest']:
            cur = {}
            continue
        ls = verse_lyrics(n['el'])
        for ln, (_, instr) in ls.items():
            cur.pop(ln, None)
            if not instr:
                cur[ln] = (n['id'], ln)
                out[cur[ln]] = [n['on'], n['on']]
        for key in cur.values():
            out[key][1] = n['on'] + n['dur']
    return out


def verse_extenders(notes_by_part, sung, names):
    """the melisma lines of every lyric line, as fix_extenders expects them: ("note id@line", last note's id, label). A
    syllable the word goes on from has a hyphen, no line."""
    out = []
    for i in sorted(sung):
        ns = [n for n in notes_by_part[i] if not n['chord'] and not n['grace'] and n['voice'] == '1']
        src = [dict(on=n['on'], dur=n['dur'], rest=n['rest'], lyrics=set(verse_lyrics(n['el']))) for n in ns]
        for k, n in enumerate(ns):
            for l in n['el'].findall('lyric'):
                e = l.find('extend')
                if e is None or e.get('type') == 'stop' or l.findtext('syllabic') in ('begin', 'middle') or not (l.findtext('text') or '').strip():
                    continue
                num = int(re.sub(r'\D', '', l.get('number') or '1') or 1)
                end, last = _melisma_end(src, k, num, True)
                if end > n['on'] + n['dur']:
                    out.append((f"{n['id']}@{num}", ns[last]['id'], f'{names[i]} bar {n["mi"] + 1} line {num} "{l.findtext("text")}"'))
    return out


def _verse_syl(ng, key):
    """the syllable group of a note's group: for "id@n" the one on lyric line n, else the first"""
    S_ = '{http://www.w3.org/2000/svg}'
    num = key.partition('@')[2]
    return next((g for g in ng.iter(S_ + 'g') if g.get('class') == 'syl' and
                 (not num or 'vn' + num in (g.getparent().get('class') or '').split())), None)


def draw_scoops(svgs, scoops, brackets):
    """Scoops (Verovio draws none): a short curve rising from the lower left into the notehead, inside the note's own
    group so it lights and greys with it. brackets: ids of notes whose fermata is printed in brackets ("last time").
    Returns (pages, scoops drawn, fermatas bracketed)."""
    S_ = '{http://www.w3.org/2000/svg}'
    out, n, nb, sp = [], 0, 0, 180.0
    for sv_ in svgs:
        root = etree.fromstring(sv_.encode())
        bars_x = [float(v) for b in root.iter(S_ + 'g') if b.get('class') == 'barLine'
                  for pth in b.iter(S_ + 'path') for v in re.findall(r'M\s*([-\d.]+)', pth.get('d') or '')]
        for g in root.iter(S_ + 'g'):
            if g.get('class') == 'note' and g.get('id') in scoops:
                head = next((h for h in g if h.get('class') == 'notehead'), None)
                use = head.find(S_ + 'use') if head is not None else None
                if use is None:
                    continue
                x, y = (float(v) for v in re.findall(r'-?[\d.]+', use.get('transform'))[:2])
                bx = max([v for v in bars_x if v < x], default=-1e9)        # never across the barline before the note
                wd = min(1.0, max(0.5, (x - bx - 0.2 * sp) / (1.15 * sp)))
                X, Y = lambda v: f'{x + v * (wd if v < 0 else 1) * sp:.0f}', lambda v: f'{y + v * sp:.0f}'
                etree.SubElement(g, S_ + 'path', d=(
                    f'M{X(-1.15)} {Y(1.95)} C{X(-.45)} {Y(1.95)} {X(.05)} {Y(1.5)} {X(.3)} {Y(.62)} '
                    f'C{X(-.05)} {Y(1.35)} {X(-.5)} {Y(1.68)} {X(-1.15)} {Y(1.75)} Z'), stroke='none')
                n += 1
            if g.get('class') == 'fermata' and g.get('id') in brackets:
                use = g.find(S_ + 'use')
                if use is None:
                    continue
                x, y = (float(v) for v in re.findall(r'-?[\d.]+', use.get('transform'))[:2])
                w = _glyph_right(root).get((use.get('{http://www.w3.org/1999/xlink}href') or '').lstrip('#'), 0) * 0.72
                for side, x0 in ((-1, x - 0.35 * sp), (1, x + w + 0.35 * sp)):
                    a_, b_ = y - 1.35 * sp, y + 0.35 * sp
                    etree.SubElement(g, S_ + 'path', stroke='none', d=(
                        f'M{x0:.0f} {a_:.0f} Q{x0 + side * 0.75 * sp:.0f} {(a_ + b_) / 2:.0f} {x0:.0f} {b_:.0f} '
                        f'Q{x0 + side * 0.5 * sp:.0f} {(a_ + b_) / 2:.0f} {x0:.0f} {a_:.0f} Z'))
                nb += 1
        out.append(etree.tostring(root).decode())
    return out, n, nb


def index_syl_holder(syl_holder):
    _SYL_INDEX.clear()
    for (part, nid), holder in syl_holder.items():
        _SYL_INDEX.setdefault(holder, []).append((part, nid))


def syl_readers(syl_holder, holder):
    return {(p, holder) for p, _ in _SYL_INDEX.get(holder, [])}


class Lights:
    """Precomputed pixels and halos for each element, per colour."""

    def __init__(self, page):
        self.page, self.tint = page, THEME['tint']
        self.cache = {}
        W = page.W
        self.groups = {}                      # (kind, key) -> indices of elems
        for j, (kind, key, _) in enumerate(page.elems):
            k2 = self.key(kind, key)
            self.groups.setdefault(k2, []).append(j)
        self.geom, self.whole = {}, {}         # whole: every pixel of a word or verse number, for greying it
        for gk, js in self.groups.items():
            pix = np.concatenate([page.pix[j] for j in js] + [page.shared_ink.get(gk[1], np.zeros(0, int))
                                                             if gk[0] == 'note' else np.zeros(0, int)])
            pix = np.unique(pix)
            if not len(pix):
                continue
            # the edge pixels no piece could be sure of (antialiasing, overlaps) inside this piece's
            # outline are its own: a lit word or note has no grey rim
            ys, xs = pix // W, pix % W
            y0, y1, x0, x1 = max(ys.min() - 1, 0), ys.max() + 2, max(xs.min() - 1, 0), xs.max() + 2
            fy, fx = np.nonzero(page.free_ink[y0:y1, x0:x1])
            if len(fy):
                pix = np.unique(np.concatenate([pix, (fy + y0) * W + fx + x0]))
            self.whole[gk] = pix
            if gk[0] == 'note' and gk[1] in page.heads:
                cx, cy, rx, ry = page.heads[gk[1]]
                pad = max(5.0, 1.4 * ry)
                ry, rx = ry + pad, rx + pad
                y0, y1 = int(max(0, cy - ry)), int(min(page.H - 1, cy + ry))
                x0, x1 = int(max(0, cx - rx)), int(min(W - 1, cx + rx))
                yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
                inside = ((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2 <= 1
                halo = (yy[inside] * W + xx[inside]).ravel()
            elif gk[0] == 'note':
                continue                  # a note whose head was not found in the SVG
            elif gk[0] == 'rest':
                ys, xs = pix // W, pix % W
                (ya, yb), (xa, xb) = np.percentile(ys, [1, 99]), np.percentile(xs, [1, 99])
                cy, cx = (ya + yb) / 2, (xa + xb) / 2
                ry, rx = (yb - ya) / 2 + 1, (xb - xa) / 2 + 1
                # a whole-bar rest is a small glyph: size its halo by the staff, not the glyph
                sp = page.space_px
                ry, rx = max(ry + 0.6 * sp, 1.5 * sp), max(rx + 0.6 * sp, 1.8 * sp)
                y0, y1 = int(max(0, cy - ry)), int(min(page.H - 1, cy + ry))
                x0, x1 = int(max(0, cx - rx)), int(min(W - 1, cx + rx))
                yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
                inside = ((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2 <= 1
                halo = (yy[inside] * W + xx[inside]).ravel()
            else:
                ys, xs = pix // W, pix % W
                (ya, yb), (xa, xb) = np.percentile(ys, [1, 99]).astype(int), np.percentile(xs, [1, 99]).astype(int)
                h = yb - ya + 1
                pad = max(3, int(0.25 * h))
                if gk[0] == 'sylx':        # a bare extender line: a halo as tall as a word's
                    pad = max(pad, int(0.6 * page.space_px))
                y0, y1 = max(0, ya - pad), min(page.H - 1, yb + pad)
                x0, x1 = max(0, xa - pad), min(W - 1, xb + pad)
                yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
                halo = (yy * W + xx).ravel()
            in_halo = np.isin(pix, halo)
            hy, hx = halo // W, halo % W
            self.geom[gk] = (pix, self.page.alpha[pix][:, None], in_halo[:, None], halo,
                             (int(hx.min()), int(hx.max()), int(hy.max())), (int(hy.min()), int(hy.max())))

    def key(self, kind, nid):
        if kind in ('body', 'head', 'note'):
            return ('note', self.page.alias.get(nid, nid))
        return (kind, nid)

    def band(self, gk, ys, n):
        """Which of n stacked bands each row is in, over the height of the halo."""
        y0, y1 = self.geom[gk][5]
        return np.clip(((ys - y0) * n) // max(y1 - y0 + 1, 1), 0, n - 1)

    def tints(self, gk, cols):
        """Halo pixel values; a note or word two parts share gets a halo split in their colours."""
        key = ('halo', gk, cols)
        v = self.cache.get(key)
        if v is None:
            halo = self.geom[gk][3]
            ts = np.array([THEME['bg'] * (1 - self.tint) + hexrgb(c) * self.tint for c in cols]).astype(np.uint8)
            if len(cols) == 1:
                v = np.broadcast_to(ts[0], (len(halo), 3))
            else:
                # stacked, not side by side: side by side would read as one part singing the
                # first half of the note and the other the second. Top to bottom in part order,
                # which on a shared staff is high to low
                v = ts[self.band(gk, halo // self.page.W, len(cols))]
            self.cache[key] = v
        return v

    def apply(self, frame_flat, lit):
        """lit: list of (group key, tuple of colour hexes in part order, fraction of a rest gone)."""
        W = self.page.W
        for gk, cols, prog in lit:
            if prog is None:
                continue
            # a lit rest gets a bar that fills while the rest lasts, running from where the rest
            # starts to where it ends as the other staves lay out that time: the fill reaches each
            # note they print as it sounds, so nobody has to count
            _, above, top, bot = self.page.rest_bar[gk[1]]
            x0, x1, xe = prog
            sp = self.page.space_px
            th = max(4, int(round(0.4 * sp)))
            y0 = int(round(top - 0.45 * sp - th)) if above else int(round(bot + 0.45 * sp))
            y0 = min(max(0, y0), self.page.H - th)
            f = frame_flat.reshape(self.page.H, W, 3)
            for k, col in enumerate(cols):       # a rest two parts share: one stripe each
                c = hexrgb(col)
                ya, yb = y0 + k * th // len(cols), y0 + (k + 1) * th // len(cols)
                f[ya:yb, x0:x1 + 1] = (THEME['bg'] * 0.65 + c * 0.35).astype(np.uint8)
                if xe > x0:
                    f[ya:yb, x0:xe] = c.astype(np.uint8)
        lit = [(gk, cols) for gk, cols, _ in lit]
        for gk, cols in lit:
            if gk in self.geom:
                h = self.geom[gk][3]
                frame_flat[h] = (np.maximum if THEME['dark'] else np.minimum)(frame_flat[h], self.tints(gk, cols))
        for gk, cols in lit:
            g = self.geom.get(gk)
            if g is None:
                continue
            key = (gk, cols)
            v = self.cache.get(key)
            if v is None:
                cs = np.array([hexrgb(col) for col in cols])
                cs = cs + (255 - cs) * THEME['lift']      # lit ink a shade lighter than its halo
                c = cs[self.band(gk, g[0] // W, len(cols))]   # ink banded like its halo
                t = self.tints(gk, cols).astype(np.float32)
                bg = np.tile(THEME['bg'], (len(g[0]), 1))
                inside = g[2][:, 0]
                if inside.any():
                    pos = np.searchsorted(g[3], g[0][inside]) if np.all(np.diff(g[3]) > 0) else None
                    bg[inside] = t[pos] if pos is not None else t[0]
                v = (bg * (1 - g[1]) + c * g[1]).astype(np.uint8)
                self.cache[key] = v
            frame_flat[g[0]] = v


def label_band(img, items, px):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', px)
    except OSError:
        try:
            font = ImageFont.load_default(size=px)
        except TypeError:
            font = ImageFont.load_default()
    x = int(px * 0.8)
    for text, col in items:
        d.text((x, int(px * 0.4)), text, fill=col, font=font)
        x += int(d.textlength(text, font=font)) + int(px * 1.2)
    return np.asarray(im).copy()


def vfr_flag(passthrough=False):
    """ffmpeg 5 renamed -vsync to -fps_mode."""
    v = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout
    m = re.search(r'version n?(\d+)', v)
    new = not m or int(m.group(1)) >= 5
    mode = 'passthrough' if passthrough else 'vfr'
    return ['-fps_mode', mode] if new else ['-vsync', mode]


def check_frames(mp4, planned_ms):
    """Each frame of the finished file against the moment it was meant to appear."""
    pts = [float(v) for v in subprocess.run(
        ['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'frame=pts_time', '-of', 'csv=p=0',
         mp4], capture_output=True, text=True).stdout.replace(',', '').split()]
    if len(pts) != len(planned_ms):
        print(f'   frames: {len(pts)} in the file, {len(planned_ms)} planned')
        return
    err = np.abs(np.array(pts) * 1000 - np.array(planned_ms))
    print(f'   frames: all {len(pts)} where planned, to within {err.max():.0f} ms')


# ----------------------------------------------------------------------------- main

def featured_of(mp3, names, part_map):
    b = os.path.basename(mp3)
    # "(Tenor 2) predominant", or a division of a section: "(Tenor 2) a predominant" (rehearsal_mix.py)
    m = re.search(r' - \((.+?)\) (?:(\S+) )?(?:predominant-left|predominant|part-left)', b) \
        or re.search(r' - (Solo[^-]*?) (?:predominant-left|predominant|part-left)', b)
    if not m:
        return None
    sec = m.group(1).strip()
    suf = (m.group(2) or '') if m.re.groups > 1 else ''
    tries = [f'{sec} {suf}', f'{sec}{suf}'] if suf else [sec]
    for t in tries:
        t = part_map.get(t, t)
        for i, n in enumerate(names):
            if n.lower() == t.lower():
                return i
    if suf:
        sys.exit(f'{b}: no part named {tries[0]!r} or {tries[1]!r} in the score (parts: {names}); '
                 f'map it with --part "{tries[0]}=<part name>"')
    sec = part_map.get(sec, sec)
    # "Solo 1" in the mp3 name for a part called "Solo 1 (tenor)"
    near = [i for i, n in enumerate(names)
            if n.lower().startswith(sec.lower()) and not n[len(sec):len(sec) + 1].isalnum()]
    if len(near) == 1:
        return near[0]
    sys.exit(f'{b}: no part named {sec!r} in the score (parts: {names}); map it with --part "{sec}=<part name>"')


def use_display(path, root, parts, names, notes_by_part, tempos):
    """Show `path` instead of the file the audio was rendered from, after checking that it
    has the same parts, bars, notes and tempo marks (words, slurs and ties may differ: the
    Cantai learning file re-sings tied notes that the print file ties)."""
    droot = read_xml(path)
    dparts = droot.findall('part')
    dsps = {sp.get('id'): sp for sp in droot.find('part-list').findall('score-part')}
    dnames = [(dsps[p.get('id')].findtext('part-name') or p.get('id')).strip() for p in dparts]
    if len(dparts) != len(parts):
        sys.exit(f'--display: {len(dparts)} parts against {len(parts)} in the file the audio came from')
    tmp = tempfile.NamedTemporaryFile(suffix='.musicxml', delete=False)
    tmp.write(etree.tostring(droot))
    tmp.close()
    _p, _b, dtempos = load_score_all(tmp.name)
    os.unlink(tmp.name)
    if [(round(b, 3), q) for b, q in dtempos] != [(round(b, 3), q) for b, q in tempos]:
        sys.exit(f'--display: tempo marks differ ({dtempos} against {tempos}); the lights would not follow the audio')
    dnotes, dstarts = [], None
    for i, p in enumerate(dparts):
        ns_, st = scan_part(i, p)
        dnotes.append(ns_)
        dstarts = dstarts or st
    sig = lambda ns_: {} if not ns_ else {mi: sorted((n['rel'], n['dur'], n['midi']) for n in ns_
                                                     if n['mi'] == mi and not n['rest'] and not n['grace'])
                                          for mi in range(max(n['mi'] for n in ns_) + 1)}
    bad = 0
    for i in range(len(parts)):
        if dnames[i] != names[i]:
            print(f'   --display: part {i + 1} is "{dnames[i]}" there and "{names[i]}" here')
        a, b = sig(notes_by_part[i]), sig(dnotes[i])
        diff = [mi + 1 for mi in sorted(set(a) | set(b)) if a.get(mi) != b.get(mi)]
        if diff:
            bad += 1
            print(f'   --display: {names[i]} has different notes in bars {diff[:12]}{" ..." if len(diff) > 12 else ""}')
    print(f'display: {os.path.basename(path)}; ' +
          ('same bars, notes and tempo marks as the file the audio came from' if not bad
           else 'the lights in the bars above follow the display file, not the audio'))
    sung = {i for i, ns_ in enumerate(dnotes) if any(n['lyric'] for n in ns_)}
    return droot, dparts, dnames, dnotes, dstarts, sung



# ----------------------------------------------------------------------------- repeats

def play_order(part, jumps=1):
    """The bars in the order they are played: repeat signs (with times="n") and first/second
    endings unrolled, and the jumps the file's <sound> marks: dalsegno / dacapo at the end of their bar
    (back to the bar with the matching segno, or bar 1), then tocoda at the end of its bar (on to the bar with
    the matching coda) and fine, both only after that jump. On the way back no repeat is taken again and of
    a set of endings only the last is played (the usual reading of D.S. / D.C. al Coda / al Fine). jumps: how many
    times the D.S. / D.C. is taken before the Fine counts (a song with four verses goes back four times: --passes)."""
    ms = part.findall('measure')
    n = len(ms)
    fwd, bwd, times, end_nums, end_stop = [False] * n, [False] * n, [2] * n, [None] * n, [False] * n
    for i, m in enumerate(ms):
        for bl in m.findall('barline'):
            rp, en = bl.find('repeat'), bl.find('ending')
            if rp is not None and rp.get('direction') == 'forward':
                fwd[i] = True
            if rp is not None and rp.get('direction') == 'backward':
                bwd[i] = True
                times[i] = int(rp.get('times') or 2)
            if en is not None:
                if en.get('type') == 'start':
                    end_nums[i] = [int(x) for x in re.findall(r'\d+', en.get('number') or '1')]
                if en.get('type') in ('stop', 'discontinue'):
                    end_stop[i] = True
    snd = [{k: v for s_ in m.iter('sound') for k, v in s_.attrib.items()} for m in ms]
    segno = {d['segno']: i for i, d in enumerate(snd) if 'segno' in d}
    coda = {d['coda']: i for i, d in enumerate(snd) if 'coda' in d}
    # an ending is the last of its set when no other ending starts right after it stops
    last_end = [False] * n
    for i in range(n):
        if end_nums[i] is not None:
            j = i
            while j < n - 1 and not end_stop[j]:
                j += 1
            last_end[i] = not (j + 1 < n and end_nums[j + 1] is not None)
    unread = [f'bar {ms[i].get("number")}: {k}={d[k]}' for i, d in enumerate(snd) for k in ('dalsegno', 'tocoda')
              if k in d and d[k] not in (segno if k == 'dalsegno' else coda)]
    if unread:
        print('warning: a jump with no matching segno or coda in the file is not followed: ' + '; '.join(unread))
    order, i, start, passno, done, back, left = [], 0, 0, 1, {}, False, jumps
    while i < n and len(order) < 20 * n:
        if fwd[i] and start != i:
            start, passno = i, 1
        if end_nums[i] is not None and (passno not in end_nums[i] if not back else not last_end[i]):
            j = i
            while j < n - 1 and not end_stop[j]:
                j += 1
            i = j + 1
            continue
        order.append(i)
        if bwd[i]:
            k = done.get(i, 1)
            if k < times[i] and not back:
                done[i] = k + 1
                passno = k + 1
                i = start
                continue
        d = snd[i]
        if (not back or left > 0) and ('dacapo' in d or d.get('dalsegno') in segno):
            back = True
            left -= 1
            i = start = segno[d['dalsegno']] if 'dalsegno' in d else 0
            continue
        if back and d.get('tocoda') in coda:
            back = False                           # past the coda the music reads on, repeats and all
            i = start = coda[d['tocoda']]
            passno = 1
            continue
        if back and left <= 0 and 'fine' in d:
            break
        i += 1
    return order


# ----------------------------------------------------------------------------- a closed score to show

def repair_forwards(droot, src_notes, sung):
    """A second voice written after a <backup> to the start of the bar but missing the <forward>
    over the beats where it has no notes of its own starts too early: its notes land where
    another part's are, and the lights would come a beat early. Where the open score has every
    note of that voice exactly one gap later (the gap being what the voice is short of a full
    bar), put the <forward> in. Returns the bars mended, by staff."""
    at = {(n['mi'], n['rel'], n['midi']) for i, ns_ in enumerate(src_notes) if i in sung
          for n in ns_ if not n['rest'] and not n['grace']}
    mended = []
    for j, part in enumerate(droot.findall('part')):
        div = 1
        for mi, m in enumerate(part.findall('measure')):
            kids = list(m)
            for e in kids:
                if e.tag == 'attributes' and e.find('divisions') is not None:
                    div = int(e.findtext('divisions'))
            full = sum(int(e.findtext('duration') or 0) for e in kids
                       if e.tag == 'note' and e.findtext('voice', '1') == '1' and e.find('chord') is None
                       and e.find('grace') is None)
            for e in kids:
                if e.tag != 'backup' or int(e.findtext('duration') or 0) != full:
                    continue
                voice, t, notes = None, 0, []
                for f in kids[kids.index(e) + 1:]:
                    if f.tag in ('backup', 'forward'):
                        break
                    if f.tag != 'note' or f.find('grace') is not None:
                        continue
                    voice = voice or f.findtext('voice')
                    if f.findtext('voice') != voice:
                        break
                    if f.find('chord') is None:
                        notes.append((t, f))
                        t += int(f.findtext('duration') or 0)
                    else:
                        notes.append((notes[-1][0] if notes else 0, f))
                gap = full - t
                pitched = [(tt, f) for tt, f in notes if f.find('rest') is None]
                if gap <= 0 or not pitched:
                    continue
                if all((mi, Fr(tt + gap, div), midi(f)) in at for tt, f in pitched) and \
                        not all((mi, Fr(tt, div), midi(f)) in at for tt, f in pitched):
                    fw = etree.Element('forward')
                    etree.SubElement(fw, 'duration').text = str(gap)
                    m.insert(list(m).index(e) + 1, fw)
                    mended.append((j, m.get('number'), Fr(gap, div)))
    return mended


def closed_display(droot, src_names, src_notes, sung):
    """Use a closed score (two parts to a staff, as printed) as the display. Whose each notehead,
    rest and syllable is comes from the open score the audio was rendered from: a notehead is
    the parts that sing that pitch at that moment, a rest the parts resting there, a syllable
    the parts starting a syllable there (a second lyric line going to the lower part). What
    the open score cannot settle falls back to the voices: voice 1 and the top of a chord to
    the upper part, voice 2 and the bottom to the lower."""
    for j, num, g in repair_forwards(droot, src_notes, sung):
        print(f'   display bar {num}, staff {j + 1}: its second voice had no <forward> over its first '
              f'{g} beat(s) and began too early; mended to match the open score (fix the file too)')
    dparts = droot.findall('part')
    dsps = {sp.get('id'): sp for sp in droot.find('part-list').findall('score-part')}
    dnames = [(dsps[p.get('id')].findtext('part-name') or p.get('id')) for p in dparts]
    scans = [scan_part(j, p, prefix='d') for j, p in enumerate(dparts)]
    dnotes, dstarts = [sc[0] for sc in scans], scans[0][1]
    staff_parts = {}
    for j, nm in enumerate(dnames):
        flat = ' '.join(nm.lower().split())
        # each part name where it stands as whole words ("Tenor I" is not in "Tenor II"); one that stands only inside
        # another part's name ("Tenor" inside "Tenor 1") is not its own. "Tenor I / Tenor II" is both
        spans = {}
        for i, sn in enumerate(src_names):
            pat = r'(?<![\w])' + re.escape(' '.join(sn.lower().split())) + r'(?![\w])'
            spans[i] = [(mt.start(), mt.end()) for mt in re.finditer(pat, flat)]
        hit = [i for i, sp in spans.items() if any(
            not any(k != i and a0 <= b0 and b1 <= a1 and (a0, a1) != (b0, b1) for k in spans for a0, a1 in spans[k])
            for b0, b1 in sp)]
        staff_parts[j] = sorted(hit)
    at, rests, syls = set(), set(), set()
    at_dur = {}
    syl_text = {}
    count = {}
    for i, ns_ in enumerate(src_notes):
        for n in ns_:
            if n['grace']:
                continue
            if n['rest']:
                rests.add((i, n['mi'], n['rel'], n['dur']))
            else:
                at.add((i, n['mi'], n['rel'], n['midi']))
                at_dur[(i, n['mi'], n['rel'], n['midi'])] = n['dur']
                count[i] = count.get(i, 0) + 1
                if n['lyric']:
                    syls.add((i, n['mi'], n['rel']))
                    syl_text[(i, n['mi'], n['rel'])] = _letters(n['lyric'][1])
    # staves with no part names (or names that match nothing): each sung part goes to the staff
    # holding most of its notes, if that is most of them
    if not any(set(staff_parts[j]) & sung for j in staff_parts):
        staff_parts = {j: [] for j in range(len(dparts))}
        for i in sorted(sung):
            hits = [sum(1 for n in ns_ if not n['rest'] and not n['grace'] and (i, n['mi'], n['rel'], n['midi']) in at)
                    for ns_ in dnotes]
            j = int(np.argmax(hits))
            if hits[j] >= 0.5 * count.get(i, 1):
                staff_parts[j].append(i)
        for j, sp in staff_parts.items():             # label a nameless staff with its parts
            spp = dsps.get(dparts[j].get('id'))
            if sp and spp is not None and not (spp.findtext('part-name') or '').strip():
                for tag, val in (('part-name', '\n'.join(src_names[i] for i in sp)),
                                 ('part-abbreviation', '\n'.join(src_names[i] for i in sp))):
                    el = spp.find(tag)
                    if el is None:
                        el = etree.SubElement(spp, tag)
                    el.text = val
                dnames[j] = ' '.join(src_names[i] for i in sp)
    lost = sorted(set(sung) - {i for sp in staff_parts.values() for i in sp})
    print('check, staves named: ' + ('every sung part is on a shown staff' if not lost else
          'sung parts on no shown staff (by the staves\' names): ' + ', '.join(src_names[i] for i in lost)))
    owners, fall, split = {}, 0, 0
    for j, ns_ in enumerate(dnotes):
        sp = [i for i in staff_parts[j] if i in sung]
        if not sp:
            continue
        voices = {}
        lens = {}                     # (bar, moment, pitch) -> lengths of the noteheads printed there
        for n in ns_:
            voices.setdefault(n['mi'], set()).add(n['voice'])
            if not n['rest'] and not n['grace']:
                lens.setdefault((n['mi'], n['rel'], n['midi']), set()).add(n['dur'])
        for n in ns_:
            if n['grace']:
                continue
            if n['rest']:
                c = {i for i in sp if (i, n['mi'], n['rel'], n['dur']) in rests}
            else:
                c = {i for i in sp if (i, n['mi'], n['rel'], n['midi']) in at}
                # a unison the print splits by voice because the parts hold it for different
                # lengths (one part's eighth inside the other's dotted quarter): two noteheads at
                # one moment and pitch, and pitch alone gave each to both parts, so a part lit the
                # other's note for the other's length and kept its syllable lit to that end too.
                # Each part takes the notehead as long as its own note. Only where the part's own
                # length is printed there: a closed score that ties a note differently from the
                # open score keeps the match on pitch.
                key = (n['mi'], n['rel'], n['midi'])
                if len(c) > 1 and len(lens.get(key, ())) > 1:
                    own = {i for i in c if at_dur[(i,) + key] == n['dur']}
                    if own and all(at_dur[(i,) + key] in lens[key] for i in c - own):
                        split += len(c - own)
                        c = own
            if not c:
                fall += 1
                vs = sorted(voices[n['mi']], key=lambda v: int(v) if v.isdigit() else 0)
                if n['rest'] and len(vs) == 1:
                    c = set(sp)
                else:
                    c = {sp[0] if vs.index(n['voice']) == 0 else sp[-1]}
            owners[n['id']] = c
    print('check, unisons split by voice: ' + (
        f'{split} notehead-part pair(s) where a part holds the pitch for another length; each part '
        'lights only the notehead as long as its own note' if split else
        'none (no two noteheads at one moment and pitch with different lengths)'))
    # syllables: grouped by staff and moment; with two lines at one moment, line k is the
    # k-th part (top down) that starts a syllable there in the open score
    groups = {}
    el_of = {n['id']: n['el'] for ns_ in dnotes for n in ns_}

    def placed_above(h):
        return any(ly.get('placement') == 'above' and ly.get('print-object') != 'no'
                   and str(h[0]) == (re.sub(r'\D', '', ly.get('number') or '1') or '1')
                   for ly in el_of[_base(h[1])].findall('lyric'))

    def text_of_el(nid):
        return next((''.join(x.text or '' for x in ly.findall('text')) for ly in el_of[nid].findall('lyric')
                     if ly.get('print-object') != 'no'), '')
    for j, ns_ in enumerate(dnotes):
        for n in ns_:
            for ly in n['el'].findall('lyric'):
                if ly.get('print-object') == 'no':
                    continue                  # sung here, printed for another part (read below)
                if ''.join(x.text or '' for x in ly.findall('text')).strip():
                    num = int(re.sub(r'\D', '', ly.get('number') or '1') or 1)
                    # a note printing its word on two lines (a chord both parts sing, the print
                    # giving each its own row) has one key per line, "id@n", so each part lights
                    # only the row it reads
                    two = sum(1 for x in n['el'].findall('lyric') if x.get('print-object') != 'no'
                              and ''.join(t.text or '' for t in x.findall('text')).strip()) > 1
                    groups.setdefault((j, n['mi'], n['rel']), []).append(
                        (num, f"{n['id']}@{num}" if two else n['id']))
    readers = {}
    for (j, mi, rel), lst in groups.items():
        sp = [i for i in staff_parts[j] if i in sung]
        cand = [i for i in sp if (i, mi, rel) in syls]
        lst.sort()
        if len(lst) == 1 and len(cand) > 1:
            # two parts start a syllable here but one word is printed: it is the parts whose word
            # it is (a Cantai file restarts a held vowel as a new syllable under another part's new word)
            pt = _letters(text_of_el(_base(lst[0][1])))
            same = [i for i in cand if syl_text[(i, mi, rel)] and pt
                    and (pt.startswith(syl_text[(i, mi, rel)]) or syl_text[(i, mi, rel)].startswith(pt))]
            cand = same or cand
        if len(lst) == 1:
            readers.setdefault(lst[0][1], set()).update(cand or owners.get(_base(lst[0][1]), set()))
        else:
            # lines top down: those above the staff first. A part reads the line on its own note
            # (the upper part's words above, the lower's below, as printed); where that does not
            # tell them apart, line k is the k-th part down
            lst.sort(key=lambda h: (0 if placed_above(h) else 1, h[0]))
            holders = list(dict.fromkeys(hid for _, hid in lst))
            if len(holders) == 1:                 # one note's word printed on two lines
                readers.setdefault(holders[0], set()).update(cand or owners.get(_base(holders[0]), set()))
            else:
                for k, i in enumerate(cand):
                    mine = [hid for hid in holders if i in owners.get(_base(hid), set())]
                    readers.setdefault(mine[0] if len(mine) == 1 else holders[min(k, len(holders) - 1)],
                                       set()).add(i)
                for hid in holders:
                    if not readers.get(hid):
                        readers.setdefault(hid, set()).update(owners.get(_base(hid), set()))
    # words printed once for parts on two staves, as a closed score prints them between the staves
    # where both sing them: a part whose own staff prints no syllable at a moment it starts one reads
    # the one printed on another staff there with the same text (a hidden, print-object="no" copy on
    # its own staff says so, and gives the text)
    hidden = {}
    for j, ns_ in enumerate(dnotes):
        for n in ns_:
            for ly in n['el'].findall('lyric'):
                if ly.get('print-object') == 'no':
                    hidden[(j, n['mi'], n['rel'])] = ''.join(x.text or '' for x in ly.findall('text')).strip()
    text_of = {}
    for j, ns_ in enumerate(dnotes):
        for n in ns_:
            for ly in n['el'].findall('lyric'):
                if ly.get('print-object') != 'no':
                    text_of.setdefault(n['id'], ''.join(x.text or '' for x in ly.findall('text')).strip())
    for (j, mi, rel), txt in hidden.items():
        # a word this staff prints at that moment is the other part's (the basses' "doo" below the
        # staff while the baritones' words are printed between the staves): the parts that read
        # none of this staff's words there still read theirs on another staff
        covered = set()
        for _, hid in groups.get((j, mi, rel), []):
            covered |= readers.get(hid, set())
        sp = [i for i in staff_parts[j] if i in sung and (i, mi, rel) in syls and i not in covered]
        if not sp:
            continue
        # the nearest staff first: the print sets the shared words beside this staff, and a soloist
        # two staves up singing the same word at that moment is not where the part reads it
        for (j2, mi2, rel2), lst in sorted(groups.items(), key=lambda g: abs(g[0][0] - j)):
            if j2 != j and mi2 == mi and rel2 == rel:
                hit = [(num, hid) for num, hid in lst if text_of.get(_base(hid)) == txt]
                if hit:
                    # the same word on two lines of that staff: the one on the side facing this staff
                    def facing(h, j2=j2):
                        ab = any(ly.get('placement') == 'above' and ly.get('print-object') != 'no'
                                 and str(h[0]) == re.sub(r'\D', '', ly.get('number') or '1')
                                 for ly in el_of[_base(h[1])].findall('lyric'))
                        return ab == (j < j2)
                    pick = [h for h in hit if facing(h)] or hit
                    readers.setdefault(pick[-1][1], set()).update(sp)
                    break
    # every syllable a part starts in the open score has a printed word it reads
    at_of = {n['id']: (n['mi'], n['rel']) for ns_ in dnotes for n in ns_}
    read = {(i,) + at_of[_base(hid)] for hid, ps in readers.items() for i in ps}
    nums = [m.get('number') for m in dparts[0].findall('measure')]
    lost = sorted(k for k in syls if k[0] in sung and any(k[0] in staff_parts[j] for j in staff_parts) and k not in read)
    print('check, words read: ' + ('every syllable a part sings lights a printed word' if not lost else
          f'{len(lost)} syllable(s) a part sings light no printed word: ' +
          ', '.join(f'{src_names[i]} bar {nums[mi]} beat {float(rel) + 1:g} "{syl_text[(i, mi, rel)]}"'
                    for i, mi, rel in lost[:20])))
    return dparts, dnames, dnotes, staff_parts, owners, readers, fall, dstarts


def part_windows(dnotes, owners, readers, part):
    """One part's notes, rests and syllables in a closed display, in written quarters: a
    syllable lit from its note through the part's following notes until its next syllable or
    rest."""
    evs = {}
    for ns_ in dnotes:
        for n in ns_:
            if not n['grace'] and n['dur'] > 0 and part in owners.get(n['id'], ()):
                evs.setdefault(n['on'], []).append(n)
    syl_at = {}
    on_of = {n['id']: n['on'] for ns_ in dnotes for n in ns_}
    for k, ps in readers.items():
        if part in ps and _base(k) in on_of:
            syl_at[on_of[_base(k)]] = k
    out, cur = {}, None
    for on in sorted(evs):
        ns_ = evs[on]
        end = max(n['on'] + n['dur'] for n in ns_)
        if all(n['rest'] for n in ns_):
            cur = None
        elif on in syl_at:
            cur = syl_at[on]
            out[cur] = [ns_[0]['mi'], on, end]
        elif cur:
            out[cur][2] = max(out[cur][2], end)
    return out


def timing_source(mp3):
    """The mp3 to time this one by. A set made by rehearsal_mix.py is sample-aligned, and its
    Balanced track, every voice at the same level, times best: in a predominant mix a voice 21 dB
    down can enter too quietly to trip the level threshold (one set's Baritone and Tenor mixes
    anchored 0.04-0.1 s late), and its onsets are mostly the featured voice's consonants. Used
    only when the Balanced track sits beside this one, is the same length and lines up with it."""
    m = re.match(r'(.*?) - (\(.+?\)(?: \S+)?|Solo.*) (predominant-left|predominant|part-left)\.mp3$', os.path.basename(mp3))
    if not m:
        return mp3, ''
    ref = os.path.join(os.path.dirname(mp3), m.group(1) + ' - Balanced.mp3')
    if not os.path.exists(ref):
        return mp3, ''
    x, y = decode(ref), decode(mp3)
    if abs(len(x) - len(y)) > 0.03 * 22050:
        return mp3, ''
    h = 220                                              # 10 ms envelopes, compared over +-0.3 s
    n = min(len(x), len(y)) // h
    ex = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))
    ey = np.sqrt((y[:n * h].reshape(n, h) ** 2).mean(1))
    ex, ey = ex - ex.mean(), ey - ey.mean()
    lags = range(-30, 31)
    cc = [float(np.dot(ex[max(0, k):n + min(0, k)], ey[max(0, -k):n - max(0, k)])) for k in lags]
    k = lags[int(np.argmax(cc))]
    if k != 0:
        return mp3, ''
    return ref, f'timed by {os.path.basename(ref)}, which it lines up with (same length, 0 ms apart)'


class Tee:
    """Everything the run prints also goes to the checks file beside the videos, so what every
    check found, including nothing, is on record song by song (SKILL.md Step 10)."""
    def __init__(self, path, out):
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        self.f, self.out = open(path, 'w'), out

    def write(self, s):
        self.out.write(s)
        self.f.write(s)

    def flush(self):
        self.out.flush()
        self.f.flush()


def title_of(a):
    """What the mp3 names share before their ' - ', and the output folder."""
    names = [os.path.basename(m) for m in a.mp3s]
    if not names:                       # no audio yet: the score's file name, beside the score
        return os.path.splitext(os.path.basename(a.score))[0], a.out or os.path.dirname(os.path.abspath(a.score))
    title = os.path.commonprefix(names).split(' - ')[0].strip() or os.path.splitext(os.path.basename(a.score))[0]
    return title, a.out or os.path.dirname(os.path.abspath(a.mp3s[0]))


def lyric_gate(a):
    """The lyric sheet's plan, finished, before anything renders (SKILL.md 10.1). With none, write a
    draft and stop; with an unfinished one, say what is missing and stop. The parent process also
    makes the PDF. Returns the plan's path."""
    import lyric_sheet
    title, out_dir = title_of(a)
    path = a.lyric_plan or os.path.join(out_dir, f'{title} - lyric sheet plan.json')
    if not os.path.exists(path):
        src = a.lyrics
        if not src and a.display and \
                len(read_xml(a.display).findall('part')) == len(read_xml(a.score).findall('part')):
            src = a.display
        src = src or a.score
        lyric_sheet.draft(src, path, title=title)
        sys.exit(f'\nlyric sheet: no plan, so a draft is written: {path}\n'
                 f'   Finish it (SKILL.md 10.1): name the sections from the musical structure, check the rows '
                 f'break only where the music rests, give every row a bold key word and its emoji, set '
                 f'"reviewed": true. Then run this again. (--no-lyrics: the score videos alone.)')
    S = lyric_sheet.Sheet(path)
    if S.problems:
        sys.exit('\nlyric sheet plan not finished, ' + path + ':\n   ' + '\n   '.join(S.problems) +
                 '\n   (--no-lyrics: the score videos alone)')
    if not a.child:
        print(f'lyric sheet plan: {os.path.basename(path)}, words from {S.plan["lyrics"]}')
        lyric_sheet.pdf(S, os.path.join(out_dir, f'{title} - lyric sheet.pdf'))
    return path


def checks_file(a):
    """<title> - video checks.txt in the output folder, the title being what the mp3 names share."""
    import datetime, hashlib
    names = [os.path.basename(m) for m in a.mp3s]
    title, out_dir = title_of(a)
    path = os.path.join(out_dir, f'{title} - video checks.txt')
    sys.stdout = Tee(path, sys.stdout)
    ver = hashlib.md5(open(os.path.abspath(__file__), 'rb').read()).hexdigest()[:8]
    print(f'Video checks for {title}, {datetime.datetime.now():%Y-%m-%d %H:%M}, score_video.py {ver}')
    print(f'score: {os.path.basename(a.score)}' + (f'; shown: {os.path.basename(a.display)}' if a.display else ''))
    print('mp3s: ' + '; '.join(names) + '\n')
    return path


def proof_note(a):
    print('\ncheck, proof against the print PDF: ' + (
        'screens written; Claude compares each with the PDF and records what differs, or that nothing '
        'does, below (SKILL.md Step 10)' if a.proof else 'NOT RUN (no --proof)'))


def run_parallel(a):
    """One process per mp3, as many at a time as there are cores: each renders its own
    screens and encodes its own video. Each process's report is printed whole, in the order given."""
    import time
    rest = [x for x in sys.argv[1:] if x not in a.mp3s]
    n = a.jobs or os.cpu_count() or 2
    todo = list(enumerate(a.mp3s))
    running, done, nxt, failed, t0 = {}, {}, 0, 0, time.time()
    while todo or running:
        while todo and len(running) < n:
            k, mp3 = todo.pop(0)
            cmd = [sys.executable, os.path.abspath(__file__), *rest, mp3, '--jobs', '1', '--child']
            log = tempfile.TemporaryFile('w+')      # a pipe could fill and stall the process
            running[k] = (subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, text=True), log)
        for k, (pr, log) in list(running.items()):
            if pr.poll() is not None:
                log.seek(0)
                out = log.read()
                log.close()
                done[k] = (pr.returncode, '\n'.join(l for l in out.splitlines() if not l.startswith('[Warning]')))
                del running[k]
        while nxt in done:
            code, text = done.pop(nxt)
            print(text if nxt == 0 else text.split('\n\n', 1)[-1], flush=True)   # parts and staves once
            if code:
                print(f'   ^ failed: {a.mp3s[nxt]}', flush=True)
                failed += 1
            nxt += 1
        time.sleep(0.5)
    print(f'{len(a.mp3s) - failed} of {len(a.mp3s)} videos in {time.time() - t0:.0f} s')
    proof_note(a)
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('score')
    ap.add_argument('mp3s', nargs='*', help='none: --proof and --stills only, timed by the tempo marks')
    ap.add_argument('-o', '--out', help='folder for the mp4s (default: beside each mp3)')
    ap.add_argument('--part', action='append', default=[], help='"Section in the mp3 name=part name in the score"')
    ap.add_argument('--staves', help='pairs sharing a staff, e.g. "Tenor 1+Tenor 2,Baritone+Bass"')
    ap.add_argument('--open', action='store_true', help='one part per staff (open score)')
    ap.add_argument('--clip', help='START,SECONDS: render only this stretch (for a test)')
    ap.add_argument('--stills', help='comma-separated times (s): write PNG frames instead of a video')
    ap.add_argument('--size', default='1920x1080')
    ap.add_argument('--staff-px', type=float, default=44.0, help='staff height in pixels')
    ap.add_argument('--jobs', type=int, default=0,
                    help='mp3s rendered at once, each in its own process (default: one per CPU core)')
    ap.add_argument('--lead', type=float, default=1.0, help='turn the page up to this many s early')
    ap.add_argument('--lane', action='append', default=[],
                    help='"Section Division=upper|lower", e.g. "Tenor 1 1a=upper": the mp3 "(Tenor 1) 1a predominant" lights '
                         'only the top note where its part divides into a chord (lower: the bottom note); the other is grey')
    ap.add_argument('--anchor', action='append', default=[],
                    help='BAR=M:SS.ss (BAR@PASS=M:SS.ss for a bar played more than once): the audio time of that '
                         'bar\'s downbeat, measured by hand (from a stem\'s first onset after a fermata, say); '
                         'overrules the fitted hold of the stretch it falls in, or, away from a fermata, starts a '
                         'new stretch at that bar')
    ap.add_argument('--pin', action='append', default=[],
                    help='BAR+BEAT@PASS=M:SS.ss: the audio time of a moment, BEAT quarters into the bar (0, 1.5, '
                         '2/3), on the PASS-th time the bar is played (@PASS may be left out only for a bar played '
                         'once). Between pins the lights move in proportion; every pass of a repeat is its own')
    ap.add_argument('--pins', help='a JSON list of [bar, beat, pass, seconds] pins, as --pin')
    ap.add_argument('--bracket-fermatas', action='store_true', help='every fermata is printed in brackets (last time only)')
    ap.add_argument('--passes', help='JSON for a song whose stacked verses are sung on different passes (D.C. al Fine with '
                    'several verses): how often the D.C. is taken, which lyric line each pass sings, stretches that are '
                    'spoken (see class Passes)')
    ap.add_argument('--crf', type=int, default=20)
    ap.add_argument('--credit', help='a sound library\'s credit by its short name in credits.md (salamander): the exact '
                    'line at the foot of every frame, score and lyric videos (SKILL.md 9.7)')
    ap.add_argument('--swing', type=float, default=0.0,
                    help='swung eighths: where an offbeat eighth sounds, as a fraction of the beat '
                         '(0.667 = triplet swing; measure it on the recording; 0 = straight)')
    ap.add_argument('--no-condense', action='store_true', help='keep empty staves on every system')
    ap.add_argument('--display', help='a print-faithful MusicXML with the same bars, notes and tempo marks '
                    '(normal slurs, ties and words) to show instead of the file the audio came from')
    ap.add_argument('--closed', action='store_true', help='--display is a closed score even though it has as many parts as the '
                    'open file (three solo staves against one solo part)')
    ap.add_argument('--pulse', type=int, help='rest bars jump in these notes (8 = eighths, 16 = sixteenths); '
                    'default: per part, the coarsest value 95%% of its sung bars keep to')
    ap.add_argument('--dark', action='store_true', help='light notation on a dark screen instead of black on white')
    ap.add_argument('--proof', help='folder for one unlit PNG per screen of the all-parts view, to compare '
                    'with the print PDF (SKILL.md Step 10)')
    ap.add_argument('--lyrics', help='the print-faithful MusicXML, one part per sung part, that the lyric sheet '
                    'takes its words from (default: --display when it is open, else the score)')
    ap.add_argument('--lyric-plan', help='the lyric sheet plan (default: "<title> - lyric sheet plan.json" '
                    'beside the videos)')
    ap.add_argument('--no-lyrics', action='store_true', help='the score videos only: no lyric sheet')
    ap.add_argument('--lyrics-only', action='store_true', help='the lyric sheet and its videos only (after the '
                    'plan changes): the timing is fitted as usual, the score videos are not remade')
    ap.add_argument('--view', action='append', default=[],
                    help='with no mp3: also this part\'s own view for --stills (as its predominant video shows it)')
    ap.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    a = ap.parse_args()
    if not a.mp3s and not (a.proof or a.stills) or not a.mp3s and (a.clip or a.lyrics_only or a.anchor):
        sys.exit('with no mp3, only --proof and --stills run (no --clip, --lyrics-only or --anchor)')
    if not (a.child or a.stills or a.clip or not a.mp3s):
        checks_file(a)
    lyric_plan = None if (a.no_lyrics or a.stills or a.clip or not a.mp3s) else lyric_gate(a)
    if len(a.mp3s) > 1 and a.jobs != 1 and not a.stills:
        sys.exit(run_parallel(a))
    if a.credit:
        global CREDIT
        CREDIT = credit.line(a.credit)
    set_theme(a.dark)
    palette = PALETTE_DARK if a.dark else PALETTE
    W, H = (int(v) for v in a.size.lower().split('x'))
    part_map = dict(p.split('=', 1) for p in a.part)

    root = read_xml(a.score)
    parts = root.findall('part')
    sps = {sp.get('id'): sp for sp in root.find('part-list').findall('score-part')}
    names = [(sps[p.get('id')].findtext('part-name') or p.get('id')).strip() for p in parts]
    notes_by_part, starts = [], None
    for i, p in enumerate(parts):
        ns_, st = scan_part(i, p)
        notes_by_part.append(ns_)
        starts = starts or st
    sung = {i for i, ns_ in enumerate(notes_by_part) if any(n['lyric'] for n in ns_)}
    if not sung:
        sys.exit('no part has lyrics; nothing to follow')

    # tempo map, as stem_vs_score.py reads it
    tmp = tempfile.NamedTemporaryFile(suffix='.musicxml', delete=False)
    tmp.write(etree.tostring(root))
    tmp.close()
    _phr, bars, tempos = load_score_all(tmp.name)
    os.unlink(tmp.name)
    src_parts, src_notes, src_starts = parts, notes_by_part, starts
    k = mark_tuplets(root)
    if k:
        print(f'{k} tuplet group(s) had no bracket or number in the file; marked for the video')

    droot = read_xml(a.display) if a.display else None
    closed = droot is not None and (a.closed or len(droot.findall('part')) != len(parts))
    if droot is not None:
        k = mark_tuplets(droot)
        if k:
            print(f'{k} tuplet group(s) in the display file had no bracket or number; marked for the video')
    if a.display and not closed:
        root, parts, names, notes_by_part, starts, sung = use_display(
            a.display, root, parts, names, notes_by_part, tempos)

    # ---- the order the music is played in: repeats unrolled. Every lit thing is placed by bar
    # and position in the bar, then at each moment that bar is played
    piece_q = max(n['on'] + n['dur'] for ns_ in src_notes for n in ns_)
    blen = [b - a_ for a_, b in zip(src_starts, list(src_starts[1:]) + [piece_q])]
    passes = Passes(a.passes, src_parts, names, src_starts, blen) if a.passes else None
    order = play_order(src_parts[0], passes.jumps if passes else 1)
    ubars, u = [], Fr(0)
    for mi in order:
        ubars.append((mi, u))
        u += blen[mi]
    occ = {}
    for mi, us in ubars:
        occ.setdefault(mi, []).append(us)
    if len(order) != len(src_starts):
        print(f'repeats: {len(order)} bars played from {len(src_starts)} written')

    def bpm_at(q):
        v = tempos[0][1]
        for b, t in tempos:
            if b <= q + 1e-9:
                v = t
        return v
    utempos = []
    for mi, us in ubars:
        a0, a1 = src_starts[mi], src_starts[mi] + blen[mi]
        utempos.append((float(us), bpm_at(float(a0))))
        utempos += [(float(us) + b - float(a0), t) for b, t in tempos if float(a0) < b < float(a1)]
    def usec(uq):
        # --swing: a point exactly halfway through a quarter (an offbeat eighth, the end of an
        # on-beat eighth) sounds at that fraction of the beat instead; nothing else moves, so
        # written triplets keep their places
        if a.swing and uq - (uq // 1) == Fr(1, 2):
            return beats_to_sec(float(uq) + a.swing - 0.5, utempos)
        return beats_to_sec(float(uq), utempos)

    def times_of(mi, q0, q1):
        """Score seconds (s0, s1) of written quarters q0..q1 in bar mi, each time the bar is played."""
        return [(usec(us + q0 - src_starts[mi]), usec(us + q1 - src_starts[mi])) for us in occ.get(mi, [])]

    # ---- the timing's own material, from the file the audio came from: every sounding note with
    # its pitch, and where each fermata ends (on a note or a rest where it does; over a barline, at
    # that barline)
    pitched, all_onsets, fermata_at = [], [], []
    for ns_ in src_notes:
        for n in ns_:
            if n['grace'] or n['dur'] == 0:
                continue
            spans = times_of(n['mi'], n['on'], n['on'] + n['dur'])
            if not n['rest']:
                all_onsets += [s0 for s0, _ in spans]
                if n['midi'] is not None:
                    pitched += [(s0, s1, n['midi']) for s0, s1 in spans]
            if n['el'].find('.//fermata') is not None:
                fermata_at += [s1 for _, s1 in spans]
    for mi, m in enumerate(src_parts[0].findall('measure')):
        for bl in m.findall('barline'):
            if bl.find('fermata') is not None:
                q = src_starts[mi] + (0 if bl.get('location') == 'left' else blen[mi])
                fermata_at += [s0 for s0, _ in times_of(mi, q, q)]
    # fermatas a moment apart are one hold for the fit, taken after the last of them: two
    # fermata eighths 0.4 s apart and a caesura (a ballad TTBB's last line) left too little
    # between them to measure, and the fit put -1.1 s on the second where playback held +0.75 s
    breaks = []
    for b in sorted(fermata_at):
        if breaks and b - breaks[-1] < 1.5:
            breaks[-1] = b
        else:
            breaks.append(b)
    first_score = min(all_onsets)

    # ---- what is shown, and whose each thing on it is; windows in written quarters by bar
    note_q, rest_q, syl_q = {}, {}, {}
    if closed:
        dparts, dnames, dnotes, staff_parts, owners, readers, fall, dstarts = closed_display(
            droot, names, notes_by_part, sung)
        if len(dstarts) != len(src_starts) or any(x != y for x, y in zip(dstarts, src_starts)):
            sys.exit('--display: the closed score\'s bars do not line up with the open score\'s')
        disp, d_all = droot, [n for ns_ in dnotes for n in ns_]
        pid_of = {n['id']: dparts[j].get('id') for j, ns_ in enumerate(dnotes) for n in ns_}
        pairs = [tuple(i for i in sp if i in sung) for sp in staff_parts.values()
                 if len([i for i in sp if i in sung]) == 2]
        staff_pid = {i: dparts[j].get('id') for j, sp in staff_parts.items() for i in sp}
        print(f'display: {os.path.basename(a.display)}, a closed score: ' + ', '.join(
            f'"{" ".join(dnames[j].split())}" = {" + ".join(names[i] for i in sp) or "?"}'
            for j, sp in staff_parts.items()) +
            f'; {fall} of {sum(1 for n in d_all if n["id"] in owners)} notes and rests placed by voice, the '
            'rest matched to the open score')
        for n in d_all:
            for i in owners.get(n['id'], ()):
                (rest_q if n['rest'] else note_q).setdefault(n['id'], []).append(
                    (i, n['mi'], n['on'], n['on'] + n['dur']))
        for i in sung:
            for hid, (mi, q0, q1) in part_windows(dnotes, owners, readers, i).items():
                syl_q.setdefault(hid, []).append((i, mi, q0, q1))
        syl_holder = {(i, hid): hid for hid, ps in readers.items() for i in ps}
        centre = dnotes
    else:
        if a.open:
            pairs = []
        elif a.staves:
            idx = {n.lower(): i for i, n in enumerate(names)}
            pairs = []
            for grp in a.staves.split(','):
                up, lo = (x.strip().lower() for x in grp.split('+'))
                if up not in idx or lo not in idx:
                    sys.exit(f'--staves: unknown part in {grp!r}; parts are {names}')
                pairs.append((idx[up], idx[lo]))
        else:
            pairs = default_pairs(names, sung)
        centre = notes_by_part
    # A rest that fills its bar alone is a bar rest, centred in the bar. Some files write it as a
    # plain whole rest on beat 1, which Verovio sets at the left edge of the bar; mark it as one.
    for ns_ in centre:
        by_bar = {}
        for n in ns_:
            if not n['grace']:
                by_bar.setdefault((n['mi'], n['voice'], n['el'].findtext('staff') or '1'), []).append(n)
        for (mi, _, _), evs in by_bar.items():
            if len(evs) == 1 and evs[0]['rest'] and evs[0]['rel'] == 0 and mi < len(blen) \
                    and evs[0]['dur'] == blen[mi] and not (passes and evs[0]['type'] not in (None, 'whole')):
                evs[0]['el'].find('rest').set('measure', 'yes')
    if not closed:
        disp, owners, syl_holder = display_score(root, parts, notes_by_part, pairs, sung)
        # words printed once for two staves (SKILL.md 7.7): a part whose own syllable is hidden (print-object="no")
        # reads the printed one facing it, the same word at the same moment on another staff, and lights it
        hid = {n['id'] for ns_ in notes_by_part for n in ns_
               if n['lyric'] and any(ly.get('print-object') == 'no' for ly in n['el'].findall('lyric'))}
        shown_at = {}
        for i_, ns_ in enumerate(notes_by_part):
            for n in ns_:
                # the copy drawn, not this note's own: two parts sharing a staff and a word print one of their two
                # copies, so a third part reading the word must be sent to that one, not to the hidden one
                drawn = syl_holder.get((i_, n['id']), n['id'])
                if n['lyric'] and n['id'] not in hid and drawn not in hid:
                    shown_at.setdefault((n['mi'], n['on'], re.sub(r"[^\w']", '', n['lyric'][1]).lower()), drawn)
        by_id = {n['id']: n for ns_ in notes_by_part for n in ns_}
        reread = 0
        for (i_, nid), h in list(syl_holder.items()):
            if h in hid and nid in by_id:
                n = by_id[nid]
                hit = shown_at.get((n['mi'], n['on'], re.sub(r"[^\w']", '', n['lyric'][1] if n['lyric'] else '').lower()))
                if hit is not None:
                    syl_holder[(i_, nid)] = hit
                    reread += 1
        if reread:
            print(f'words printed once: {reread} hidden syllables read from the printed row facing them')
        d_all = [n for ns_ in notes_by_part for n in ns_]
        pair_of = {x: pr for pr in pairs for x in pr}
        staff_pid = {i: (f'PX{pair_of[i][0]}' if i in pair_of else parts[i].get('id')) for i in range(len(parts))}
        pid_of = {n['id']: staff_pid[i] for i, ns_ in enumerate(notes_by_part) for n in ns_}
        mi_of = {n['id']: n['mi'] for n in d_all}
        for i, ns_ in enumerate(notes_by_part):
            if i not in sung:
                continue
            for n in ns_:
                if not n['grace'] and n['dur'] > 0:
                    (rest_q if n['rest'] else note_q).setdefault(n['id'], []).append(
                        (i, n['mi'], n['on'], n['on'] + n['dur']))
            for nid, (q0, q1) in syllable_windows(ns_).items():
                h = syl_holder.get((i, nid))
                if h:
                    syl_q.setdefault(h, []).append((i, mi_of[nid], q0, q1))
        # a unison notehead carries both parts; the lower part's own note id is not printed
        for table in (note_q, rest_q):
            for nid, ps in owners.items():
                if nid in table:
                    have = {w[0] for w in table[nid]}
                    _, mi, q0, q1 = table[nid][0]
                    table[nid] += [(p, mi, q0, q1) for p in ps if p not in have]
    colours = {}                           # the parts sharing staves get the four strongest colours
    for i in [x for pr in pairs for x in pr] + sorted(sung):
        if i in sung and i not in colours:
            colours[i] = palette[len(colours) % len(palette)]
    print('parts: ' + ', '.join(f'{names[i]}{" (sung, " + colours[i] + ")" if i in sung else ""}'
                                 for i in range(len(names))))
    if not closed:
        print('staves: ' + ('open score' if not pairs else
                            ', '.join(f'{names[u_]} + {names[l_]}' for u_, l_ in pairs)))
    if passes:
        if closed:
            sys.exit('--passes: for an open score only (one part per staff)')
        syl_q, syl_holder = {}, {}
        for i in sung:
            mi_of_ = {n['id']: n['mi'] for n in notes_by_part[i]}
            for n in notes_by_part[i]:
                for ln in verse_lyrics(n['el']):
                    syl_holder[(i, f"{n['id']}@{ln}")] = f"{n['id']}@{ln}"
            for (nid, ln), (q0, q1) in verse_windows(notes_by_part[i]).items():
                syl_q[f'{nid}@{ln}'] = [(i, mi_of_[nid], q0, q1)]
    index_syl_holder(syl_holder)
    ext_expected = []
    if closed:
        # a closed display file given ready-made: its own melisma lines (it is the page) are checked on the engraving
        # (a hidden copy, words written once, reads the printed syllable at its moment: SKILL.md 7.7)
        norm_ = lambda n: re.sub(r"[^\w']", '', n['lyric'][1]).lower() if n['lyric'] else ''
        shown_ = {}
        for j, ns_ in enumerate(dnotes):
            for n in ns_:
                if n['lyric'] and any(l.get('print-object') != 'no' for l in n['el'].findall('lyric')):
                    shown_.setdefault((n['mi'], n['on'], norm_(n)), n['id'])
        held_ = {(j, n['id']): shown_[(n['mi'], n['on'], norm_(n))] for j, ns_ in enumerate(dnotes) for n in ns_
                 if n['lyric'] and (n['mi'], n['on'], norm_(n)) in shown_}
        _, ext_expected = extender_problems(dnotes, {j for j, ns_ in enumerate(dnotes) if any(n['lyric'] for n in ns_)},
                                            disp, held_, [' '.join(n_.split()) for n_ in dnames])
    else:
        bad, ext_expected = extender_problems(notes_by_part, sung, disp, syl_holder, names)
        print('check, extenders: ' + (f'{len(bad)} printed melisma line(s) missing or ending elsewhere on the shown '
                                      'score:\n   ' + '\n   '.join(bad[:20]) if bad else
                                      'every melisma line of the file is on the shown score, ending where it ends'))

    if passes:
        ext_expected = verse_extenders(notes_by_part, sung, names)

    # each sung part's pulse: the coarsest note value that 95% of the bars it sings keep to
    # (every note starting and lasting a whole number of them; tuplets aside). A piece in
    # eighths with one bar of sixteenths pulses in eighths. A rest's bar fills in jumps of this
    # length counted from the barline, so the pulse shows, the way a sung note lights up
    pulse = {}
    for i in sung:
        bars_ = {}
        for n in src_notes[i]:
            if not n['grace'] and not n['tmod'] and n['dur'] > 0:
                bars_.setdefault(n['mi'], []).append(n)
        sung_bars = [ns_ for ns_ in bars_.values() if any(not n['rest'] for n in ns_)]
        pulse[i] = Fr(1, 8)
        for u_ in (Fr(4), Fr(2), Fr(1), Fr(1, 2), Fr(1, 4), Fr(1, 8)):
            fits = sum(all(n['rel'] % u_ == 0 and n['dur'] % u_ == 0 for n in ns_) for ns_ in sung_bars)
            if sung_bars and fits >= 0.95 * len(sung_bars):
                pulse[i] = u_
                break
        if a.pulse:
            pulse[i] = Fr(4, a.pulse)
    note_name = {Fr(4): 'whole', Fr(2): 'half', Fr(1): 'quarter', Fr(1, 2): 'eighth', Fr(1, 4): 'sixteenth',
                 Fr(1, 8): '32nd'}
    print('rest bars jump in: ' + ', '.join(f'{names[i]} {note_name.get(pulse[i], str(pulse[i]) + " quarter")}s'
                                             for i in sorted(sung)))

    spoken_at = set()                      # (syllable key, score second) of words spoken alone: lit in every view

    def unroll(table, words=False):
        """{id: [(part, bar, q0, q1)]} -> {id: [(part, s0, s1, q0, q1, bar)]}, once per playing."""
        out = {}
        for k, ws in table.items():
            for p_, mi, q0, q1 in ws:
                for pas, (s0, s1) in enumerate(times_of(mi, q0, q1), 1):
                    if passes:
                        tk_ = passes.talk(pas, q0)
                        if words:
                            if passes.line(p_, mi, pas, q0) != int(k.partition('@')[2]):
                                continue
                            if tk_:                       # the last word ends where the speech does
                                s1 = min(s1, s0 + float(usec(tk_[3]) - usec(q0)))
                                spoken_at.add((k, s0))
                        elif tk_:
                            continue                      # nobody sings here on this pass
                    out.setdefault(k, []).append((p_, s0, s1, q0, q1, mi))
        return out
    note_s, rest_s, syl_s = unroll(note_q), unroll(rest_q), unroll(syl_q, True)

    def steps(part, s0, s1, q0, q1, mi):
        """Score seconds where a rest's bar jumps: the end of each pulse inside the rest."""
        m0, u_ = src_starts[mi], pulse[part]
        k = (q0 - m0) // u_ + 1
        out = []
        while m0 + k * u_ < q1:
            out.append(s0 + float(m0 + k * u_ - q0) / float(q1 - q0) * (s1 - s0))
            k += 1
        return tuple(out) + (s1,)

    # where things are on the page, in written quarters: for the rest bars' time -> x maps, and
    # which screen each bar is on
    d_mi = {n['id']: n['mi'] for n in d_all}
    x_q = {n['id']: float(n['on']) for n in d_all if not n['grace'] and not (
        n['rest'] and (n['el'].find('rest').get('measure') == 'yes' or n['type'] in (None, 'whole') and n['rel'] == 0))}
    bar_end = {n['id']: float(src_starts[n['mi']] + blen[n['mi']]) for n in d_all if n['mi'] < len(blen)}
    last_on_q = {}
    for n in d_all:
        if not n['grace'] and not n['rest']:
            last_on_q[n['mi']] = max(last_on_q.get(n['mi'], n['on']), n['on'])

    # engrave
    import verovio
    install_smufl_font()
    z = 72.0 / a.staff_px
    band = int(round(0.045 * H))
    opts = {'pageWidth': int(W * z), 'pageHeight': int(H * z), 'scale': 100,
            'pageMarginTop': int((band + 0.01 * H) * z), 'pageMarginBottom': int((credit.STRIP / 1080 + 0.005 if CREDIT else 0.02) * H * z),
            'pageMarginLeft': int(0.02 * W * z), 'pageMarginRight': int(0.02 * W * z),
            'breaks': 'auto', 'header': 'none', 'footer': 'none', 'adjustPageHeight': False,
            'justifyVertically': False, 'lyricSize': 5.0, 'spacingSystem': 10, 'svgViewBox': False,
            # ties need room (SKILL.md 7.2): Verovio's default drew one bar's tied seconds 0.9 and 0.4 staff
            # spaces long, squashed arcs; 5 (MEI half-spaces) spaces the notes for 2.35 and 1.75
            'tieMinLength': 5.0}
    k = mark_accidentals(disp)
    print('check, accidentals: ' + (f'{k} the file leaves to the reader, written out for the video' if k else
                                     'the file writes every one the page needs'))
    k = anchor_octave_shifts(disp)
    if k:
        print(f'octave lines: {k} start/stop marks moved onto the note they belong to, for Verovio')
    # every lyric line stops where its melisma does (SKILL.md 7.6): verify.py's check 14, on what is shown
    dsp = {sp.get('id'): (sp.findtext('part-name') or sp.get('id')).strip() for sp in disp.iter('score-part')}
    # which notes sing words of their own: the open score whose words are shown (a closed display file
    # given ready-made has none beside it, and verify.py --original checks that one)
    src_names = [(sp.findtext('part-name') or '').strip() for sp in root.iter('score-part')]

    def sung_on(p):                        # only the parts sharing that staff (a soloist is not the tenors)
        return frozenset() if closed or passes else sung_positions(root, parts_on(dsp.get(p.get('id'), ''), src_names))
    bad = [f"{dsp.get(p.get('id'), p.get('id'))} voice {v} line {num}: the line from {t!r} (bar {mn}) runs on to "
           f"bar {last}, {why}" for p in disp.findall('part') for mn, v, num, t, last, why in lyric_line_runs(p, sung_on(p))]
    if bad:
        sys.exit('lyric lines that run on past their melisma in the score shown (SKILL.md 7.6):\n   ' + '\n   '.join(bad))
    print('check, lyric lines: every one stops where its melisma does' +
          (' (past rests only: each verse has its own words)' if passes else '' if not closed else
           ' (past rests only: a closed display file has no open score beside it)'))
    tk = verovio.toolkit()
    tk.setOptions(opts)
    if not tk.loadData(etree.tostring(disp).decode()):
        sys.exit('verovio could not read the closed score')
    wrong = pitch_readback(tk)
    if wrong:
        sys.exit('notes that read on the page as a pitch they do not sound (bar, staff, reads, sounds):\n   ' +
                 '\n   '.join(f'{b} staff {n}: reads {r}, sounds {s}' for b, n, _, r, s in wrong))
    print('check, pitch readback: every note reads on the page as the pitch it sounds')
    base_mei = tk.getMEI()
    # words printed above the staff: Verovio reads no placement from a MusicXML lyric, but honours
    # it on an MEI verse (@place). The note ids survive the trip, and a verse's @n is its lyric number
    # every verse names its line in the SVG (a class "vn<n>"), for a note printing its word on two lines
    _rm = etree.fromstring(base_mei.encode())
    for vv in _rm.iter('{http://www.music-encoding.org/ns/mei}verse'):
        vv.set('type', 'vn' + (vv.get('n') or '1'))
    k, twice = caesuras_above(_rm)
    if k:
        print(f'check, caesuras: {k} drawn, each above its staff' + (f'; {twice} second copies of a shared staff\'s left out' if twice else ''))
    k, bad_nc = no_chord_harms(disp, _rm)
    print('check, chord symbols: ' + (f'{k} "N.C." drawn as printed' if k else 'no "N.C."') +
          (f'; NOT matched to a drawn symbol: {bad_nc}' if bad_nc else ''))
    k = met_glyphs(_rm)
    if k:
        print(f'note symbols in words (\u2669 and the like): {k}, drawn from the music font')
    base_mei = etree.tostring(_rm).decode()
    above = {(n_.get('id'), ly.get('number') or '1') for n_ in disp.iter('note') for ly in n_.findall('lyric')
             if ly.get('placement') == 'above' and n_.get('id')}
    if above:
        M_, X_ = '{http://www.music-encoding.org/ns/mei}', '{http://www.w3.org/XML/1998/namespace}id'
        rm = etree.fromstring(base_mei.encode())
        k_ = 0
        for el in rm.iter(M_ + 'note', M_ + 'chord'):
            # a chord's verses sit under the <chord>, not its notes: take any member's placement
            ids = [el.get(X_)] + ([m_.get(X_) for m_ in el.iter(M_ + 'note')] if el.tag == M_ + 'chord' else [])
            for vv in el.findall(M_ + 'verse'):
                if any((i_, vv.get('n') or '1') in above for i_ in ids):
                    vv.set('place', 'above')
                    k_ += 1
        base_mei = etree.tostring(rm).decode()
        print(f'words above the staff: {k_} syllables, as printed')
    layouts = {}

    # --lane: a divided part with a track per division (SKILL.md Step 10): in a chord of that part holding two or
    # more pitches the "upper" video lights only its top note and the "lower" video only its bottom note; the other
    # notes (with their ties) are drawn as not this singer's, grey and never lit. Where the part sings one note,
    # every lane lights it. The view is cached per (part, lane), so the two videos get their own screens.
    lane_map = {}
    for spec in a.lane:
        k_, _, v_ = spec.rpartition('=')
        if v_.strip().lower() not in ('upper', 'lower') or not k_.strip():
            sys.exit(f'--lane {spec!r}: "<section and suffix as in the mp3 name>=upper|lower", e.g. "Tenor 1 1a=upper"')
        lane_map[k_.strip().lower()] = v_.strip().lower()
    note_at = {n['id']: (n['mi'], n['rel'], n['midi']) for ns_ in (dnotes if closed else notes_by_part) for n in ns_
               if not n['rest'] and not n['grace'] and n['midi'] is not None}
    lane_cache = {}
    numbers_d = [m.get('number') for m in src_parts[0].findall('measure')]

    def lane_of(mp3):
        """'upper' / 'lower' for an mp3 named as a division of a section ('(Tenor 1) 1a predominant') listed in --lane"""
        if not mp3 or not lane_map:
            return None
        m_ = re.search(r' - \((.+?)\) (\S+) (?:predominant-left|predominant|part-left)', os.path.basename(mp3))
        if not m_:
            return None
        for k_ in (f'{m_.group(1)} {m_.group(2)}', f'{m_.group(1)}{m_.group(2)}'):
            if k_.lower() in lane_map:
                return lane_map[k_.lower()]
        return None

    def lane_chords(view, lane):
        """(ids of view's divided-chord notes that are not this lane's, [(bar index, this lane's id, other ids)])"""
        if (view, lane) not in lane_cache:
            groups = {}
            for nid, ps in owners.items():
                if view in ps and nid in note_at:
                    mi_, rel_, m_ = note_at[nid]
                    groups.setdefault((mi_, rel_), []).append((m_, nid))
            other, chords = set(), []
            for (mi_, rel_), g in sorted(groups.items()):
                if len({m_ for m_, _ in g}) > 1:
                    keep = max(m_ for m_, _ in g) if lane == 'upper' else min(m_ for m_, _ in g)
                    oth = {nid for m_, nid in g if m_ != keep}
                    other |= oth
                    chords.append((mi_, next(nid for m_, nid in g if m_ == keep), sorted(oth)))
            lane_cache[(view, lane)] = (other, chords)
        return lane_cache[(view, lane)]

    def owners_for(view, lane):
        if not lane:
            return owners
        other = lane_chords(view, lane)[0]
        return {nid: (ps - {view} if nid in other else ps) for nid, ps in owners.items()}

    def layout(view, lane=None):
        """The screens for one view. Staves empty for a whole system are hidden, as in a printed
        score (Verovio does this for MEI with <scoreDef optimize="true">, not for MusicXML, and
        keeps the note ids); in one part's own video its staff is never hidden, so its rests
        stay on screen to be lit."""
        if (view, lane) in layouts:
            return layouts[(view, lane)]
        owners = owners_for(view, lane)          # --lane: the other notes of this part's divided chords are not its own
        _SYL_SVG.clear()
        mei = base_mei
        if not a.no_condense:
            M = '{http://www.music-encoding.org/ns/mei}'
            r = etree.fromstring(re.sub(r'<scoreDef ', '<scoreDef optimize="true" ', mei, count=1).encode())
            if view != 'all':
                pid = staff_pid.get(view)
                sd = next((d for d in r.iter(M + 'staffDef')
                           if d.get('{http://www.w3.org/XML/1998/namespace}id') == pid), None)
                for st in (r.iter(M + 'staff') if sd is not None else []):
                    if st.get('n') == sd.get('n') and st.find('.//' + M + 'note') is None \
                            and st.find('.//' + M + 'chord') is None:
                        # an invisible whole note keeps the staff; a second layer would push the
                        # rests off their usual lines, so pin them there (a whole rest hangs from the
                        # fourth line, loc 6; the rest sit on the middle line, loc 4). A bar of rest
                        # is an <mRest> or, from some files, a plain whole <rest>
                        for mr in st.iter(M + 'mRest'):
                            mr.set('loc', '6')
                        for rr in st.iter(M + 'rest'):
                            rr.set('loc', '6' if rr.get('dur') in ('1', 'breve', 'long') else '4')
                        ly = etree.SubElement(st, M + 'layer', n='9')
                        etree.SubElement(ly, M + 'note', dur='1', oct='4', pname='c', visible='false')
            mei = etree.tostring(r).decode()
        t = verovio.toolkit()
        t.setOptions(opts)
        if not t.loadData(mei):
            sys.exit('verovio could not re-read the score as MEI')
        if not a.no_condense:
            # a rehearsal mark or tempo on a staff that is hidden on its system (empty there) is drawn at the system's
            # first bar (a TTBB+solo's marks B and D over an empty Solo staff): put it on the first staff with a note
            # in its bar, which is never hidden, and engrave again; marks on a staff that is shown stay where they are
            M, X = '{http://www.music-encoding.org/ns/mei}', '{http://www.w3.org/XML/1998/namespace}id'
            drawn = set(re.findall(r'<g id="([^"]+)" class="staff', ''.join(
                t.renderToSVG(p_) for p_ in range(1, t.getPageCount() + 1))))
            r2, moved = etree.fromstring(mei.encode()), 0
            for ce in list(r2.iter(M + 'reh')) + list(r2.iter(M + 'tempo')):
                ms_ = ce.getparent()
                if ms_ is None or ms_.tag != M + 'measure':
                    continue
                st_ = {st.get('n'): st for st in ms_.findall(M + 'staff')}
                own = st_.get((ce.get('staff') or '1').split()[0])
                if own is None or own.get(X) in drawn:
                    continue
                busy = [n_ for n_, st in st_.items() if st.find('.//' + M + 'note') is not None
                        or st.find('.//' + M + 'chord') is not None]
                if busy:
                    ce.set('staff', busy[0])
                    moved += 1
            if moved:
                mei = etree.tostring(r2).decode()
                t = verovio.toolkit()
                t.setOptions(opts)
                t.loadData(mei)
        # whose each tie and slur is: from the notes the MEI says it starts and ends on (the SVG
        # keeps the MEI ids). A tie is its notes' part's; a slur starting or ending on a chord
        # that two parts share is both parts'
        M, X = '{http://www.music-encoding.org/ns/mei}', '{http://www.w3.org/XML/1998/namespace}id'
        rr = etree.fromstring(mei.encode())
        chord_of = {}
        for ch in rr.iter(M + 'chord'):
            mem = [nn.get(X) for nn in ch.iter(M + 'note')]
            for nn in mem:
                chord_of[nn] = mem
        ctrl = {}
        d_end = {n['id']: (n['mi'], n['on'] + n['dur']) for n in d_all}

        def staff_sung(nid):
            # the parts on the fermata's own staff: the tenors' hold is not the basses'
            return {i for i, pid in staff_pid.items() if pid == pid_of.get(nid)}
        ferm_end = {}
        for i_, ns_ in enumerate(notes_by_part):
            for n in ns_:
                if i_ in sung and n['el'].find('.//fermata') is not None:
                    ferm_end.setdefault((n['mi'], n['on'] + n['dur']), set()).add(i_)
        for ch in rr.iter(M + 'chord'):
            chord_of[ch.get(X)] = [nn.get(X) for nn in ch.iter(M + 'note')]
        for tag in ('tie', 'slur', 'fermata'):
            for e in rr.iter(M + tag):
                st, en = (e.get('startid') or '').lstrip('#'), (e.get('endid') or '').lstrip('#')
                ends = [st, en] if tag == 'tie' else chord_of.get(st, [st]) + chord_of.get(en, [en])
                # a fermata is black in a part's own video only where it sits on that part's note or
                # rest (grey over everyone else's, like their notes)
                own = set().union(*[owners.get(i, set()) for i in ends if i])
                k_ = next((i for i in [st] + chord_of.get(st, []) if i in d_end), None)
                if tag == 'fermata' and k_:
                    # and every part holding its own fermata to the same moment (a bar rest's
                    # fermata, left out on the closed staff where it would stack over this one)
                    own |= ferm_end.get(d_end[k_], set()) & staff_sung(k_)
                ctrl[e.get(X)] = (tag, st, en, own)
        # a staff's own markings (words such as a piano's "slow down", dynamics, hairpins) are the
        # parts on that staff: grey in the video of a part that is not, like that staff's notes.
        # Tempo marks are everyone's and stay black
        staff_own = {}
        for stf in rr.iter(M + 'staff'):
            got = staff_own.setdefault(stf.get('n'), set())
            for nn in list(stf.iter(M + 'note')) + list(stf.iter(M + 'rest')) + list(stf.iter(M + 'mRest')):
                got |= owners.get(nn.get(X), set())
        for tag in ('dir', 'dynam', 'hairpin'):
            for e in rr.iter(M + tag):
                own = set().union(*[staff_own.get(n_, set()) for n_ in (e.get('staff') or '').split()])
                if passes and tag == 'dir' and e.get('staff') == '1' and e.get('place') != 'below':
                    own = set(sung)
                ctrl[e.get(X)] = (tag, '', '', own)
        # every other mark of a staff (arpeggios, pedal marks, ornaments, octave lines, glissandi, breath marks, chord
        # symbols ...): its notes' parts, else its staff's, so it is grey with them in a part's own video (an arpeggio
        # stayed black on a grey piano). Rehearsal marks and tempo are everyone's
        for ms_ in rr.iter(M + 'measure'):
            for e in ms_:
                if not isinstance(e.tag, str) or e.get(X) in ctrl or e.tag in (M + 'staff', M + 'reh', M + 'tempo'):
                    continue
                refs = [r_.lstrip('#') for a_ in ('startid', 'endid', 'plist') for r_ in (e.get(a_) or '').split()]
                ids_ = [i_ for r_ in refs for i_ in chord_of.get(r_, [r_])]
                own = set().union(*[owners.get(i_, set()) for i_ in ids_]) if ids_ else set()
                if not own:
                    own = set().union(*[staff_own.get(n_, set()) for n_ in (e.get('staff') or '').split()])
                ctrl[e.get(X)] = (e.tag.split('}')[1], '', '', own)
        svgs = [t.renderToSVG(p) for p in range(1, t.getPageCount() + 1)]
        scoops_ = {n_.get('id') for n_ in disp.iter('note') if n_.find('.//scoop') is not None}
        if passes or scoops_:
            brk = {cid for cid, c_ in ctrl.items() if c_[0] == 'fermata'} if a.bracket_fermatas else set()
            svgs, n_sc, n_fb = draw_scoops(svgs, scoops_, brk)
            print(f'check, scoops ({"every part" if view == "all" else names[view]}): {n_sc} drawn of {len(scoops_)} in the '
                  f'file; {n_fb} fermata(s) in brackets')
        if ext_expected:
            svgs, n_dr, n_add, n_miss, coll, n_nl = fix_extenders(svgs, ext_expected)
            # the check: every line, read back from the finished pages, ends at its last notehead (or short of
            # a listed collision)
            _, n_ok, n_bad, n_miss2, _, _ = fix_extenders(svgs, ext_expected)
            print(f'check, extenders drawn ({"every part" if view == "all" else names[view]}): {len(ext_expected)} melisma '
                  f'line(s) of the file on {n_dr + n_add + n_nl + len(n_miss)} printed syllable(s); Verovio had {n_dr} right, '
                  f'{n_add} drawn or set to end at their last notehead, {n_nl} with no length left after the word; '
                  f'read back: {n_ok} right, {n_bad} wrong' +
                  (f'; NOT on the picture: ' + '; '.join(n_miss[:12]) if n_miss else '') +
                  (f'; stopped short of the next word (collisions): ' + '; '.join(
                      f'{c[0]} (screen {c[1] + 1})' for c in coll) if coll else ''))
            n_m, e_bad, n_br = extender_ends(svgs, ext_expected)
            print(f'check, extender ends ({"every part" if view == "all" else names[view]}): {n_m} line(s) measured, '
                  + (f'{len(e_bad)} NOT ending at their last notehead: ' + '; '.join(
                      f'{w_} (screen {s_}, {o_})' for w_, s_, o_ in e_bad[:12]) if e_bad else
                     'each ends at its last notehead') + f'; {n_br} run over a system break')
        svgs, br_ = place_breaths(svgs)
        if br_:
            tight = [f'screen {s_} ({c_:+.2f} sp)' for s_, c_ in br_ if c_ < 0.1]
            print(f'check, breath marks ({"every part" if view == "all" else names[view]}): {len(br_)} placed in the gap '
                  f'before the next note, clearance each side {min(c_ for _, c_ in br_):.2f}-{max(c_ for _, c_ in br_):.2f} '
                  f'staff spaces' + (f'; under 0.1 sp: ' + ', '.join(tight) if tight else ''))
        # a screen whose systems run past its bottom edge loses its lowest staves (seven voices and a keyboard at the
        # default staff size cut the LH off, and nothing said so): ink in the bottom 1% of a screen, where the margin
        # should be, stops the run
        cut = []
        for p_, sv_ in enumerate(svgs):
            im = render_png(sv_.encode(), W // 4, H // 4)
            if (im[-max(2, H // 400):] < 128).any():
                cut.append(p_ + 1)
        if cut:
            sys.exit(f'screens {cut} of the {"all-parts" if view == "all" else names[view]} view run off the bottom: '
                     f'try a smaller --staff-px (now {a.staff_px:.0f})')
        if view != 'all':
            # a part's own video shows its staff in every bar, so a resting singer sees the rests go by (a
            # deletion once let it be hidden as an empty staff where the page prints only a soloist's)
            M_, X_ = '{http://www.music-encoding.org/ns/mei}', '{http://www.w3.org/XML/1998/namespace}id'
            rr_ = etree.fromstring(mei.encode())
            sd_ = next((d for d in rr_.iter(M_ + 'staffDef') if d.get(X_) == staff_pid.get(view)), None)
            drawn_ = set(re.findall(r'<g id="([^"]+)" class="staff', ''.join(svgs)))
            gone = [ms_.get('n') for ms_ in rr_.iter(M_ + 'measure') for st in ms_.findall(M_ + 'staff')
                    if sd_ is not None and st.get('n') == sd_.get('n') and st.get(X_) not in drawn_]
            if sd_ is None or gone:
                sys.exit(f'{names[view]}\'s own view does not show its staff in bars {gone[:12] or "(staff not found)"}')
        pages = [Page(svgs[p - 1], W, H, owners, syl_holder, colours, [view], names, int(band * 0.62),
                      x_q, bar_end, ctrl)
                 for p in range(1, t.getPageCount() + 1)]
        bar_page = {}                            # which screen each written bar is on
        for pi_, pg in enumerate(pages):
            for i in pg.ids_on_page:
                if i in d_mi:
                    bar_page.setdefault(d_mi[i], pi_)
        print(f'engraved for {"every part" if view == "all" else names[view]}: {len(pages)} screens of '
              f'{W}x{H}, staff {a.staff_px:.0f} px')
        nud = sum(p_.nudged for p_ in pages)
        if nud:
            print(f'   {nud} syllables moved right to clear the word before them on their line')
        layouts[(view, lane)] = (pages, bar_page, ctrl)
        return layouts[(view, lane)]

    jobs = []
    for mp3 in a.mp3s:
        f = featured_of(mp3, names, part_map)
        if f is not None and f not in sung:
            sys.exit(f'{mp3}: {names[f]} has no lyrics in the score')
        out_dir = a.out or os.path.dirname(os.path.abspath(mp3))
        base = os.path.splitext(os.path.basename(mp3))[0]
        jobs.append((mp3, 'all' if f is None else f, os.path.join(out_dir, base)))
    if not a.mp3s:                 # no audio yet: the all-parts view, and each --view part's own
        title, out_dir = title_of(a)
        jobs.append((None, 'all', os.path.join(out_dir, f'{title} - nominal')))
        for v in a.view:
            f = featured_of(f'{title} - ({v}) predominant.mp3', names, part_map)
            if f not in sung:
                sys.exit(f'--view {v}: {names[f]} has no lyrics in the score')
            jobs.append((None, f, os.path.join(out_dir, f'{title} - ({v}) nominal')))

    numbers = [m.get('number') for m in src_parts[0].findall('measure')]
    bar_sec = [(usec(us), numbers[mi]) for mi, us in ubars]

    def clock(t):
        mm, _, ss = str(t).rpartition(':')
        return (float(mm) * 60 if mm else 0.0) + float(ss)

    def moment_sec(spec, what):
        """'BAR', 'BAR@PASS', 'BAR+BEAT' or 'BAR+BEAT@PASS' -> score seconds in played order. A bar played more
        than once must name its pass: each pass of a repeat (or of a D.S./D.C. return) is timed on its own, and a
        bare bar number silently meant the first pass (SKILL.md Step 10, "Every pass of a repeat is timed on its own")."""
        m_ = re.fullmatch(r'\s*([^+@\s]+)\s*(?:\+\s*([0-9./]+))?\s*(?:@\s*(\d+))?\s*', spec)
        if not m_:
            sys.exit(f'{what}: cannot read {spec!r} (BAR, BAR+BEAT, BAR@PASS or BAR+BEAT@PASS)')
        num, beat, pas = m_.group(1), m_.group(2), m_.group(3)
        mis = [i for i, n_ in enumerate(numbers) if str(n_) == num]
        if not mis:
            sys.exit(f'{what}: no bar {num}')
        mi = mis[0]
        plays = occ.get(mi, [])
        if not plays:
            sys.exit(f'{what}: bar {num} is never played (a skipped ending?)')
        if pas is None and len(plays) > 1:
            sys.exit(f'{what}: bar {num} is played {len(plays)} times; name the pass ({num}@1 .. {num}@{len(plays)}): '
                     f'every pass is timed on its own')
        k = int(pas or 1)
        if not 1 <= k <= len(plays):
            sys.exit(f'{what}: bar {num} is played {len(plays)} time(s), not {k}')
        q = Fr(beat).limit_denominator(96) if beat else Fr(0)
        if not 0 <= q < blen[mi]:
            sys.exit(f'{what}: beat {beat} is outside bar {num} ({float(blen[mi]):g} quarters)')
        return float(usec(plays[k - 1] + q))

    # pins: moments with measured audio times; between two pins the lights move in proportion
    pin_specs = [(p_.split('=', 1)[0].strip(), clock(p_.split('=', 1)[1]), f'--pin {p_}') for p_ in a.pin]
    if a.pins:
        for row in json.load(open(a.pins)):
            bar_, beat_, pas_, sec_ = row
            pin_specs.append((f'{bar_}+{beat_}@{pas_}', float(sec_), f'--pins {os.path.basename(a.pins)} {row}'))
    pins = sorted((moment_sec(sp, what), t_, sp) for sp, t_, what in pin_specs)
    for (s1_, t1_, sp1), (s2_, t2_, sp2) in zip(pins, pins[1:]):
        if s2_ - s1_ < 1e-6:
            sys.exit(f'pins {sp1} and {sp2} name the same moment')
        if t2_ - t1_ < 0.02:
            sys.exit(f'pins {sp1} at {t1_:.3f} s and {sp2} at {t2_:.3f} s: the later moment must come at least 20 ms '
                     f'after the earlier one')
    # each pass of a repeated stretch: pinned or not (a warning when some passes are and others are not)
    rep = [(mi, k_) for mi, plays in occ.items() if len(plays) > 1 for k_ in range(len(plays))]
    if rep:
        def pass_span(mi, k_):
            s0_ = float(usec(occ[mi][k_]))
            return s0_, float(usec(occ[mi][k_] + blen[mi]))
        pinned = {(mi, k_) for mi, k_ in rep
                  if any(pass_span(mi, k_)[0] - 1e-6 <= s_ < pass_span(mi, k_)[1] - 1e-6 for s_, _, _ in pins)}
        bars_rep = sorted({mi for mi, _ in rep})
        summary = []
        for mi in bars_rep:
            got = [k_ + 1 for k_ in range(len(occ[mi])) if (mi, k_) in pinned]
            summary.append((numbers[mi], len(occ[mi]), got))
        if a.mp3s:
            if not pins:
                print(f'warning: {len(bars_rep)} written bars are played more than once and no pass is pinned: their '
                      f'passes are timed by the fit alone (SKILL.md Step 10, "Every pass of a repeat is timed on its own": measure and pin every pass)')
            else:
                half = [f'bar {n_} passes {g}' for n_, cnt, g in summary if g and len(g) < cnt]
                none = [str(n_) for n_, cnt, g in summary if not g]
                print(f'pins: {len(pins)}; repeated bars pinned in every pass: '
                      f'{sum(1 for n_, cnt, g in summary if len(g) == cnt)} of {len(summary)}')
                if half:
                    print('warning: repeated bars pinned in some passes only: ' + '; '.join(half))
                if none and any(g for _, _, g in summary):
                    print('warning: repeated bars with no pin in any pass: ' + ', '.join(none))

    def lyric_videos(T, view, mp3, stem):
        """The lyric sheet's video for this mp3 (16:9), lit by this video's timing: every
        syllable of every part, at every time its bar is played; the last ones held, as the score video's
        are, until the sound stops."""
        import lyric_sheet
        LS = lyric_sheet.Sheet(lyric_plan, colours={names[i]: c for i, c in colours.items()})
        LS.credit = CREDIT
        if len(LS.W.numbers) != len(src_starts) or [n_ for n_ in LS.W.names if n_ not in LS.colours]:
            sys.exit(f'lyric sheet: {LS.plan["lyrics"]} does not match the score: {len(LS.W.numbers)} bars '
                     f'against {len(src_starts)}, sung parts {LS.W.names} against {names}')
        lw = lyric_sheet.windows(LS, lambda mi, q0, q1: [(float(T(s0)), float(T(s1)))
                                                         for s0, s1 in times_of(mi, q0, q1)],
                                 last_audio=min(T.last_audio, T.dur))
        feat = None
        if view != 'all':
            feat = next((n for n in LS.W.names if n.lower() == names[view].lower()), None)
            if feat is None:
                sys.exit(f'lyric sheet: no part {names[view]!r} in {LS.plan["lyrics"]}')
        lbars = [(float(T(s0)), n_) for s0, n_ in bar_sec]
        lyric_sheet.video(LS, lw, lbars, mp3, stem + ', lyrics.mp4', featured=feat, crf=a.crf)

    for mp3, view, stem in jobs:
        lane = lane_of(mp3) if view != 'all' else None
        lane_other = lane_chords(view, lane)[0] if lane else set()
        if lane:
            ch_ = lane_chords(view, lane)[1]
            print(f'lane: {os.path.basename(mp3)} lights the {lane} note of {names[view]}\'s divided chords '
                  f'({len(ch_)} chords, bars {", ".join(sorted({str(numbers_d[mi_]) for mi_, _, _ in ch_}, key=lambda x: int(x) if x.isdigit() else 0))}); '
                  f'the other note is grey')
        if not a.lyrics_only:
            pages, bar_page, ctrl = layout(view, lane)
        if a.proof and view == 'all' and not a.lyrics_only:
            from PIL import Image
            os.makedirs(a.proof, exist_ok=True)
            nums = [m.get('number') for m in src_parts[0].findall('measure')]
            for p_ in range(len(pages)):
                bars = sorted(mi for mi, pg in bar_page.items() if pg == p_)
                pages[p_].raster()
                fn = os.path.join(a.proof, f'screen {p_ + 1} bars {nums[bars[0]]}-{nums[bars[-1]]}.png')
                Image.fromarray(pages[p_].base['all']).save(fn)
                print(f'   proof screen: {os.path.basename(fn)}')
        if mp3 is None and not a.stills:
            continue                     # no audio: the proof screens were the whole job
        ref, why = timing_source(mp3) if mp3 else (None, '')
        T = Timing(ref, pitched, first_score, breaks) if mp3 else \
            Nominal(float(usec(ubars[-1][1] + blen[ubars[-1][0]])))
        # hand-measured downbeats overrule the fit for the stretch between fermatas that holds them:
        # where the pitch alignment has too little to hold on to (a repeated piano figure, held
        # chords, few onsets) the fitted hold can come out seconds wrong, and even negative
        for an in a.anchor:
            num, t = an.split('=', 1)
            t_audio = clock(t)
            s0 = moment_sec(num.strip(), f'--anchor {an}')
            j = int(np.searchsorted(T.breaks, s0, side='right'))
            # an anchor that is not at the start of its stretch starts a stretch of its own there:
            # playback can lose time with no fermata to show for it (a TTBB with piano ran 0.37 s
            # late from a bar rest ending on a double barline, halfway through a 128-bar stretch)
            start = T.breaks[j - 1] if j else min(T.so)
            new = ''
            if s0 - start > 1e-6 and not (j == 0 and s0 <= min(T.so) + 1e-6):
                T.breaks = np.insert(T.breaks, j, s0)
                T.cum = np.insert(T.cum, j + 1, T.cum[j])
                T.hand.add(float(s0))
                j += 1
                new = ', a new stretch from there'
            T.cum[j] = t_audio - float(T.straight(s0))
            T.steps = [float(v) for v in np.diff(T.cum)]
            print(f'   anchored: bar {num} at {t}, by hand (stretch {j + 1} of {len(T.breaks) + 1}{new})')
        # a stretch with no onsets to fit (after the last fermata: only the final note's end) holds
        # nothing of its own and keeps the offset before it. Left at the fit's value it did not follow
        # an anchor: bar 76's lights ended 6 s before they began, and the last bar never lit
        for j in range(1, len(T.cum)):
            lo_ = T.breaks[j - 1]
            hi_ = T.breaks[j] if j < len(T.breaks) else np.inf
            if float(lo_) in T.hand:
                continue                          # a hand anchor stands (a piano-only last bar was undone here)
            if not ((T.so >= lo_ - 2e-3) & (T.so < hi_)).any():     # onsets are rounded to the ms
                T.cum[j] = T.cum[j - 1]
        T.steps = [float(v) for v in np.diff(T.cum)]
        if ref != mp3:
            T.x = decode(mp3)                            # the audio check below is against this mp3
        if pins and mp3:
            T = Pinned(T, pins)
        def bar_at(t_audio):
            # the bar whose downbeat the lights reach by then: through every hold and anchor, not the
            # straight line (which put an anchor at bar 2 down as "bar 1", one at 153 as "bar 156")
            cur = bar_sec[0][1]
            for s0, num in bar_sec:
                if float(T(s0)) <= t_audio + 1e-3:
                    cur = num
            return cur
        if mp3: save_times(mp3, ref, a, T, ubars, lambda uq: beats_to_sec(uq, utempos), blen, numbers)
        T.report(bar_at, f'{os.path.basename(mp3 or "no mp3")} -> {"every part" if view == "all" else names[view]}')
        if why:
            print(f'   {why}')
        if a.lyrics_only:
            lyric_videos(T, view, mp3, stem)
            continue
        # page turns (audio seconds), in the order the bars are played: a repeat turns back.
        # Up to --lead s before the next screen's first bar, never before the last note on the old
        # screen has begun
        turns, pages_at, prev, visits = [], [], None, []
        for k, (mi, us) in enumerate(ubars):
            pg_ = bar_page.get(mi)
            back_ = passes and k and mi <= ubars[k - 1][0]     # a D.C. to a bar on the same screen: its words change
            if pg_ is None or pg_ == prev and not back_:
                if passes and pages_at:
                    visits[-1].append(k)
                continue
            visits.append([k])
            start = float(T(usec(us)))
            if prev is None:
                tsw = 0.0
            else:
                pmi, pus = ubars[k - 1]
                last_on = float(T(usec(pus + last_on_q.get(pmi, src_starts[pmi]) - src_starts[pmi])))
                tsw = min(start, max(last_on + 0.3, start - a.lead))
            turns.append(tsw)
            pages_at.append(pg_)
            prev = pg_
        # --passes: the words each visit to a screen does not sing (other verses, the hum line once the words start), grey
        hush = []
        if passes:
            info = {}                                  # syllable key -> (part, bar, quarter, line)
            for i in sung:
                for n in notes_by_part[i]:
                    for ln in verse_lyrics(n['el']):
                        info[f"{n['id']}@{ln}"] = (i, n['mi'], n['on'], ln)
            seen_, pas_of = {}, []
            for mi, _ in ubars:
                seen_[mi] = seen_.get(mi, 0) + 1
                pas_of.append(seen_[mi])
            for pg_, vis in zip(pages_at, visits):
                now = {ubars[k][0]: pas_of[k] for k in vis}
                g_ = set()
                for kind, key, _ in pages[pg_].elems:
                    if kind not in ('syl', 'sylx', 'vnum'):
                        continue
                    i, mi, q, ln = info[key.split('#')[0]]
                    if mi not in now or passes.line(i, mi, now[mi], q) != ln:
                        g_.add((kind, key))
                hush.append(tuple(sorted(g_)))
            lit_n = {}
            for key, ws in syl_s.items():
                for w in ws:
                    lit_n[key] = lit_n.get(key, 0) + 1
            never = [k_ for k_ in syl_q if k_ not in lit_n]
            print(f'check, passes: {len(ubars)} bars played, {len(visits)} visits to {len(pages)} screens; '
                  f'{len(syl_q)} printed syllables, {sum(lit_n.values())} lightings; ' +
                  (f'{len(never)} NEVER lit: ' + ', '.join(f'{names[info[k_][0]]} bar {numbers[info[k_][1]]} line {info[k_][3]}'
                                                           for k_ in never[:12]) if never else 'every one lights'))
        # light windows per page: (t0, t1, page, group key, colour)
        wins = []
        page_of = {}                               # (kind, id) -> [(page, lit group)]
        for pi_, pg in enumerate(pages):
            for kind, key, _ in pg.elems:
                if kind == 'sylx':                 # an extender's continuation lights with its syllable
                    page_of.setdefault(('syl', key.split('#')[0]), []).append((pi_, (kind, key)))
                    continue
                if kind == 'tie':                  # each drawn piece of a tie, on whatever screen
                    page_of.setdefault(('tie', key.split('#')[0]), []).append((pi_, (kind, key)))
                    continue
                kk = ('note' if kind in ('body', 'head') else kind, key)
                gk = ('note', pg.alias.get(key, key)) if kk[0] == 'note' else kk
                if (pi_, gk) not in page_of.setdefault(kk, []):
                    page_of[kk].append((pi_, gk))
        score_end = max(w[2] for tb in (note_s, rest_s) for ws in tb.values() for w in ws)
        tie_s = {}
        for cid, (tag, st, en, ps) in ctrl.items():
            if tag == 'tie' and not ({st, en} & lane_other):
                tie_s[cid] = [w for nid in (st, en) for w in note_s.get(nid, []) if w[0] in ps]
        for kind, table in (('note', note_s), ('syl', syl_s), ('rest', rest_s), ('tie', tie_s)):
            for nid, ws in table.items():
                if (kind, nid) not in page_of or kind == 'note' and nid in lane_other:
                    continue
                for pi_, gk in page_of[(kind, nid)]:
                    for part, s0, s1, q0, q1, mi in ws:
                        if view == 'all' or part == view or (nid, s0) in spoken_at:
                            t1_ = float(T(s1))
                            if s1 >= score_end - 1e-6 and kind != 'rest':
                                # playback holds the final fermata as long as it likes: the last
                                # notes stay lit until the sound stops
                                t1_ = max(t1_, min(T.last_audio, T.dur))
                            wins.append((float(T(s0)), t1_, pi_, gk, colours[part], part, s0, s1,
                                         steps(part, s0, s1, q0, q1, mi) if kind == 'rest' else None,
                                         float(q0), float(q1)))
        wins.sort()

        t_start, t_len = 0.0, T.dur
        if a.clip:
            c0, c1 = (float(v) for v in a.clip.split(','))
            t_start, t_len = c0, min(c1, T.dur - c0)

        def lit_key(p, ws, t):
            lit, prog = {}, {}
            for w in ws:
                if w[2] == p:
                    lit.setdefault(w[3], set()).add((w[5], w[4]))
                    rb = pages[p].rest_bar.get(w[3][1]) if w[3][0] == 'rest' else None
                    if rb is not None:
                        ts, xs = pages[p].timemap[rb[0]]
                        s = w[6] + (t - w[0]) / max(w[1] - w[0], 1e-6) * (w[7] - w[6])
                        s = next((b for b in w[8] if b > s + 1e-9), w[7])   # through the current pulse
                        q = w[9] + (s - w[6]) / max(w[7] - w[6], 1e-9) * (w[10] - w[9])   # where on the page
                        prog[w[3]] = tuple(int(round(float(np.interp(v, ts, xs)))) for v in (w[9], w[10], q))
            h_ = ()
            if hush:
                h_ = (hush[max(bisect.bisect_right(turns, t) - 1, 0)],)
            return (p, tuple(sorted((k, tuple(c for _, c in sorted(v)), prog.get(k)) for k, v in lit.items()))) + h_

        def page_at(t):
            k = bisect.bisect_right(turns, t) - 1
            return pages_at[max(k, 0)]

        def frame_at(t):
            p = page_at(t)
            return lit_key(p, [w for w in wins if w[0] <= t < w[1]], t)

        def compose(key):
            p, lit = key[:2]
            pages[p].raster()
            fr = pages[p].base[view].copy()
            for gk in (key[2] if len(key) > 2 else ()):      # words this pass does not sing
                px = pages[p].lights.whole.get(gk)
                if px is not None:
                    al = pages[p].alpha[px][:, None]
                    grey_ = np.array(hexrgb(THEME['grey']), float)
                    fr.reshape(-1, 3)[px] = (THEME['bg'] + (grey_ - THEME['bg']) * al).astype(np.uint8)
            pages[p].lights.apply(fr.reshape(-1, 3), list(lit))
            return fr

        from PIL import Image
        if a.stills:
            for tv in a.stills.split(','):
                tv = float(tv)
                path = f'{stem} @{tv:.0f}s.png'
                os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
                fr_ = compose(frame_at(tv))
                Image.fromarray(fr_).save(path)
                if view != 'all':
                    lk = pages[page_at(tv)].grey_leaks(view, fr_, pages[page_at(tv)].args[0])
                    print(f'   check, grey staves: ' + ('no dark ink in a staff that is grey in this view' if not lk else
                          'dark ink in grey staves: ' + '; '.join(f'system {a_}, staff at y {b_} px: {c_} px' for a_, b_, c_ in lk)))
                print(f'   still: {path}')
            dots_report(pages)
            continue

        out = stem + ('' if not a.clip else f' clip {int(t_start)}-{int(t_start + t_len)}s') + '.mp4'
        t_end = t_start + t_len
        # Variable frame rate: one frame per change of lights or page, shown from the exact
        # moment of the change (to the millisecond) until the next. No frame grid, so no rounding
        # of a light to the nearest frame, and nothing encoded twice.
        ev = {t_start, t_end}
        for w in wins:
            ev.update(v for v in (w[0], w[1]) if t_start < v < t_end)
            if w[8]:
                ev.update(float(T(b)) for b in w[8] if t_start < float(T(b)) < t_end)
        ev.update(v for v in turns if t_start < v < t_end)
        ev = sorted(ev)
        segs = []                                  # (start ms, key)
        wi, active = 0, []
        for e0, e1 in zip(ev[:-1], ev[1:]):
            t = (e0 + e1) / 2
            while wi < len(wins) and wins[wi][0] <= t:
                active.append(wins[wi])
                wi += 1
            active = [w for w in active if w[1] > t]
            key = lit_key(page_at(t), active, t)
            ms = int(round(1000 * (e0 - t_start)))
            if segs and (segs[-1][1] == key or segs[-1][0] == ms):
                if segs[-1][1] != key:
                    segs[-1] = (ms, key)           # under a millisecond: the later state wins
                continue
            segs.append((ms, key))
        end_ms = int(round(1000 * t_len))
        tmpd = tempfile.mkdtemp(prefix='score_video_')
        lines = ['ffconcat version 1.0']
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
            jobs_ = []
            for k, (ms, key) in enumerate(segs):
                fn = os.path.join(tmpd, f'{k:06d}.png')
                jobs_.append(pool.submit(lambda im, fn: Image.fromarray(im).save(fn, compress_level=1),
                                         compose(key), fn))
                nxt = segs[k + 1][0] if k + 1 < len(segs) else end_ms
                lines += [f"file '{fn}'", 'option framerate 1000', f'duration {(nxt - ms) / 1000:.3f}']
            for jb in jobs_:
                jb.result()
        lines += [f"file '{os.path.join(tmpd, f'{len(segs) - 1:06d}.png')}'", 'option framerate 1000']
        lst = os.path.join(tmpd, 'frames.ffconcat')
        open(lst, 'w').write('\n'.join(lines) + '\n')
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
               '-ss', f'{t_start:.3f}', '-t', f'{t_len:.3f}', '-i', mp3, '-map', '0:v', '-map', '1:a',
               *vfr_flag(), '-video_track_timescale', '1000', '-c:v', 'libx264', '-preset', 'veryfast',
               '-tune', 'stillimage', '-g', '30', '-crf', str(a.crf), '-pix_fmt', 'yuv420p',
               '-c:a', 'aac', '-b:a', '192k', '-t', f'{t_len:.3f}', *mp4out.FRAG, out]
        r = subprocess.run(cmd)
        if not r.returncode:
            mp4out.finalize(out)   # written fragmented, so it can be watched while it encodes
        shutil.rmtree(tmpd, ignore_errors=True)
        if r.returncode:
            sys.exit(f'ffmpeg failed on {out}')
        # check the audio that landed against the mp3 (an AAC priming delay would shift everything)
        y = decode(out)
        x = T.x[int(t_start * 22050):int(t_start * 22050) + len(y)]
        n = min(len(x), len(y), 22050 * 20)
        lag = 0
        if n > 22050:
            seg_x, seg_y = x[:n] - x[:n].mean(), y[:n] - y[:n].mean()
            cc = np.fft.irfft(np.fft.rfft(seg_y, 2 * n) * np.conj(np.fft.rfft(seg_x, 2 * n)))
            k = int(np.argmax(np.concatenate([cc[-2205:], cc[:2206]]))) - 2205
            lag = k / 22.05
        print(f'   wrote {os.path.basename(out)}: {len(segs)} frames, one per change of lights or page; '
              f'audio in the mp4 is {lag:+.1f} ms from the mp3')
        dots_report(pages)
        check_frames(out, [ms for ms, _ in segs])
        if lyric_plan:
            lyric_videos(T, view, mp3, stem)
        if all(v != view for _, v, _ in jobs[jobs.index((mp3, view, stem)) + 1:]):
            layouts.pop(view, None)              # its screens are not needed again: free them
    if not (a.child or a.stills or a.clip):
        proof_note(a)


if __name__ == '__main__':
    main()
