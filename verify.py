#!/usr/bin/env python3
"""Run every Step 5 check on a finished MusicXML and print one line per check.

    python3 verify.py score.musicxml [--pdf score.pdf] [--lanes "0a=Tenor,0b=Lead,1a=Baritone,1b=Bass"]
                      [--original before.musicxml] [--render out_dir] [--xsd schema_dir]

Every check ends as one of
    PASS      checked, nothing found
    FAIL      checked, something to fix (details follow the table)
    WARN      checked, something to look at
    MANUAL    needs a person; the line says what to look at
    N/A       does not apply to this file (the line says why)
    NOT RUN   could not run; the line says what input is missing

Paste the table into the handback as printed. A check that did not run is
reported as NOT RUN, never left out: an empty result and a check nobody ran look
the same in the output, and that is how check 10 was once skipped.

--pdf enables the checks that compare against the engraving (6, 10, 11, 12, 17, 18).
--original is the file this one was made from: the score before a revoicing (check 16),
or the open score a closed score was collapsed from, with its printed words, not a Cantai
learning file, which re-sings melismas (check 14: lines under notes whose words moved to
the other line).
--lanes says which part each lyric line of the PDF belongs to: `<staff>a` is
the line above that staff of a system, `<staff>b` the line below, staves counted
from 0 within a system. Default when the PDF has one staff per part: `<k>b` is
part k. A closed score (two parts to a staff) needs --lanes. Where systems drop staves, qualify a lane by
the system's staff count: `3:0b=Solo,4:0b=Tenor 1,5:1b=Tenor 1`.

Needs lxml; pdfplumber with --pdf; verovio and cairosvg with --render.
Exit status 1 if any check FAILs.
"""
import sys, os, re, argparse, subprocess, difflib, statistics
from collections import defaultdict
from fractions import Fraction as F
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = 'https://raw.githubusercontent.com/w3c/musicxml/v4.0/schema/'
MUSIC_FONTS = ('Opus', 'Helsinki', 'Maestro', 'Sonata', 'Petrucci', 'Emmentaler', 'Bravura',
               'Leland', 'November', 'Leipzig', 'Finale', 'Engraver', 'AloisenNew')
STEPS = 'CDEFGAB'
sys.path.insert(0, HERE)
import music_fonts    # what each glyph of Maestro, Petrucci, MaestroPercussion, AloisenNew ... is (by symbol name)
FONTS = None          # the PDF's music_fonts.Fonts, set by Engraving


def sym_of(font, text):
    """the symbol music_fonts.py reads this char as; None for Opus and Helsinki, read here by code point as before"""
    if FONTS is None or not text or 'Opus' in font or 'Helsinki' in font: return None
    return FONTS.symbol(font, text)

results = []          # (number, name, status, summary)
details = defaultdict(list)


def report(n, name, status, summary, lines=()):
    results.append((n, name, status, summary))
    details[n].extend(lines)


# ----------------------------------------------------------------- the MusicXML

def load(path):
    root = ET.parse(path).getroot()
    names = {sp.get('id'): (sp.findtext('part-name') or sp.get('id')).strip() for sp in root.iter('score-part')}
    return root, names


def notes_of(part):
    """[(measure number, note element, voice, onset in quarters from the bar line)] in file order."""
    out, div = [], 1
    for m in part.findall('measure'):
        pos = {}
        t = F(0)
        for e in m:
            if e.tag == 'attributes' and e.find('divisions') is not None:
                div = int(e.findtext('divisions'))
            elif e.tag == 'backup':
                t -= F(int(e.findtext('duration')), div)
            elif e.tag == 'forward':
                t += F(int(e.findtext('duration')), div)
            elif e.tag == 'note':
                d = F(int(e.findtext('duration') or 0), div)
                if e.find('chord') is not None:
                    out.append((m.get('number'), e, e.findtext('voice') or '1', out[-1][3] if out else t))
                    continue
                out.append((m.get('number'), e, e.findtext('voice') or '1', t))
                if e.find('grace') is None:
                    t += d
    return out


def pitch_midi(p):
    return 12 * (int(p.findtext('octave')) + 1) + [0, 2, 4, 5, 7, 9, 11][STEPS.index(p.findtext('step'))] + int(float(p.findtext('alter') or 0))


def pname(midi):
    return ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'][midi % 12] + str(midi // 12 - 1)


# ----------------------------------------------------------------- checks on the file alone

def check_xsd(path, xsd_dir):
    try:
        from lxml import etree
    except ImportError:
        return report(1, 'XSD', 'NOT RUN', 'lxml not installed')
    xsd_dir = xsd_dir or os.path.join(HERE, '.musicxml-schema')
    os.makedirs(xsd_dir, exist_ok=True)
    main = os.path.join(xsd_dir, 'musicxml.xsd')
    try:
        for f in ('musicxml.xsd', 'xml.xsd', 'xlink.xsd'):
            dst = os.path.join(xsd_dir, f)
            if not os.path.exists(dst):
                import urllib.request
                urllib.request.urlretrieve(SCHEMA + f, dst)
        s = open(main).read()
        s2 = re.sub(r'schemaLocation="[^"]*/(xml|xlink)\.xsd"', r'schemaLocation="\1.xsd"', s)
        if s2 != s: open(main, 'w').write(s2)
        schema = etree.XMLSchema(etree.parse(main))
    except Exception as ex:
        return report(1, 'XSD', 'NOT RUN', f'schema unavailable ({ex.__class__.__name__}); pass --xsd DIR with musicxml.xsd, xml.xsd, xlink.xsd')
    ok = schema.validate(etree.parse(path))
    report(1, 'XSD', 'PASS' if ok else 'FAIL', 'valid MusicXML 4.0' if ok else f'{len(schema.error_log)} schema error(s)',
           [str(e) for e in list(schema.error_log)[:10]])


def check_bars(root, names):
    bad = []
    for part in root.findall('part'):
        div, ts = 1, None
        for m in part.findall('measure'):
            for a in m.findall('attributes'):
                if a.find('divisions') is not None: div = int(a.findtext('divisions'))
                if a.find('time') is not None:
                    ts = (int(a.find('time').findtext('beats')), int(a.find('time').findtext('beat-type')))
            pos = mx = F(0)
            for e in m:
                if e.tag == 'note' and e.find('chord') is None and e.find('grace') is None:
                    pos += F(int(e.findtext('duration')), div)
                elif e.tag == 'backup': pos -= F(int(e.findtext('duration')), div)
                elif e.tag == 'forward': pos += F(int(e.findtext('duration')), div)
                mx = max(mx, pos)
            if ts and m.get('implicit') != 'yes' and mx != F(ts[0] * 4, ts[1]):
                bad.append(f"{names[part.get('id')]} bar {m.get('number')}: {mx} quarters in {ts[0]}/{ts[1]}")
    report(2, 'Bar lengths', 'FAIL' if bad else 'PASS', f'{len(bad)} bar(s) off' if bad else 'every bar fills its meter', bad)


RANGES = [  # (name keyword, lowest, highest) sounding, generous
    ('sop', 'A3', 'C6'), ('alt', 'E3', 'F5'), ('ten', 'B2', 'C5'), ('lead', 'A2', 'A4'),
    ('bari', 'F2', 'F4'), ('bass', 'C2', 'E4')]


def midi_of(name):
    m = re.fullmatch(r'([A-G])(b|#)?(-?\d)', name)
    return 12 * (int(m.group(3)) + 1) + [0, 2, 4, 5, 7, 9, 11][STEPS.index(m.group(1))] + {'b': -1, '#': 1, None: 0}[m.group(2)]


def check_ranges(root, names):
    lines, status = [], 'PASS'
    for part in root.findall('part'):
        ps = [pitch_midi(n.find('pitch')) for _, n, _, _ in notes_of(part) if n.find('pitch') is not None]
        if not ps: continue
        nm = names[part.get('id')]
        lo, hi = min(ps), max(ps)
        rule = next((r for r in RANGES if r[0] in nm.lower()), None)
        verdict = ''
        if rule:
            a, b = midi_of(rule[1]), midi_of(rule[2])
            if lo < a - 11 or hi > b + 11:
                verdict = '  <- an octave outside the usual range: octave/clef error?'; status = 'FAIL'
            elif lo < a or hi > b:
                verdict = f'  <- outside {rule[1]}-{rule[2]}'; status = 'WARN' if status == 'PASS' else status
        lines.append(f'{nm}: {pname(lo)}-{pname(hi)}{verdict}')
    report(3, 'Ranges', status, '; '.join(l.split('  <-')[0] for l in lines), [l for l in lines if '<-' in l])


def check_qc(path):
    r = subprocess.run([sys.executable, os.path.join(HERE, 'musicxml_qc.py'), path], capture_output=True, text=True)
    cats = [l.strip() for l in r.stdout.splitlines() if re.match(r'\s+\S.*: \d+$', l)]
    bad = [c for c in cats if not c.endswith(': 0')]
    report(4, 'musicxml_qc.py', 'FAIL' if bad else 'PASS', '; '.join(bad) if bad else 'clean',
           [l for l in r.stdout.splitlines()[2:] if l.strip()] if bad else [])


def check_render(path, out):
    if not out:
        return report(5, 'Render vs PDF', 'MANUAL', 'pass --render DIR to write page images, then compare them with the PDF page by page')
    try:
        import verovio, cairosvg
    except ImportError:
        return report(5, 'Render vs PDF', 'NOT RUN', 'verovio / cairosvg not installed')
    os.makedirs(out, exist_ok=True)
    tk = verovio.toolkit()
    tk.setOptions({'pageWidth': 2159, 'pageHeight': 2794, 'unit': 8, 'breaks': 'auto', 'adjustPageHeight': True})
    tk.loadFile(path)
    for i in range(1, tk.getPageCount() + 1):
        cairosvg.svg2png(bytestring=tk.renderToSVG(i).encode(), write_to=os.path.join(out, f'page{i}.png'),
                         output_width=1400, background_color='white')
    report(5, 'Render vs PDF', 'MANUAL', f'{tk.getPageCount()} page(s) in {out}/ - compare with the PDF, page by page')


def check_ties(root, names):
    bad = []
    for part in root.findall('part'):
        # events per voice, a chord being one event: a tie on any chord member must meet the same
        # pitch, carrying the stop, in the voice's next event (a tie on the upper note of a chord was
        # once compared with the next chord's lowest note)
        byv = defaultdict(list)
        for mn, n, v, _ in notes_of(part):
            if n.find('chord') is not None and byv[v]:
                byv[v][-1][1].append(n)
            else:
                byv[v].append((mn, [n]))
        def ties_of(ns, kind):
            return {pitch_midi(x.find('pitch')) for x in ns if x.find('pitch') is not None
                    and kind in {t.get('type') for t in x.findall('tie')}}
        # endings: a tie into a 2nd (3rd ...) ending comes from the bar before the 1st ending, not from the bar
        # printed just before it
        order = [m.get('number') for m in part.findall('measure')]
        ending_at = {}
        for m in part.findall('measure'):
            for e in m.iter('ending'):
                if e.get('type') == 'start': ending_at[m.get('number')] = e.get('number')
        firsts = [mn_ for mn_, no in ending_at.items() if no.split(',')[0].strip() == '1']
        before_first = order[order.index(firsts[0]) - 1] if firsts and order.index(firsts[0]) > 0 else None
        for v, seq in byv.items():
            for i, (mn, ns) in enumerate(seq):
                for p in ties_of(ns, 'start'):
                    nxt = seq[i + 1][1] if i + 1 < len(seq) else []
                    if p not in ties_of(nxt, 'stop'):
                        bad.append(f"{names[part.get('id')]} voice {v} bar {mn}: tie start with no matching stop")
                for p in ties_of(ns, 'stop'):
                    prv = seq[i - 1][1] if i else []
                    first_in_bar = not i or seq[i - 1][0] != mn
                    if first_in_bar and ending_at.get(mn, '1').split(',')[0].strip() != '1' and before_first:
                        from_ = [x for (mm, x) in seq if mm == before_first]
                        if from_ and p in ties_of(from_[-1], 'start'): continue
                    if p not in ties_of(prv, 'start'):
                        bad.append(f"{names[part.get('id')]} voice {v} bar {mn}: tie stop with no start")
        # slurs: each start closed by the next stop of the same number, in the same voice. On a shared
        # staff a slur that starts in voice 2 and ends on a note merged into a voice-1 chord is closed
        # by nothing: the chord's one stop closes the upper part's slur, and the lower part's is drawn
        # on to whatever stop comes next, bars later (SKILL.md 7.2)
        open_ = {}
        for mn, n, v, _ in notes_of(part):
            for sl in n.iter('slur'):
                num, typ = sl.get('number') or '1', sl.get('type')
                if typ == 'start':
                    if num in open_:
                        bad.append(f"{names[part.get('id')]} bar {open_[num][0]}: slur {num} (voice {open_[num][1]}) "
                                   f"never closed before another starts in bar {mn}")
                    open_[num] = (mn, v)
                elif typ == 'stop':
                    if num not in open_:
                        bad.append(f"{names[part.get('id')]} voice {v} bar {mn}: slur {num} stop with no start")
                    elif open_[num][1] != v:
                        bad.append(f"{names[part.get('id')]} bar {open_[num][0]}-{mn}: slur {num} starts in voice "
                                   f"{open_[num][1]} and stops in voice {v}")
                    open_.pop(num, None)
        for num, (mn, v) in open_.items():
            bad.append(f"{names[part.get('id')]} voice {v} bar {mn}: slur {num} never closed")
    report(8, 'Ties and slurs pair up', 'FAIL' if bad else 'PASS', f'{len(bad)} unpaired' if bad else
           'every tie and slur pairs', bad)


def check_words(root, names, out_dir):
    bad, words = [], []
    for part in root.findall('part'):
        cur = {}
        for mn, n, v, _ in notes_of(part):
            for l in n.findall('lyric'):
                k = (v, l.get('number', '1'))
                syl, txt = l.findtext('syllabic') or 'single', l.findtext('text') or ''
                if syl in ('single', 'begin'):
                    if k in cur: bad.append(f"{names[part.get('id')]} bar {mn}: word {cur[k][1]!r} never ended")
                    cur[k] = (mn, txt)
                elif k not in cur:
                    bad.append(f"{names[part.get('id')]} bar {mn}: {syl} syllable {txt!r} with no word start")
                    cur[k] = (mn, txt)
                else:
                    cur[k] = (cur[k][0], cur[k][1] + txt)
                if syl in ('single', 'end') and k in cur:
                    words.append(f"{names[part.get('id')]} bar {cur[k][0]}: {cur[k][1]}")
                    del cur[k]
        for k, (mn, w) in cur.items():
            bad.append(f"{names[part.get('id')]} bar {mn}: word {w!r} never ended")
    fn = os.path.join(out_dir, 'words.txt')
    open(fn, 'w').write('\n'.join(words) + '\n')
    if bad:
        report(9, 'Words reassemble', 'FAIL', f'{len(bad)} broken hyphen chain(s)', bad)
    else:
        report(9, 'Words reassemble', 'MANUAL', f'hyphen chains all close; read the {len(words)} words in {fn} for typos')


def sung_positions(root, only=None):
    """{(bar, onset, midi)} where a note of `root` starts a syllable: which notes of a derived score
    (a closed score, a revoicing) sing a syllable of their own, whatever line prints it. `only`: the
    part names to take, those sharing the staff being checked (a soloist singing the same pitch at
    the same moment is not the tenors' word)."""
    out = set()
    names = {sp.get('id'): (sp.findtext('part-name') or '').strip() for sp in root.iter('score-part')}
    for part in root.findall('part'):
        if only is not None and names.get(part.get('id')) not in only:
            continue
        for mn, n, v, t in notes_of(part):
            if n.find('pitch') is not None and any(l.findtext('text') for l in n.findall('lyric')):
                out.add((mn, t, pitch_midi(n.find('pitch'))))
    return out


def parts_on(staff_name, source_names):
    """The source parts a derived staff carries, by name ("Tenor 1\nTenor 2", "Tenor 1 + Tenor 2");
    all of them when the name does not say."""
    got = {n for n in source_names if n and re.search(r'(^|[\n+/&,])\s*' + re.escape(n) + r'\s*($|[\n+/&,])', staff_name)}
    return got or set(source_names)


def lyric_line_runs(part, sung=frozenset()):
    """Each lyric line as an engraver draws it: from a syllable with <extend/> on to the next note in
    the same voice with a syllable on that line, over every syllable-less note between, rests or no
    (SKILL.md 7.6). A line is wrong when a note under it comes after a printed rest, or sings a
    syllable of its own (`sung`, from the source) that is printed on the other line (7.4).
    Returns [(bar, voice, line, text, bar it runs to, why)]."""
    byv = defaultdict(list)
    for mn, n, v, t in notes_of(part):
        if n.find('chord') is None and n.find('grace') is None:
            byv[v].append((mn, n, t))
    out = []
    for v, seq in byv.items():
        for i, (mn, n, _) in enumerate(seq):
            for l in n.findall('lyric'):
                e = l.find('extend')
                if e is None or e.get('type') == 'stop' or not l.findtext('text'):
                    continue
                num = l.get('number') or '1'
                rest, last, why = False, None, ''
                for mn2, n2, t2 in seq[i + 1:]:
                    if any((l2.get('number') or '1') == num for l2 in n2.findall('lyric')):
                        break                                   # the next syllable on the line ends it
                    if n2.find('rest') is not None:
                        rest = rest or n2.get('print-object') != 'no'
                        continue
                    p2 = n2.find('pitch')
                    held = any(x.get('type') == 'stop' for x in n2.findall('tie'))   # a tied note begins no word
                    own = p2 is not None and not held and (mn2, t2, pitch_midi(p2)) in sung
                    if rest or own:
                        last, why = mn2, 'past a rest' if rest else 'under notes that sing their own words'
                if last is not None:
                    out.append((mn, v, num, l.findtext('text'), last, why))
    return out


def check_extend_runs(root, names, original=None):
    """14: an <extend/> needs a following note in the same voice for the line to run under, and the
    line must stop where the melisma does (SKILL.md 7.6)."""
    bad = []
    oroot, onames = load(original) if original else (None, {})
    for part in root.findall('part'):
        sung = sung_positions(oroot, parts_on(names[part.get('id')], onames.values())) if original else frozenset()
        byv = defaultdict(list)
        for mn, n, v, _ in notes_of(part):
            if n.find('chord') is None: byv[v].append((mn, n))
        for v, seq in byv.items():
            for i, (mn, n) in enumerate(seq):
                for l in n.findall('lyric'):
                    e = l.find('extend')
                    if e is None or e.get('type') == 'stop': continue
                    nxt = seq[i + 1][1] if i + 1 < len(seq) else None
                    num = l.get('number') or '1'
                    # the next note ends the line if it sings a syllable on this line; a lyric with no text (only
                    # <extend type="stop"/>, where a line's extender ends) is not a syllable
                    own = nxt is not None and any((l2.get('number') or '1') == num and l2.findtext('text')
                                                  for l2 in nxt.findall('lyric'))
                    if nxt is None or nxt.find('rest') is not None or own:
                        bad.append(f"{names[part.get('id')]} voice {v} bar {mn}: {l.findtext('text')!r} extends over no note")
                    if (l.findtext('syllabic') or 'single') in ('begin', 'middle'):
                        # mid-word: a line over a melisma of moving notes, a hyphen over a tie-only hold (2.5)
                        held = []
                        for _, n2 in seq[i + 1:]:
                            if n2.find('rest') is not None or n2.find('lyric') is not None: break
                            held.append(n2)
                        if held and all(any(t.get('type') == 'stop' for t in n2.findall('tie')) for n2 in held):
                            bad.append(f"{names[part.get('id')]} voice {v} bar {mn}: {l.findtext('text')!r} is mid-word "
                                       f"and held only by a tie; it prints a hyphen, and an extender would replace it")
        for mn, v, num, text, last, why in lyric_line_runs(part, sung):
            bad.append(f"{names[part.get('id')]} voice {v} line {num}: the line from {text!r} (bar {mn}) runs on "
                       f"to bar {last}, {why}")
    report(14, 'No extender outruns its voice', 'FAIL' if bad else 'PASS', f'{len(bad)} problem(s)' if bad else
           'every extender has notes under it and stops where its melisma does' +
           ('' if original else ' (lines under notes whose words moved to the other line need --original)'), bad)


def multi_voice_staves(root):
    for part in root.findall('part'):
        vs = {n.findtext('voice') for n in part.iter('note') if n.find('rest') is None}
        if len(vs) > 1: return True
    return False


def check_shared_staff(root):
    if not multi_voice_staves(root):
        return report(13, 'Shared-staff lyric reads', 'N/A', 'no staff carries two voices')
    report(13, 'Shared-staff lyric reads', 'MANUAL',
           'staves carry two voices: rebuild each singer\'s read (line 2 where it has its own note, line 1 where shared) '
           'and compare with that voice\'s syllables (SKILL.md 7.4)')


def check_layout(path, root):
    if root.find('.//print[@new-system="yes"]') is None and root.find('.//print[@new-page="yes"]') is None:
        return report(15, 'Lyric collisions', 'N/A', 'no print layout in the file (no system or page breaks)')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'lyric_collisions.py'), path], capture_output=True, text=True)
    m = re.search(r'(\d+) overlapping', r.stdout)
    n = int(m.group(1)) if m else -1
    report(15, 'Lyric collisions', 'PASS' if n == 0 else ('FAIL' if n > 0 else 'NOT RUN'),
           f'{n} overlapping pair(s)' if n >= 0 else 'lyric_collisions.py failed', r.stdout.splitlines()[1:21])


def check_original(root, names, original):
    if not original:
        return report(16, 'Revoicing vs original', 'N/A', 'no --original given (not a revoicing)')
    oroot, onames = load(original)
    def grid(r, nm):
        g = defaultdict(set)
        for part in r.findall('part'):
            for mn, n, v, t in notes_of(part):
                if n.find('pitch') is not None:
                    g[(mn, t)].add(pitch_midi(n.find('pitch')) % 12)
        return g
    a, b = grid(oroot, onames), grid(root, names)
    diff = sorted({k[0] for k in set(a) | set(b) if a.get(k) != b.get(k)}, key=lambda x: int(re.sub(r'\D', '', x) or 0))
    report(16, 'Revoicing vs original', 'MANUAL' if diff else 'PASS',
           f'pitch classes differ in {len(diff)} bar(s); each must be on the instruction list' if diff else 'same pitch classes at every onset',
           [f'bars: {", ".join(diff)}'] if diff else [])


# ----------------------------------------------------------------- checks against the PDF

def joined_hlines(page):
    """horizontal lines with segments that touch end to end joined into one: MuseScore draws each staff line as one
    segment per bar, none of them long enough alone to pass the length filter below"""
    segs = sorted((dict(l) for l in page.lines if abs(l['y0'] - l['y1']) < 0.6), key=lambda l: (round(l['top'], 1), l['x0']))
    out = []
    for l in segs:
        p = out[-1] if out else None
        if p is not None and abs(p['top'] - l['top']) < 0.1 and -0.5 <= l['x0'] - p['x1'] <= 0.5:
            p['x1'] = max(p['x1'], l['x1'])
        else:
            out.append(l)
    return out


def thin_rects(page):
    """filled rects under 0.8 pt wide and taller than wide, as vertical lines at their middle: Overture draws its
    barlines and the line joining a system's staves this way (LilyPond too)"""
    out = []
    for r in page.rects:
        if r['width'] <= 0.8 and r['height'] > 2 and r.get('fill'):
            x = (r['x0'] + r['x1']) / 2
            out.append(dict(x0=x, x1=x, top=r['top'], bottom=r['bottom']))
    return out


def joined_vlines(page):
    """vertical lines with segments that touch or overlap end to end joined into one: MuseScore draws the line that
    joins a system's staves at the left edge as one segment per staff"""
    segs = sorted([dict(l) for l in page.lines if abs(l['x0'] - l['x1']) <= 0.8] + thin_rects(page),
                  key=lambda l: (round(l['x0'], 1), l['top']))
    out = []
    for l in segs:
        p = out[-1] if out else None
        if p is not None and abs(p['x0'] - l['x0']) < 0.1 and -0.5 <= l['top'] - p['bottom'] <= 0.5:
            p['bottom'] = max(p['bottom'], l['bottom'])
        else:
            out.append(l)
    return out


def staves_of(page):
    hs = sorted((l for l in joined_hlines(page) if (l['x1'] - l['x0']) > 150), key=lambda l: l['top'])
    tops = []
    for l in hs:
        if not tops or abs(l['top'] - tops[-1][0]) > 0.3: tops.append((l['top'], l['x0'], l['x1']))
    st, i = [], 0
    while i <= len(tops) - 5:
        w = [t[0] for t in tops[i:i + 5]]
        g = [w[j + 1] - w[j] for j in range(4)]
        # equal gaps, within 0.2 pt or 7 %: Overture snaps each line to the device grid (gaps 3.96, 3.72, 3.96, 3.96)
        if max(g) - min(g) < max(0.2, 0.07 * min(g)) and g[0] > 1.0:
            st.append({'lines': w, 'x0': tops[i][1], 'x1': tops[i][2]}); i += 5
        else:
            i += 1
    return st


def systems_of(page, st):
    """group staves into systems by the vertical line that joins them at the left edge"""
    if not st: return []
    sh = st[0]['lines'][4] - st[0]['lines'][0]
    joins = set()
    for l in joined_vlines(page):
        if l['bottom'] - l['top'] < sh * 1.6: continue
        idx = tuple(k for k, s in enumerate(st) if l['top'] - 1 <= s['lines'][0] and s['lines'][4] <= l['bottom'] + 1)
        if len(idx) >= 2: joins.add(idx)
    groups, used = [], set()
    for idx in sorted(joins, key=len, reverse=True):
        if used & set(idx): continue
        groups.append(list(idx)); used |= set(idx)
    for k in range(len(st)):
        if k not in used: groups.append([k])
    groups.sort()
    return [[st[k] for k in g] for g in groups]


def is_ledger(l, st, p):
    """a short line on a staff's ledger grid with a notehead over it"""
    if not st or l['x1'] - l['x0'] > 20: return False
    # the staff on whose ledger grid the line sits: the nearest, or failing that the next nearest (a bass octave's
    # ledger lines under a piano's left hand, nearer the next system's top staff, 2026-12-24)
    def grid_k(s):
        sp_ = (s['lines'][4] - s['lines'][0]) / 4
        edge_ = s['lines'][0] if l['top'] < s['lines'][0] else s['lines'][4]
        k_ = abs(l['top'] - edge_) / sp_
        return k_ if abs(k_ - round(k_)) <= 0.15 and 1 <= round(k_) <= 6 else None
    order = sorted(st, key=lambda s: abs((s['lines'][0] + s['lines'][4]) / 2 - l['top']))[:2]
    s = next((o for o in order if grid_k(o) is not None), None)
    if s is None: return False
    sp = (s['lines'][4] - s['lines'][0]) / 4
    edge = s['lines'][0] if l['top'] < s['lines'][0] else s['lines'][4]
    mid = lambda t: (t['lines'][0] + t['lines'][4]) / 2
    for c in p.chars:
        if any(f in c['fontname'] for f in MUSIC_FONTS) and (ord(c['text'][0]) in HEADS or c['text'] == 'w'
                                                             or sym_of(c['fontname'], c['text']) in music_fonts.HEADS) \
                and c['x0'] < l['x1'] and c['x1'] > l['x0'] and abs((p.height - c['matrix'][5]) - l['top']) <= 4 * sp:
            # the notehead must belong to the same staff: an extender between two staves can sit on
            # the upper staff's ledger grid right over a note of the lower staff (a TTBB with piano)
            y = p.height - c['matrix'][5]
            # and it must stand on the line or beyond it, away from the staff (within 1.5 SP for a font's baseline
            # offset): a note on the staff needs no line 4 SP out (an extender midway between two staves read as
            # the lower staff's ledger line over a note on its top line, and check 10 lost it)
            beyond = y <= l['top'] + 1.5 * sp if l['top'] < edge else y >= l['top'] - 1.5 * sp
            # the head on this staff's grid counts as this staff's (the nearest staff by middle can be the next
            # system's, for a low bass octave)
            own = min(st, key=lambda t: abs(mid(t) - y)) is s or \
                abs(((y - s['lines'][0]) / (sp / 2)) - round((y - s['lines'][0]) / (sp / 2))) < 0.15
            if own and beyond:
                return True
    return False


def in_crop(l, p):
    """a line inside the page's crop box (what a reader sees), with a point's slack"""
    x0, y0, x1, y1 = (float(v) for v in p.cropbox)
    return x0 - 1 <= l['x0'] and l['x1'] <= x1 + 1 and p.height - y1 - 1 <= l['top'] <= p.height - y0 + 1


class Engraving:
    def __init__(self, path, lyric_font=None, lyric_size=None):
        import pdfplumber
        global FONTS
        FONTS = music_fonts.Fonts(path)
        self.pages = []
        with pdfplumber.open(path) as pdf:
            from collections import Counter
            text = Counter()
            for p in pdf.pages:
                for c in p.chars:
                    if not any(f in c['fontname'] for f in MUSIC_FONTS) and c['text'].isalpha():
                        text[(c['fontname'], round(c['size'], 1))] += 1
            lf = text.most_common(1)[0][0] if text else (None, None)
            self.lyric_font = lyric_font or lf[0]
            self.lyric_size = lyric_size or lf[1]
            for p in pdf.pages:
                st = staves_of(p)
                sysl = systems_of(p, st)
                self.pages.append({
                    'n': p.page_number, 'height': p.height, 'systems': sysl,
                    'sp': statistics.median([(s['lines'][4] - s['lines'][0]) / 4 for s in st]) if st else 4.0,
                    'chars': [dict(t=c['text'], x0=c['x0'], x1=c['x1'], top=c['top'], font=c['fontname'],
                                   size=round(c['size'], 1), y=p.height - c['matrix'][5],
                                   sym=sym_of(c['fontname'], c['text'])) for c in p.chars],
                    'hlines': [(l['x0'], l['x1'], l['top']) for l in p.lines
                               if abs(l['y0'] - l['y1']) < 0.3 and l['x1'] - l['x0'] > 2
                               and not any(abs(l['top'] - y) < 0.3 for s in st for y in s['lines'])
                               and not is_ledger(l, st, p)
                               # printer's crop marks sit outside the crop box (a Finale PDF trimmed to 486x756 in Letter)
                               and in_crop(l, p)
                               # Overture draws a flat beam as four thick lines stacked within 1 pt: not an extender
                               and sum(1 for o in p.lines if abs(o['y0'] - o['y1']) < 0.3 and abs(o['x0'] - l['x0']) < 0.3
                                       and abs(o['x1'] - l['x1']) < 0.3 and abs(o['top'] - l['top']) < 1.2) < 3],
                    'vlines': [(l['x0'], l['top'], l['bottom']) for l in p.lines if abs(l['x0'] - l['x1']) < 0.3]
                              + [(l['x0'], l['top'], l['bottom']) for l in thin_rects(p)],
                })

    def home(self, page, y):
        """(system index, lane) for a mark at height y: lane '<staff>a' above that staff, '<staff>b' below."""
        best = None
        for si, sy in enumerate(page['systems']):
            top, bot = sy[0]['lines'][0], sy[-1]['lines'][4]
            d = top - y if y < top else (y - bot if y > bot else 0)
            if best is None or d < best[0]: best = (d, si)
        if best is None: return None, None
        d, si = best
        sy = page['systems'][si]
        for k, s in enumerate(sy):
            if s['lines'][0] <= y <= s['lines'][4]: return si, None     # inside a staff
        for k, s in enumerate(sy):
            if y < s['lines'][0]:
                if k == 0: return si, f'{k}a'
                prev = sy[k - 1]['lines'][4]
                return si, (f'{k - 1}b' if y - prev < s['lines'][0] - y else f'{k}a')
        return si, f'{len(sy) - 1}b'

    def lyric_rows(self):
        """-> [(page idx, system idx, lane, top, [syllable dicts])] in reading order."""
        out = []
        for pi, page in enumerate(self.pages):
            # the lyric font at its size, or a page scaled a few percent (Finale scales pages one by one:
            # a TTBB with piano set its last two pages' lyrics at 12.1 pt against 11.5)
            # the font by its base name: a PDF can embed it as a new subset on every page (ABCDEF+Font)
            cs = [c for c in page['chars'] if c['font'].split('+')[-1] == self.lyric_font.split('+')[-1]
                  and 0.92 * self.lyric_size <= c['size'] <= 1.09 * self.lyric_size]
            rows = []
            for c in sorted(cs, key=lambda c: c['top']):
                for r in rows:
                    if abs(r[0] - c['top']) < 1.0: r[1].append(c); break
                else: rows.append([c['top'], [c]])
            for top, chars in rows:
                si, lane = self.home(page, top + 0.75 * self.lyric_size)
                if si is None or lane is None: continue
                sy = page['systems'][si]
                if top < sy[0]['lines'][0] - 12 * page['sp'] or top > sy[-1]['lines'][4] + 12 * page['sp']: continue
                syl = syllables(chars)
                # a row of hyphens alone (the Roman hyphens of a second lyric line set in italic) has no syllable
                if not syl: continue
                for x in syl: x['top'] = top
                out.append((pi, si, lane, top, syl))
        # one lane can be set at two heights in one system (a phrase nudged down to clear
        # something): merge them and read left to right
        merged = {}
        for pi, si, lane, top, syl in out:
            merged.setdefault((pi, si, lane), [pi, si, lane, top, []])[4].extend(syl)
        out = []
        for r in merged.values():
            r[4].sort(key=lambda x: x['x0'])
            # two verses' words stacked under one note (a second lyric line in the same lane): upper first, as the
            # file lists a note's lyric numbers
            for i in range(len(r[4]) - 1):
                a_, b_ = r[4][i], r[4][i + 1]
                if a_['x1'] > b_['x0'] + 1 and a_['top'] > b_['top'] + 2: r[4][i], r[4][i + 1] = b_, a_
            r[3] = min(x['top'] for x in r[4])
            out.append(tuple(r))
        out.sort(key=lambda r: (r[0], r[1], r[3]))
        return out


def dedupe_chars(chars, x='x0', y='top', t='text'):
    """drop a character drawn a second time on top of itself: Dorico exports bold lyrics and marks as faux bold,
    every letter struck twice at the same place ("lloonnee", "rriitt..")"""
    seen, out = set(), []
    for c in chars:
        k = (c[t], round(c[x], 1), round(c[y], 1))
        if k in seen: continue
        seen.add(k); out.append(c)
    return out


def syllables(chars):
    chars = sorted(dedupe_chars(chars, t='t'), key=lambda c: c['x0'])
    toks = []
    for c in chars:
        if toks and c['x0'] - toks[-1]['x1'] < 0.25 and c['t'] != '-' and not toks[-1]['t'].endswith('-'):
            toks[-1]['t'] += c['t']; toks[-1]['x1'] = c['x1']
        else:
            toks.append({'t': c['t'], 'x0': c['x0'], 'x1': c['x1']})
    out = []
    for t in toks:
        if not t['t'].strip(): continue
        if t['t'] == '-':
            if out: out[-1]['hyph'] = True       # the page prints a hyphen after it
            continue
        t['t'] = LIGATURES.get(t['t'], t['t'])
        for a, b in LIGATURES.items(): t['t'] = t['t'].replace(a, b)
        out.append(t)
    return out


# ligatures some text fonts carry with no Unicode mapping; pdfplumber reports them as (cid:N). Academico (Dorico's
# default text font) puts them wherever its subset in that PDF does, so the code changes from export to export; read
# the word list (check 9) of every new score for a "(cid:" left over and add it here. dorico_reader uses this table.
LIGATURES = {
    '(cid:33)': 'fl',      # Dorico 4.2 ("floating", "fly")
    '(cid:51)': 'fi',      # 4.2, 6.2
    '(cid:57)': 'fi',      # 6.0
    '(cid:58)': 'fi',      # 6.1 ("final")
    '(cid:59)': 'fi',      # 6.0 ("fire")
    '(cid:64)': 'fi',      # 5.0 ("fills", "fireplace")
    '(cid:65)': 'fi',      # 6.2
    '(cid:66)': 'fi',      # 6.1 ("first", "finished")
    '(cid:38)': 'fi',      # 5.0, the singers' parts pages of a score-and-parts PDF
    '(cid:39)': 'fi',      # 6.2.40 ("fire", the Dorico 6.2.40 SATB)
    '(cid:61)': 'fl',      # 6.2.40 ("flow'rs", the Dorico 6.2.40 SATB)
    'ﬀ': 'ff', 'ﬁ': 'fi', 'ﬂ': 'fl',   # Unicode ligatures, as MuseScore 4's Edwin exports them ("find")
}


def check_instructions(pdf):
    if not pdf:
        return report(6, 'Performer instructions', 'NOT RUN', 'needs --pdf')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'find_performer_instructions.py'), pdf], capture_output=True, text=True)
    hits = [l.strip() for l in r.stdout.splitlines()[1:] if l.strip().startswith('p')]
    if not hits:
        return report(6, 'Performer instructions', 'PASS', 'none found (italic scan); rerun find_performer_instructions.py --all-text if the engraving sets them upright')
    report(6, 'Performer instructions', 'MANUAL', f'{len(hits)} found: each needs a rule and a stated scope', hits)


def check_extender_lines(root, names, E, lanes):
    """10: every printed extension line is consumed by exactly one syllable, and every <extend/>
    on a syllable the PDF prints for that part has a printed line behind it.

    A line that runs to the right margin carries on at the start of the next system. Where that
    leading segment is drawn vertically varies by engraver (Finale puts it just above the staff
    whichever lyric line it continues), so leading segments are paired with the lines that ran
    off the previous system by count and vertical order, not by lane.
    A lane may be qualified by the system's staff count ("5:1b=Tenor 1"), for a score whose systems
    drop staves (a 3-staff system's staff 0 is a different part from a 4-staff system's)."""
    rows = E.lyric_rows()
    rows = [(pi, si, f"{len(E.pages[pi]['systems'][si])}:{lane}" if f"{len(E.pages[pi]['systems'][si])}:{lane}" in lanes else lane,
             top, syls) for pi, si, lane, top, syls in rows]
    unknown = sorted({r[2] for r in rows if r[2] not in lanes})
    rows = [r for r in rows if lanes.get(r[2]) != '-']
    # one part's two lyric lines can fall in two lanes ("0b=Tenor 1,1a=Tenor 1": a second verse set nearer the next
    # staff): read them as one row, left to right, the upper of two words stacked under one note first
    joined = {}
    for pi, si, lane, top, syls in rows:
        key = (pi, si, lanes.get(lane, lane))
        if key in joined:
            j = joined[key]
            j[4] = sorted(j[4] + syls, key=lambda x: x['x0'])
            for i in range(len(j[4]) - 1):
                a_, b_ = j[4][i], j[4][i + 1]
                if a_['x1'] > b_['x0'] + 1 and a_['top'] > b_['top'] + 2: j[4][i], j[4][i + 1] = b_, a_
            j[3] = min(j[3], top)
        else:
            joined[key] = [pi, si, lane, top, list(syls)]
    rows = [tuple(j) for j in joined.values()]
    size = E.lyric_size
    printed = defaultdict(list)       # part name -> [[text, has_line, where]]
    consumed = set()
    runs = defaultdict(list)          # (page, system) -> [(y, entry, needs_continuation)]
    for pi, si, lane, top, syls in rows:
        if lane not in lanes: continue
        page = E.pages[pi]; sp = page['sp']
        right = page['systems'][si][0]['x1']
        for k, s in enumerate(syls):
            band = [ln for ln in page['hlines'] if s['top'] + 0.35 * size <= ln[2] <= s['top'] + 1.5 * size and ln[1] - ln[0] > 1.0 * sp]
            hit = [ln for ln in band if s['x1'] - 1 <= ln[0] <= s['x1'] + 2.5 * sp]
            # a line is the syllable's immediately left of it: in "And I___" the line starts within reach of "And"
            # too, but "I" stands between
            hit = [ln for ln in hit if not any(u is not s and u['x0'] >= s['x1'] - 0.1 and u['x1'] <= ln[0] + 1 for u in syls)]
            for ln in hit: consumed.add((pi, tuple(ln)))
            entry = [s['t'], bool(hit), f"p{page['n']} system {si + 1}", bool(s.get('hyph'))]
            printed[lanes[lane]].append(entry)
            if any(ln[1] > right - 2 * sp for ln in hit):
                runs[(pi, si)].append((s['top'], entry, False, lane))
            elif not hit and k == len(syls) - 1 and s['x1'] > right - 12 * sp:
                runs[(pi, si)].append((s['top'], entry, True, lane))    # its whole line may be on the next system
    bad = []
    for pi, page in enumerate(E.pages):
        sp = page['sp']
        tops = sorted({x['top'] for r in rows if r[0] == pi for x in r[4]})
        for si, sy in enumerate(page['systems']):
            left = sy[0]['x0']
            lead = sorted((ln for ln in page['hlines'] if ln[1] - ln[0] > 1.0 * sp and ln[0] < left + 15 * sp
                           and E.home(page, ln[2])[0] == si and (pi, tuple(ln)) not in consumed), key=lambda ln: ln[2])
            prev = [k for k in runs if next_system(E, *k) == (pi, si)]
            ran = sorted(runs[prev[0]], key=lambda r: r[0]) if prev else []
            must = [r for r in ran if not r[2]]
            maybe = [r for r in ran if r[2]]
            if len(lead) < len(must):
                pass                                  # a line may end exactly at the margin
            extra = len(lead) - len(must)
            # Dorico draws the leading segment on its own lyric line: match by lane where the lanes say so
            lead_lanes = [E.home(page, ln[2] - 0.75 * E.lyric_size)[1] for ln in lead]
            by_lane = [r for r in maybe if r[3] in lead_lanes and r[3] not in [m[3] for m in must]]
            pick = by_lane if by_lane else maybe[:max(extra, 0)]
            for r in pick[:max(extra, 0)]:
                r[1][1] = True                        # its line is the leading segment here
            for ln in lead[:len(must) + len(maybe)]:
                consumed.add((pi, tuple(ln)))
        for ln in page['hlines']:
            if ln[1] - ln[0] <= 1.0 * sp or (pi, tuple(ln)) in consumed: continue
            si, lane = E.home(page, ln[2])
            in_band = any(t + 0.35 * size <= ln[2] <= t + 1.5 * size for t in tops)
            at_left = si is not None and lane is not None and ln[0] < page['systems'][si][0]['x0'] + 15 * sp
            if in_band or at_left:
                bad.append(f"p{page['n']}: printed line x{ln[0]:.0f}-{ln[1]:.0f} y{ln[2]:.0f} belongs to no syllable")
    # compare with the MusicXML, part by part, by aligning the syllable texts
    matched = skipped = 0
    pairs = []                        # (part, printed entry, file syllable), aligned
    for part in root.findall('part'):
        nm = names[part.get('id')]
        if nm not in printed: continue
        xs = []
        nts = notes_of(part)
        for i, (mn, n, v, _) in enumerate(nts):
            fig = None
            if any(x.get('type') == 'start' for x in n.findall('tie')):
                held = int(n.findtext('duration') or 0)
                for mn2, n2, v2, _ in nts[i + 1:]:
                    if v2 != v or n2.find('chord') is not None: continue
                    if not any(x.get('type') == 'stop' for x in n2.findall('tie')) or n2.find('lyric') is not None: break
                    held += int(n2.findtext('duration') or 0)
                    if not any(x.get('type') == 'start' for x in n2.findall('tie')): break
                fig = (n.findtext('type'), held)
            for l in n.findall('lyric'):
                e = l.find('extend')
                slurred = any(x.get('type') == 'start' for x in n.iter('slur'))
                mid = (l.findtext('syllabic') or 'single') in ('begin', 'middle')
                xs.append((l.findtext('text') or '', e is not None and e.get('type') != 'stop', mn, slurred or mid,
                           None if mid else fig))
        ps = printed[nm]
        sm = difflib.SequenceMatcher(a=[t.strip() for t, *_ in ps], b=[x[0].strip() for x in xs], autojunk=False)
        blocks = sm.get_matching_blocks()
        for a0, b0, n in blocks:
            for k in range(n):
                pairs.append((nm, ps[a0 + k], xs[b0 + k]))
        skipped += len(xs) - sum(b[2] for b in blocks)
        lost = len(ps) - sum(b[2] for b in blocks)
        if lost:
            bad.append(f"{nm}: {lost} printed syllable(s) could not be matched to the file's lyrics - a missing or misspelt syllable?")
    # a word-end held only by a tie whose line the engraver dropped: most of the same words on the same figure
    # (note value, length tied through) print one, so the file gives it one too (SKILL.md 2.5)
    fig_lined = defaultdict(list)
    for nm, (t, has, *_), (xt, ext, mn, slurred, fig) in pairs:
        if fig: fig_lined[(xt.strip(), fig)].append(has)
    for nm, (t, has, where, hyph), (xt, ext, mn, slurred, fig) in pairs:
        matched += 1
        if ext and not has and (slurred or hyph):
            continue          # a slurred or mid-word melisma keeps its line even where none is printed, or only a hyphen is (SKILL.md 2.5)
        if ext and not has and fig:
            lined = fig_lined[(xt.strip(), fig)]
            if sum(lined) / len(lined) > 0.5:
                continue
        if has != ext:
            bad.append(f"{nm} bar {mn} {xt!r}: PDF {'prints' if has else 'has no'} extension line, "
                       f"file {'has' if ext else 'has no'} <extend/>")
    if unknown:
        bad.append(f"lyric lines in lanes {unknown} have no part: add them to --lanes")
    summary = (f'{matched} printed syllables compared, {len(bad)} disagreement(s)'
               + (f'; {skipped} syllable(s) in the file are not printed for that part (copied from another line), not compared' if skipped else ''))
    report(10, 'Extension lines match the PDF', 'FAIL' if bad else 'PASS', summary, bad)


def next_system(E, pi, si):
    if si + 1 < len(E.pages[pi]['systems']): return pi, si + 1
    for q in range(pi + 1, len(E.pages)):
        if E.pages[q]['systems']: return q, 0
    return None


HEADS = {0xF0CF, 0xF0FA, 0xF077, 0x153, 0x2D9, 0xE0A2, 0xE0A3, 0xE0A4,
         0xF4BC, 0xF4BD, 0xF4BE, 0xE0A9}   # Dorico's Bravura writes its noteheads at the optional code points F4BC-F4BE



def whole_head(t, font):
    """the whole-note head of the Sibelius fonts, 'w': HelsinkiStd, OpusStd, and plain Opus (a Sibelius PDF whose
    Opus text layer gives 'w' at 0x77, 2026-12-24: its last bar of whole notes was dropped as a courtesy key)"""
    base = font.split('+')[-1]
    return t == 'w' and ('Helsinki' in base or 'OpusStd' in base or base == 'Opus')

def head_staff(page, c, st):
    """the staff a notehead belongs to: the nearest one, unless the head sits outside it on a stem whose far end
    is inside another staff (the low notes of a piano RH chord hanging on ledger lines nearer the LH staff)"""
    mid = lambda s: (s['lines'][0] + s['lines'][4]) / 2
    s = min(st, key=lambda s: abs(mid(s) - c['y']))
    if s['lines'][0] <= c['y'] <= s['lines'][4]: return s
    sp = (s['lines'][4] - s['lines'][0]) / 4
    for x, t, b in page['vlines']:
        if b - t < 1.5 * sp or not (abs(x - c['x0']) < 0.9 or abs(x - c['x1']) < 0.9): continue
        if not (t - 0.7 * sp <= c['y'] <= b + 0.7 * sp): continue
        far = t if abs(t - c['y']) > abs(b - c['y']) else b
        s2 = next((o for o in st if o['lines'][0] - 0.1 <= far <= o['lines'][4] + 0.1), None)
        if s2 is None or s2 is s: continue
        if min(s['lines'][0], s2['lines'][0]) < c['y'] < max(s['lines'][4], s2['lines'][4]): return s2
    # no stem found to settle it: a head on ledger lines between two systems (a piano's bass octave two ledger lines
    # under the left hand, nearer the next system's top staff) belongs to the staff whose grid it sits on, where the
    # nearest staff's grid misses it by a third of a half-space or more and another staff within 10 spaces takes it
    # exactly (2026-12-24, a Sibelius TB + piano score: 12 heads read as off the grid)
    frac = lambda o: abs(((c['y'] - o['lines'][0]) / ((o['lines'][4] - o['lines'][0]) / 8)) % 1 - 0.5)   # 0.5 = on grid
    if frac(s) < 0.25:
        near = [o for o in st if o is not s and min(abs(c['y'] - o['lines'][0]), abs(c['y'] - o['lines'][4])) < 10 * sp
                and frac(o) > 0.4]
        if near: return min(near, key=lambda o: abs(mid(o) - c['y']))
    return s


def check_grid(E):
    """12: every notehead sits a whole number of half staff spaces from its staff's top line."""
    offs = []
    for page in E.pages:
        sp = page['sp']
        st = [s for sy in page['systems'] for s in sy]
        for c in page['chars']:
            if not any(f in c['font'] for f in MUSIC_FONTS): continue
            code = ord(c['t'][0])
            if code not in HEADS and not whole_head(c['t'], c['font']) and c.get('sym') not in music_fonts.HEADS: continue
            s = head_staff(page, c, st)
            # each staff's own space: a score can set the piano smaller than the voices
            d = (c['y'] - s['lines'][0]) / ((s['lines'][4] - s['lines'][0]) / 8)
            offs.append((d, page['n'], c['x0']))
    if not offs:
        return report(12, 'Noteheads on the grid', 'NOT RUN', 'no noteheads recognised (music font not in the list)')
    base = statistics.median([d - round(d) for d, _, _ in offs])      # font baseline offset, if any
    E.grid_base = base
    bad = [f'p{pn} x{x:.0f}: {d - base:.2f} half-spaces' for d, pn, x in offs if abs((d - base) - round(d - base)) > 0.15]
    report(12, 'Noteheads on the grid', 'FAIL' if bad else 'PASS',
           f'{len(offs)} noteheads, {len(bad)} off the grid' + (f' (font offset {base:+.2f})' if abs(base) > 0.05 else ''), bad[:20])


COLUMN_SYMS = music_fonts.HEADS | music_fonts.X_HEADS | (music_fonts.RESTS - {'restWhole'})


def pdf_bars(E):
    """[(page, system, x from, x to)] for every bar the engraving prints, in reading order.
    A bar is a stretch between two vertical lines that cross every staff of the system; a
    stretch with no note or rest in it is a courtesy key or time at a system's end, and is dropped."""
    out = []
    for page in E.pages:
        sp = page['sp']
        for sy in page['systems']:
            top, bot = sy[0]['lines'][0], sy[-1]['lines'][4]
            cover = defaultdict(set)
            for x, t, b in page['vlines']:
                for k, s in enumerate(sy):
                    if t <= s['lines'][0] + 0.6 and b >= s['lines'][4] - 0.6: cover[round(x)].add(k)
            bars = []
            for x in sorted(x for x, ks in cover.items() if len(ks) == len(sy)):
                if bars and x - bars[-1] < 4: bars[-1] = x; continue
                bars.append(x)
            glyphs = sorted(c['x0'] for c in page['chars'] if any(f in c['font'] for f in MUSIC_FONTS)
                            and top - 6 * sp < c['y'] < bot + 6 * sp
                            and (ord(c['t'][0]) in HEADS | {0xF0E4, 0xF0CE, 0xF0EE, 0xF0C5, 0x2030, 0x152, 0xD3, 0xE4E3, 0xE4E4, 0xE4E5, 0xE4E6, 0xE4E7}
                                 or whole_head(c['t'], c['font'])
                                 or c.get('sym') in COLUMN_SYMS))
            # whole-bar rests (music_fonts fonts only): a bar of nothing else is a bar, with no attack column
            whole = [c['x0'] for c in page['chars'] if c.get('sym') == 'restWhole' and top - 6 * sp < c['y'] < bot + 6 * sp]
            for a, b in zip(bars, bars[1:]):
                g = [x for x in glyphs if a + 1 < x < b - 1]
                c = []
                for x in g:
                    if c and x - c[-1][0] < 1.9 * sp: c[-1].append(x)   # a second prints its heads one head-width apart
                    else: c.append([x])
                if c:
                    out.append((page, sy, a, b, len(c)))
                elif any(a + 1 < x < b - 1 for x in whole):
                    out.append((page, sy, a, b, 0))
    return out


def check_onsets(root, E):
    """11: notes that start together in the file start at one x in the PDF.
    Compares, bar by bar, the number of distinct onsets across all parts with the number of
    distinct note/rest columns the engraving prints."""
    ons = defaultdict(set)
    for part in root.findall('part'):
        for mn, n, v, t in notes_of(part):
            r = n.find('rest')
            if r is not None and r.get('measure') == 'yes': continue
            if n.findtext('type') is None and r is not None: continue
            ons[mn].add(t)
    order = [m.get('number') for m in root.find('part').findall('measure')]
    cols = [c for *_, c in pdf_bars(E)]
    if len(cols) != len(order):
        return report(11, 'Cross-staff onset alignment', 'NOT RUN',
                      f'PDF bar count {len(cols)} does not match the file ({len(order)}); first-bar or pickup layout not understood')
    bad = [f'bar {mn}: {len(ons[mn])} onset(s) in the file, {c} column(s) in the PDF'
           for mn, c in zip(order, cols) if c and len(ons[mn]) != c]
    report(11, 'Cross-staff onset alignment', 'WARN' if bad else 'PASS',
           f'{len(bad)} bar(s) where the file and the engraving disagree on how many attack points there are' if bad
           else 'every bar has as many attack points as the engraving has columns', bad)


CLEF_REF = {'G': 4 * 7 + 4, 'F': 3 * 7 + 3, 'C': 4 * 7 + 0}     # the note on the clef's line: G4, F3, C4 (diatonic)


def file_positions(root):
    """{(bar index, staff index in the system): {half-spaces below the top line}} for every notehead
    the file would print, each read with the clef in force at its onset. Staves are counted over the
    parts in file order (a part with <staves>2</staves> takes two)."""
    pos = defaultdict(set)
    base = 0
    for part in root.findall('part'):
        nst, div = 1, 1
        clefs = {}                      # staff number -> [(bar index, onset, top-line diatonic)]
        shifts = {}                     # staff number -> [(bar index, onset, diatonic steps the heads print up)]
        for bi, m in enumerate(part.findall('measure')):
            t = F(0)
            last = F(0)
            for e in m:
                if e.tag == 'attributes':
                    if e.find('divisions') is not None: div = int(e.findtext('divisions'))
                    if e.find('staves') is not None: nst = int(e.findtext('staves'))
                    for c in e.findall('clef'):
                        k = int(c.get('number', '1'))
                        line = int(c.findtext('line') or {'G': 2, 'F': 4, 'C': 3}.get(c.findtext('sign'), 2))
                        ref = CLEF_REF.get(c.findtext('sign'))
                        if ref is None: continue
                        ref += 7 * int(c.findtext('clef-octave-change') or 0)
                        clefs.setdefault(k, []).append((bi, t, ref + 2 * (5 - line)))
                elif e.tag == 'direction' and e.find('direction-type/octave-shift') is not None:
                    # an 8va / 8vb line: the heads under it print an octave from the written pitch
                    o = e.find('direction-type/octave-shift')
                    sz = int(o.get('size', '8'))
                    shift = {'up': 7, 'down': -7}.get(o.get('type'), 0) * {8: 1, 15: 2}.get(sz, 1)
                    at = t + (F(int(e.findtext('offset')), div) if e.find('offset') is not None else 0)
                    shifts.setdefault(int(e.findtext('staff') or 1), []).append((bi, at, shift))
                elif e.tag == 'backup':
                    t -= F(int(e.findtext('duration')), div)
                elif e.tag == 'forward':
                    t += F(int(e.findtext('duration')), div)
                elif e.tag == 'note':
                    on = last if e.find('chord') is not None else t
                    if e.find('chord') is None:
                        last = t
                        if e.find('grace') is None: t += F(int(e.findtext('duration') or 0), div)
                    p = e.find('pitch')
                    if p is None: continue
                    k = int(e.findtext('staff') or 1)
                    cl = [c for c in clefs.get(k, []) if (c[0], c[1]) <= (bi, on)]
                    if not cl: continue
                    d = 7 * int(p.findtext('octave')) + STEPS.index(p.findtext('step'))
                    sh = [s_ for s_ in shifts.get(k, []) if (s_[0], s_[1]) <= (bi, on)]
                    if sh: d += sh[-1][2]
                    pos[(bi, base + k - 1)].add(cl[-1][2] - d)
        base += nst
    return pos, base


def check_pitches(root, E):
    """17: the staff positions of the noteheads printed in each bar of each staff are the ones
    the file's pitches would print at. Reads the page with this script's own staff finder, so a
    staff misread by the extractor (ledger lines taken for staff lines: every note a line off)
    cannot pass by agreeing with itself."""
    fpos, nst = file_positions(root)
    order = [m.get('number') for m in root.find('part').findall('measure')]
    bars = pdf_bars(E)
    if len(bars) != len(order):
        return report(17, 'Noteheads match the pitches', 'NOT RUN',
                      f'PDF bar count {len(bars)} does not match the file ({len(order)})')
    bad, skipped, seen = [], 0, 0
    runs = defaultdict(list)
    for bi, (page, sy, a, b, _) in enumerate(bars):
        if len(sy) != nst: skipped += 1; continue
        sp = page['sp']
        allst = [s for y in page['systems'] for s in y]
        got = defaultdict(set)
        for c in page['chars']:
            if not any(f in c['font'] for f in MUSIC_FONTS) or not (a + 1 < c['x0'] < b - 1): continue
            code = ord(c['t'][0])
            if code not in HEADS and not whole_head(c['t'], c['font']) and c.get('sym') not in music_fonts.HEADS: continue
            s = head_staff(page, c, allst)
            if not any(s is x for x in sy): continue
            k = next(i for i, x in enumerate(sy) if x is s)
            got[k].add(round((c['y'] - s['lines'][0]) / ((s['lines'][4] - s['lines'][0]) / 8) - E.grid_base))
        for k in range(nst):
            seen += 1
            want = fpos.get((bi, k), set())
            if got[k] != want:
                sh = {dd for dd in range(-9, 10) if dd and {w + dd for w in want} == got[k] and want}
                what = (f'every head {min(sh, key=abs):+d} half-space(s) from the file' if sh else
                        f'PDF only {sorted(got[k] - want)}, file only {sorted(want - got[k])}')
                bad.append(f'bar {order[bi]}, staff {k + 1} of the system: {what}')
                runs[k].append(bi)
    if not seen:
        return report(17, 'Noteheads match the pitches', 'NOT RUN',
                      f'no system has as many staves as the file ({nst}): hidden staves, not understood')
    note = f'; {skipped} bar(s) on systems with a different staff count not compared' if skipped else ''
    report(17, 'Noteheads match the pitches', 'FAIL' if bad else 'PASS',
           (f'{len(bad)} bar-staff(s) of {seen} where the printed heads and the file disagree' if bad
            else f'{seen} bar-staves compared, printed heads and file pitches agree') + note, bad)


SYM_ACC = {'accidentalFlat': -1, 'accidentalNatural': 0, 'accidentalSharp': 1, 'accidentalDoubleSharp': 2,
           'accidentalDoubleFlat': -2}
LEGACY_ACC = {0xF023: 1, 0xF06E: 0, 0xF062: -1, 0x23: 1, 0x6E: 0, 0x62: -1}     # Opus (F0xx), OpusStd / Helsinki (Mac Roman)
SMUFL_ACC = {0xE260: -1, 0xE261: 0, 0xE262: 1, 0xE263: 2, 0xE264: -2}
FIFTHS_STEPS = 'FCGDAEB'


def acc_of(c):
    """the alteration an accidental glyph prints, or None: notation fonts only (not chord-symbol or text fonts)"""
    f = c['font'].split('+')[-1]
    if not any(m in f for m in MUSIC_FONTS) or any(w in f for w in ('Text', 'Chord', 'Special')): return None
    if c.get('sym') in SYM_ACC: return SYM_ACC[c['sym']]
    cp = ord(c['t'][0]) if c['t'] else 0
    if f.startswith(('Opus', 'Helsinki')): return LEGACY_ACC.get(cp if cp >= 0xF000 or f != 'Opus' else -1)
    return SMUFL_ACC.get(cp)


def file_accidentals(root):
    """{(bar index, staff index in the system): [(position, alter, needs a sign, tie continuation)]}: every printed
    notehead the file writes, at the staff position it prints at (clef, octave shifts), with whether the rules of
    notation need an accidental before it: the key, the accidentals earlier in the bar on that line or space (all
    voices of the staff), and none on a note tied over from the bar before"""
    out = defaultdict(list)
    base = 0
    for part in root.findall('part'):
        nst, div, fifths = 1, 1, 0
        clefs, shifts = {}, {}
        for bi, m in enumerate(part.findall('measure')):
            t, last = F(0), F(0)
            notes = []
            for e in m:
                if e.tag == 'attributes':
                    if e.find('divisions') is not None: div = int(e.findtext('divisions'))
                    if e.find('staves') is not None: nst = int(e.findtext('staves'))
                    if e.find('key/fifths') is not None: fifths = int(e.findtext('key/fifths'))
                    for c in e.findall('clef'):
                        k = int(c.get('number', '1'))
                        line = int(c.findtext('line') or {'G': 2, 'F': 4, 'C': 3}.get(c.findtext('sign'), 2))
                        ref = CLEF_REF.get(c.findtext('sign'))
                        if ref is None: continue
                        ref += 7 * int(c.findtext('clef-octave-change') or 0)
                        clefs.setdefault(k, []).append((bi, t, ref + 2 * (5 - line)))
                elif e.tag == 'direction' and e.find('direction-type/octave-shift') is not None:
                    o = e.find('direction-type/octave-shift')
                    shift = {'up': 7, 'down': -7}.get(o.get('type'), 0) * {8: 1, 15: 2}.get(int(o.get('size', '8')), 1)
                    at = t + (F(int(e.findtext('offset')), div) if e.find('offset') is not None else 0)
                    shifts.setdefault(int(e.findtext('staff') or 1), []).append((bi, at, shift))
                elif e.tag == 'backup':
                    t -= F(int(e.findtext('duration')), div)
                elif e.tag == 'forward':
                    t += F(int(e.findtext('duration')), div)
                elif e.tag == 'note':
                    on = last if e.find('chord') is not None else t
                    if e.find('chord') is None:
                        last = t
                        if e.find('grace') is None: t += F(int(e.findtext('duration') or 0), div)
                    pt = e.find('pitch')
                    if pt is None: continue
                    k = int(e.findtext('staff') or 1)
                    cl = [c for c in clefs.get(k, []) if (c[0], c[1]) <= (bi, on)]
                    if not cl: continue
                    d = 7 * int(pt.findtext('octave')) + STEPS.index(pt.findtext('step'))
                    sh = [s_ for s_ in shifts.get(k, []) if (s_[0], s_[1]) <= (bi, on)]
                    if sh: d += sh[-1][2]
                    alt = round(float(pt.findtext('alter') or 0))
                    tied = any(x.get('type') == 'stop' for x in e.findall('tie'))
                    notes.append((on, k, cl[-1][2] - d, pt.findtext('step'), alt, tied, fifths, d))
            state = {}     # by written pitch (a clef change mid-bar moves a line to another pitch)
            for on, k, pos, step, alt, tied, fi, d in sorted(notes, key=lambda n: n[0]):
                key_alt = (1 if step in FIFTHS_STEPS[:fi] else 0) if fi >= 0 else (-1 if step in FIFTHS_STEPS[::-1][:-fi] else 0)
                cur = state.get((k, d), key_alt)
                needs = (not tied) and alt != cur
                if not tied: state[(k, d)] = alt
                out[(bi, base + k - 1)].append((pos, alt, needs, tied))
        base += nst
    return out


def check_accidentals(root, E):
    """18: every accidental printed is the file's alteration of the note it stands before, and every note whose
    pitch needs a sign (key, bar so far, ties) has one printed. A key signature is the first |fifths| signs of a
    staff at a system's start or a key change, before its first note. A sign printed where the rules need none is
    a courtesy sign: listed, not a failure. Same bars and staff counts as check 17."""
    facc = file_accidentals(root)
    nst = file_positions(root)[1]      # every staff, an unpitched one included
    order = [m.get('number') for m in root.find('part').findall('measure')]
    bars = pdf_bars(E)
    name = 'Accidentals match the pitches'
    if len(bars) != len(order):
        return report(18, name, 'NOT RUN', f'PDF bar count {len(bars)} does not match the file ({len(order)})')
    keys, fi = [], 0      # the key in force at each bar, and whether it changes there
    for m in root.find('part').findall('measure'):
        new = m.find('attributes/key/fifths')
        keys.append((int(new.text) if new is not None else fi, new is not None)); fi = keys[-1][0]
    bad, courtesy, seen, n_acc, skipped, n_keysig = [], [], 0, 0, 0, 0
    prev_sys = None
    for bi, (page, sy, a, b, _) in enumerate(bars):
        first_of_sys = sy is not prev_sys; prev_sys = sy
        if len(sy) != nst or nst == 0: skipped += 1; continue
        allst = [s for y in page['systems'] for s in y]
        heads, accs = [], []
        for c in page['chars']:
            if not (a + 1 < c['x0'] < b - 1) or not any(f in c['font'] for f in MUSIC_FONTS): continue
            code = ord(c['t'][0]) if c['t'] else 0
            if code in HEADS or whole_head(c['t'], c['font']) or c.get('sym') in music_fonts.HEADS:
                s = head_staff(page, c, allst)
                if any(s is x for x in sy): heads.append((c, s))
            else:
                al = acc_of(c)
                # this system's signs only: the staff nearest the sign is one of its staves
                if al is not None and any(head_staff(page, c, allst) is x for x in sy): accs.append((c, al))
        # each sign to the nearest head right of it on its line or space (a chord's signs stack up to ~5 SP left)
        printed = defaultdict(list)
        for c, al in sorted(accs, key=lambda q: q[0]['x0']):
            cand = [(h['x0'] - c['x0'], h, s) for h, s in heads
                    if abs(h['y'] - c['y']) < 0.35 * (s['lines'][4] - s['lines'][0]) / 4 and 0.3 < h['x0'] - c['x0'] < 6 * (s['lines'][4] - s['lines'][0]) / 4]
            if cand:
                _, h, s = min(cand, key=lambda q: q[0])
                k = next(i for i, x in enumerate(sy) if x is s)
                pos = round((h['y'] - s['lines'][0]) / ((s['lines'][4] - s['lines'][0]) / 8) - getattr(E, 'grid_base', 0))
                printed[k].append((c['x0'], pos, al, h['x0']))
            else:
                s = min(sy, key=lambda s: abs((s['lines'][0] + s['lines'][4]) / 2 - c['y']))
                printed[next(i for i, x in enumerate(sy) if x is s)].append((c['x0'], None, al, None))
        fi_, change = keys[bi]
        for k in range(nst):
            seen += 1
            row = sorted(printed[k], key=lambda r: r[0])
            if first_of_sys or change:
                # the key signature: the first |fifths| signs before the staff's first head (and the naturals a
                # change prints first to cancel the old key)
                h0 = min((h['x0'] for h, s in heads if s is sy[k]), default=b)
                lead = [r for r in row if r[0] < h0 - 0.5]
                n_key = abs(fi_) + (sum(1 for r in lead if r[2] == 0) if change else 0)
                n_keysig += min(n_key, len(lead))
                row = row[min(n_key, len(lead)):]
            # a sign standing before no head (a key change at a system's end, a cautionary sign over a rest)
            loose = [r for r in row if r[1] is None]
            row = [r for r in row if r[1] is not None]
            for x, _, al, _ in loose:
                bad.append(f'bar {order[bi]}, staff {k + 1}: printed {"bb b n # x".split()[al + 2]} at x {x:.0f} stands before no notehead')
            notes = facc.get((bi, k), [])
            used = set()
            for x, pos, al, hx in row:
                n_acc += 1
                hit = [i for i, n in enumerate(notes) if n[0] == pos and n[1] == al and i not in used]
                if not hit:
                    there = sorted({n[1] for n in notes if n[0] == pos})
                    bad.append(f'bar {order[bi]}, staff {k + 1}: printed {"bb b n # x".split()[al + 2]} at position {pos}; '
                               f'the file has {there if there else "no note there"}')
                    continue
                needing = [i for i in hit if notes[i][2]]
                i = needing[0] if needing else hit[0]
                used.add(i)
                if not notes[i][2]:
                    courtesy.append(f'bar {order[bi]}, staff {k + 1}: {"bb b n # x".split()[al + 2]} at position {pos} (courtesy)')
            for i, (pos, al, needs, tied) in enumerate(notes):
                if needs and i not in used and not any(j in used for j, n in enumerate(notes) if n[0] == pos and n[1] == al and n[2]):
                    bad.append(f'bar {order[bi]}, staff {k + 1}: the file\'s {"bb b n # x".split()[al + 2]} at position {pos} '
                               f'needs a sign the page does not print')
                    used.add(i)
    if not seen:
        return report(18, name, 'NOT RUN', f'no system has as many staves as the file ({nst}): hidden staves, not understood')
    note = f'; {skipped} bar(s) on systems with a different staff count not compared' if skipped else ''
    report(18, name, 'FAIL' if bad else 'PASS',
           f'{seen} bar-staves, {n_acc} printed signs (and {n_keysig} in key signatures): {len(bad)} disagreement(s), '
           f'{len(courtesy)} courtesy sign(s)' + note,
           bad + ['courtesy (not failures): ' + c for c in courtesy])


# ----------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('score')
    ap.add_argument('--pdf')
    ap.add_argument('--lanes', help='"0a=Tenor,0b=Lead,1a=Baritone,1b=Bass"')
    ap.add_argument('--original')
    ap.add_argument('--render')
    ap.add_argument('--xsd')
    ap.add_argument('--lyric-font'); ap.add_argument('--lyric-size', type=float)
    a = ap.parse_args()
    root, names = load(a.score)
    out_dir = os.path.dirname(os.path.abspath(a.score))

    check_xsd(a.score, a.xsd)
    check_bars(root, names)
    check_ranges(root, names)
    check_qc(a.score)
    check_render(a.score, a.render)
    check_instructions(a.pdf)
    report(7, 'Judgment calls handed back', 'MANUAL', 'list every divisi bar, duplicated lyric, literal-rest reading and fixed typo in the handback')
    check_ties(root, names)
    check_words(root, names, out_dir)
    if a.pdf:
        try:
            E = Engraving(a.pdf, a.lyric_font, a.lyric_size)
        except Exception as ex:
            E = None
            for n, nm in ((10, 'Extension lines match the PDF'), (11, 'Cross-staff onset alignment'), (12, 'Noteheads on the grid'), (17, 'Noteheads match the pitches'), (18, 'Accidentals match the pitches')):
                report(n, nm, 'NOT RUN', f'could not read the PDF: {ex}')
        if E:
            if a.lanes:
                lanes = dict(kv.split('=', 1) for kv in a.lanes.split(','))
            else:
                per_sys = {len(sy) for p in E.pages for sy in p['systems']}
                pn = [names[p.get('id')] for p in root.findall('part')]
                lanes = {f'{k}b': pn[k] for k in range(len(pn))} if per_sys == {len(pn)} else None
            if lanes:
                missing = [v for v in lanes.values() if v not in names.values() and v != '-']
                if missing:
                    report(10, 'Extension lines match the PDF', 'NOT RUN', f'--lanes names parts the file does not have: {missing}')
                else:
                    check_extender_lines(root, names, E, lanes)
            else:
                report(10, 'Extension lines match the PDF', 'NOT RUN',
                       'the PDF has fewer staves than the file has parts (a closed score): pass --lanes')
            check_onsets(root, E)
            check_grid(E)
            if hasattr(E, 'grid_base'): check_pitches(root, E); check_accidentals(root, E)
            else:
                report(17, 'Noteheads match the pitches', 'NOT RUN', 'no noteheads recognised (see check 12)')
                report(18, 'Accidentals match the pitches', 'NOT RUN', 'no noteheads recognised (see check 12)')
    else:
        for n, nm in ((10, 'Extension lines match the PDF'), (11, 'Cross-staff onset alignment'), (12, 'Noteheads on the grid'), (17, 'Noteheads match the pitches'), (18, 'Accidentals match the pitches')):
            report(n, nm, 'NOT RUN', 'needs --pdf')
    check_shared_staff(root)
    check_extend_runs(root, names, a.original)
    check_layout(a.score, root)
    check_original(root, names, a.original)

    results.sort()
    w = max(len(r[1]) for r in results)
    print(f'Step 5 checks for {os.path.basename(a.score)}' + (f' against {os.path.basename(a.pdf)}' if a.pdf else ''))
    for n, name, status, summary in results:
        print(f'{n:>3}  {name:<{w}}  {status:<8} {summary}')
    for n, name, status, summary in results:
        if details[n] and status in ('FAIL', 'WARN', 'MANUAL'):
            print(f'\n{n}. {name}')
            for l in details[n][:40]: print(f'    {l}')
            if len(details[n]) > 40: print(f'    ... and {len(details[n]) - 40} more')
    sys.exit(1 if any(r[2] == 'FAIL' for r in results) else 0)


if __name__ == '__main__':
    main()
