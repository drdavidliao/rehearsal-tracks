#!/usr/bin/env python3
"""Spell out "Ped. ad lib." for playback: choose where a pianist would change the pedal, write it as hidden MIDI text.

    python3 pedal.py IN.musicxml OUT.musicxml [--part NAME] [--change BAR.BEAT ...] [--no-change BAR[.BEAT] ...]
                     [--dry BAR[-BAR] ...] [--report REPORT.txt]
    python3 pedal.py --check IN.musicxml OUT.musicxml [--part NAME]

For a playback copy (the Cantai file), never the print file. Sibelius plays a "Ped. ad lib." as no pedal at all. It does
play text of the form ~C64,127 (pedal down) and ~C64,0 (up), and hides any text that starts with ~ (Sibelius Reference,
"MIDI Messages": "Sustain Pedal", "Hiding MIDI Messages").

Each change is written the way a foot does it: up on the new chord, down again a moment later (about a tenth of a second,
a 32nd at a slow tempo), so the old harmony stops as the new one speaks and the new notes are caught while the keys are
still down. One text saying both at the same instant could catch the old notes' tails. The marks go on every staff of
the part, because a MIDI message belongs to the staff it is attached to.

Where to change is the cheapest path over all the part's note onsets. Expensive: steps and semitones ringing together
(the lower the worse; high melody notes hardly count) and a new bass under an old one. Each change costs a little, more
where no bass note is struck or off the beat, and a pedal held past a bar costs a little more per beat.
Always: up just before a caesura or breath mark in any part (Sibelius inserts silence there), up where the part rests
on every staff for a beat or more, a fresh pedal at repeat signs and double-back points, dry where half the notes or more
are staccato. --change / --no-change / --dry overrule it (beats count in the bar's own beat unit, from 1:
14.2.5; --no-change 65, a bar alone, means nowhere after its first beat).

Stops if the part already has pedal lines: Sibelius plays those. Run on the output of cantai_mode.py, last.
--check proves OUT is IN plus pedal text and nothing else, that downs and ups alternate on every staff, and lists any low
clash or bass change left ringing. Standard library only."""
import argparse, copy, re, sys
import xml.etree.ElementTree as ET
from bisect import bisect, bisect_left
from fractions import Fraction as F

STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
UP, DOWN = '~C64,0', '~C64,127'


def find_part(root, name):
    names = {sp.get('id'): (sp.findtext('part-name') or '') for sp in root.iter('score-part')}
    if name:
        hit = [p for p in root.findall('part') if names[p.get('id')].lower() == name.lower()]
    else:
        hit = [p for p in root.findall('part') if re.search(r'piano|keyboard', names[p.get('id')], re.I)]
    if len(hit) != 1:
        sys.exit(f'{len(hit)} parts match; parts are {list(names.values())}: say which with --part')
    return hit[0]


class Bars:
    """every measure of a part: start, length, beat unit (in quarters), divisions at its end"""
    def __init__(self, part):
        self.start, self.len, self.beat, self.num, self.divs, self.el = [], [], [], [], [], []
        t, div, beat = F(0), 1, F(1)
        for m in part.findall('measure'):
            cur = top = F(0)
            for e in m:
                if e.tag == 'attributes':
                    if e.findtext('divisions'): div = int(e.findtext('divisions'))
                    if e.findtext('time/beat-type'):
                        bt, b = int(e.findtext('time/beat-type')), int(re.match(r'\d+', e.findtext('time/beats'))[0])
                        beat = F(4, bt) * (3 if bt >= 8 and b % 3 == 0 and b > 3 else 1)
                d = F(int(e.findtext('duration') or 0), div)
                if e.tag == 'backup': cur -= d
                elif e.tag == 'forward' or (e.tag == 'note' and e.find('chord') is None and e.find('grace') is None): cur += d
                top = max(top, cur)
            self.start.append(t); self.len.append(top); self.beat.append(beat)
            self.num.append(m.get('number')); self.divs.append(div); self.el.append(m); t += top
        self.end = t

    def at(self, t):
        return max(i for i, s in enumerate(self.start) if s <= t)

    def name(self, t):
        i = self.at(t); b = (t - self.start[i]) / self.beat[i] + 1
        return f'{self.num[i]}.{float(b):g}'

    def time(self, text):
        bar, _, beat = text.partition('.')
        if bar not in self.num: sys.exit(f'no bar {bar}')
        i = self.num.index(bar)
        return self.start[i] + (F(beat or '1') - 1) * self.beat[i]


def notes_of(part, bars):
    """[on, off, midi, staff, staccato], ties joined; gaps: the ends of notes carrying a caesura or breath mark"""
    out, gaps, open_ = [], set(), {}
    div = 1
    for i, m in enumerate(bars.el if part is bars.part else part.findall('measure')):
        cur = last = F(0)
        for e in m:
            if e.tag == 'attributes' and e.findtext('divisions'): div = int(e.findtext('divisions'))
            d = F(int(e.findtext('duration') or 0), div)
            if e.tag == 'backup': cur -= d
            elif e.tag == 'forward': cur += d
            elif e.tag == 'note':
                if e.find('grace') is not None: continue
                on = last if e.find('chord') is not None else cur
                if e.find('chord') is None: last = cur; cur += d
                a = bars.start[i] + on; b = a + d
                if any(e.find(f'notations/articulations/{x}') is not None for x in ('caesura', 'breath-mark')): gaps.add(b)
                p = e.find('pitch')
                if p is None: continue
                midi = STEP[p.findtext('step')] + int(float(p.findtext('alter') or 0)) + 12 * (int(p.findtext('octave')) + 1)
                ties = {x.get('type') for x in e.findall('tie')}; st = int(e.findtext('staff') or 1)
                k = (midi, st)
                if 'stop' in ties and k in open_ and open_[k][1] == a: n = open_.pop(k); n[1] = b
                else:
                    n = [a, b, midi, st, e.find('notations/articulations/staccato') is not None]; out.append(n)
                if 'start' in ties: open_[k] = n
    return sorted(out, key=lambda n: (n[0], n[2])), gaps


def low(p):
    return 1.0 if p < 48 else .6 if p < 55 else .3 if p < 60 else .12 if p < 72 else .04


def clashes(S, b, attacks=()):
    """(cost, words) for notes ringing together until b: seconds and minor ninths, a new bass under an old one, and a
    new bass above it (attacks: {onset: pitch} where the left hand drops to start a new figure on the beat)"""
    tot, why = 0.0, []
    for i, x in enumerate(S):
        for y in S[i + 1:]:
            lo, hi = sorted((x[2], y[2])); iv = hi - lo
            k = {1: 3, 2: 1, 13: 2, 14: .3}.get(iv)
            if not k: continue
            since = max(x[0], y[0]); ring = float(min(b - since, 4)) - float(max(0, min(x[1], y[1]) - since))
            if ring > 0:
                c = k * low(lo) * ring; tot += c
                if c >= .9: why.append(f'{lo}+{hi} ring {ring:g}')
    bass, pcs = None, set()
    for n in S:
        if bass is not None and n[2] < bass and n[2] < 60 and n[2] % 12 != bass % 12 and bass < 64:
            c = 1.2 if n[2] % 12 in pcs else 4.0
            c *= min(1.0, float(b - n[0]) * 2); tot += c
            if c >= 2: why.append(f'bass {bass}->{n[2]}')
        bass = n[2] if bass is None else min(bass, n[2]); pcs.add(n[2] % 12)
    root = None
    for o in sorted({n[0] for n in S}):
        if o not in attacks: continue
        if root is not None and attacks[o] % 12 != root % 12 and attacks[o] > root:
            tot += 2.5 * min(1.0, float(b - o)); why.append(f'bass {root}->{attacks[o]}') if b - o >= 1 else None
        root = attacks[o] if root is None else root
    return tot, why


def bass_attacks(notes, bars):
    """{onset: pitch}: the lower staff's note on a beat, at least a fourth below the one before it or after a rest"""
    lh = max(n[3] for n in notes); out, last, off = {}, None, None
    for o in sorted({n[0] for n in notes if n[3] == lh}):
        p = min(n[2] for n in notes if n[3] == lh and n[0] == o); i = bars.at(o)
        if p < 60 and ((o - bars.start[i]) / bars.beat[i]).denominator == 1 and (last is None or p <= last - 5 or off < o):
            out[o] = p
        last = p; off = max(n[1] for n in notes if n[3] == lh and n[0] == o)
    return out


def plan(notes, gaps, bars, change=(), nochange=(), dry=(), breaks=()):
    """[(down at onset, up at)] : spans of one pedal; consecutive spans that touch are a change"""
    onsets = sorted({n[0] for n in notes}); end = bars.end; attacks = bass_attacks(notes, bars)
    sound = sorted((n[0], n[1]) for n in notes); rests, t = [], onsets[0]          # every staff silent for a beat
    for a, b in sound:
        if a - t >= bars.beat[bars.at(t)]: rests.append((t, a))
        t = max(t, b)
    if end - t >= bars.beat[-1]: rests.append((t, end))
    dry = list(dry)
    hard = sorted({onsets[0], end, *gaps, *breaks, *change} | {x for r in rests + dry for x in r})
    hard = [h for h in hard if onsets[0] <= h <= end]
    silent = rests + dry
    by_on = {}; ons = [n[0] for n in notes]
    for n in notes: by_on.setdefault(n[0], []).append(n)
    lh = max(n[3] for n in notes); prev = {}; q = None
    for o in onsets:
        s = [n[2] for n in by_on[o] if n[3] == lh]
        if s: prev[o] = q; q = min(s)

    def start_cost(o):
        s = [n[2] for n in by_on[o] if n[3] == lh]
        ringing = [n[2] for n in notes if n[0] < o < n[1]]
        bass = o in attacks or s and min(s) < 64 and min(s) <= min(ringing + [999]) and (prev[o] is None or min(s) <= prev[o] - 3 or min(s) < 45)
        i = bars.at(o); on_beat = ((o - bars.start[i]) / bars.beat[i]).denominator == 1
        return 1.0 + (0 if bass else 1.5) + (0 if on_beat else .5) + (50 if o in nochange else 0)

    out = []
    for a, b in zip(hard, hard[1:]):
        if any(x <= a and b <= y for x, y in silent): continue
        pts = [o for o in onsets if a <= o < b]
        if not pts: continue
        pts.append(b); best = {pts[0]: (0.0, None)}
        for j in range(1, len(pts)):
            c = []
            for i in range(j - 1, -1, -1):
                x, y = pts[i], pts[j]
                if y - x > 6 and i < j - 1: break
                S = sorted(([max(n[0], x), *n[1:]] for n in notes[bisect(ons, x - 8):bisect_left(ons, y)] if n[1] > x or n[0] >= x),
                           key=lambda n: (n[0], n[2]))
                ring = clashes(S, y, attacks)[0] + .5 * max(0.0, float(y - x) - 4)
                stac = [n for n in S if n[4]]
                if len(stac) * 2 >= len(S): ring += 6 * float(y - x)
                c.append((best[x][0] + (start_cost(x) if i else 0) + ring, x))
            best[pts[j]] = min(c)
        path, t = [], pts[-1]
        while best[t][1] is not None: path.append((best[t][1], t)); t = best[t][1]
        for x, y in reversed(path):
            S = [n for n in notes if x <= n[0] < y]
            if sum(n[4] for n in S) * 2 < len(S): out.append((x, y))
    return out


def tempo_map(root):
    out = []
    for part in root.findall('part'):
        b = Bars(part)
        for i, m in enumerate(b.el):
            for s in m.iter('sound'):
                if s.get('tempo'): out.append((b.start[i], float(s.get('tempo'))))
    return sorted(out) or [(F(0), 100.0)]


def write(root, part, bars, spans, gaps, notes):
    tempos = tempo_map(root); events = []
    for k, (a, b) in enumerate(spans):
        bpm = [v for t, v in tempos if t <= a][-1:] or [tempos[0][1]]
        lag = min((F(1, 16), F(1, 8), F(1, 4)), key=lambda x: abs(float(x) * 60 / bpm[0] - .1))
        struck = [n[1] - n[0] for n in notes if n[0] == a]
        while struck and lag > F(1, 16) and lag * 3 > 2 * min(struck): lag /= 2
        events.append((a + lag, DOWN))
        events.append((b - F(1, 8) if b in gaps or b == bars.end else b, UP))
    staves = max([int(x.text) for x in part.iter('staves')] + [1])
    voice = part.find('.//note/voice'); voice = voice.text if voice is not None else '1'
    for i, m in enumerate(bars.el):
        mine = [(t - bars.start[i], x) for t, x in events if bars.start[i] <= t < bars.start[i] + bars.len[i]]
        if not mine: continue
        div = bars.divs[i]; need = max((t * div).denominator for t, _ in mine)
        if need > 1:                                    # finer divisions for this bar and after, every duration scaled
            rescale(part, need); bars.divs = [d * need for d in bars.divs]; div = bars.divs[i]
        at = len(m)
        while at and m[at - 1].tag == 'barline': at -= 1
        cur = F(0)
        for e in m:
            d = F(int(e.findtext('duration') or 0), div)
            if e.tag == 'backup': cur -= d
            elif e.tag == 'forward' or (e.tag == 'note' and e.find('chord') is None): cur += d
        new = []
        def move(to):
            nonlocal cur
            if to != cur:
                e = ET.Element('forward' if to > cur else 'backup')
                ET.SubElement(e, 'duration').text = str(int(abs(to - cur) * div)); new.append(e); cur = to
        for t, x in sorted(mine):
            move(t)
            for s in range(1, staves + 1):
                d = ET.SubElement(ET.Element('x'), 'direction', placement='below')
                ET.SubElement(ET.SubElement(d, 'direction-type'), 'words').text = x
                ET.SubElement(d, 'voice').text = voice; ET.SubElement(d, 'staff').text = str(s); new.append(d)
        move(bars.len[i])
        for k, e in enumerate(new): m.insert(at + k, e)
    return events


def rescale(part, k):
    for e in part.iter():
        if e.tag in ('divisions', 'duration', 'offset') and e.text: e.text = str(int(e.text) * k)


def pedal_events(part, bars):
    """{staff: [(time, text)]} read back from a file"""
    out, div = {}, 1
    for i, m in enumerate(bars.el):
        cur = F(0)
        for e in m:
            if e.tag == 'attributes' and e.findtext('divisions'): div = int(e.findtext('divisions'))
            d = F(int(e.findtext('duration') or 0), div)
            if e.tag == 'backup': cur -= d
            elif e.tag == 'forward' or (e.tag == 'note' and e.find('chord') is None): cur += d
            elif e.tag == 'direction':
                for w in e.iter('words'):
                    if (w.text or '').startswith('~C64'):
                        out.setdefault(e.findtext('staff') or '1', []).append((bars.start[i] + cur, w.text))
    return out


def plain(root):
    """the score without pedal text, each bar's contents with absolute times: what --check compares"""
    out = []
    for part in root.findall('part'):
        div = 1
        for m in part.findall('measure'):
            cur = last = F(0); items = []
            for e in m:
                if e.tag in ('backup', 'forward'):
                    cur += F(int(e.findtext('duration')), div) * (1 if e.tag == 'forward' else -1); continue
                if any((w.text or '').startswith('~C64') for w in e.iter('words')): continue
                c = copy.deepcopy(e)
                if e.findtext('divisions'): div = int(e.findtext('divisions')); c.find('divisions').text = ''
                d = F(int(e.findtext('duration') or 0), div)
                for x in c.iter():
                    x.tail = None
                    if x.tag in ('duration', 'offset') and x.text: x.text = str(F(int(x.text), div))
                    elif x.text and not x.text.strip(): x.text = None
                on = last if e.find('chord') is not None else cur
                if e.tag == 'note' and e.find('chord') is None: last = cur; cur += d
                items.append((on, ET.tostring(c)))
            out.append((part.get('id'), m.get('number'), tuple(sorted(m.attrib.items())), items))
    head = copy.deepcopy(root)
    for p in head.findall('part'): head.remove(p)
    return ET.tostring(head), out


def load(path):
    root = ET.parse(path).getroot(); return root


def check(a, b, name):
    A, B = load(a), load(b); bad = []
    pa, pb = plain(A), plain(B)
    if pa[0] != pb[0]: bad.append('the score header changed')
    if len(pa[1]) != len(pb[1]): bad.append('bar count changed')
    bad += [f'{x[0]} bar {x[1]} differs beyond the pedal' for x, y in zip(pa[1], pb[1]) if x != y]
    part = find_part(B, name); bars = Bars(part); bars.part = part
    ev = pedal_events(part, bars); notes, _ = notes_of(part, bars)
    staves = max([int(x.text) for x in part.iter('staves')] + [1])
    if len(ev) != staves: bad.append(f'pedal on {len(ev)} of {staves} staves')
    if len({tuple(v) for v in ev.values()}) > 1: bad.append('the staves differ in their pedal')
    L = next(iter(ev.values()), []); held = []
    if [x for _, x in L] != [DOWN, UP] * (len(L) // 2): bad.append('downs and ups do not alternate')
    if any(y[0] <= x[0] for x, y in zip(L, L[1:])): bad.append('pedal events out of order')
    attacks = bass_attacks(notes, bars)
    for (d, _), (u, _) in zip(L[::2], L[1::2]):
        S = sorted(([max(n[0], d), *n[1:]] for n in notes if n[0] < u and n[1] > d), key=lambda n: (n[0], n[2]))
        first = [n for n in S if n[0] <= d]
        if not first: bad.append(f'{bars.name(d)}: the pedal goes down on nothing')
        w = clashes(S, u, attacks)[1]
        if w: held.append(f'  {bars.name(d)} to {bars.name(u)}: ' + '; '.join(w))
    print(f'{len(L) // 2} pedals on {len(ev)} staves; ' + ('FAIL: ' + '; '.join(bad) if bad else
          'everything but the pedal is identical, downs and ups alternate'))
    print('Left ringing, listen to these (MIDI numbers, beats):' if held else 'No low clash or bass change left ringing.')
    print('\n'.join(held)); return not bad


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('src'); p.add_argument('out'); p.add_argument('--part'); p.add_argument('--check', action='store_true')
    p.add_argument('--change', nargs='*', default=[]); p.add_argument('--no-change', nargs='*', default=[])
    p.add_argument('--dry', nargs='*', default=[]); p.add_argument('--report')
    a = p.parse_args()
    if a.check: sys.exit(0 if check(a.src, a.out, a.part) else 1)
    root = load(a.src); part = find_part(root, a.part); bars = Bars(part); bars.part = part
    if part.find('.//pedal') is not None: sys.exit('the part has pedal lines already, and Sibelius plays them')
    if any((w.text or '').startswith('~C64') for w in part.iter('words')): sys.exit('the part has pedal text already')
    notes, gaps = notes_of(part, bars)
    for other in root.findall('part'):
        if other is not part: gaps |= notes_of(other, bars)[1]
    breaks = set()
    for i, m in enumerate(bars.el):
        for r in m.iter('repeat'): breaks.add(bars.start[i] + (bars.len[i] if r.get('direction') == 'backward' else 0))
        for x in m.iter():
            if x.tag in ('segno', 'coda'): breaks.add(bars.start[i])
            if x.tag == 'sound' and (x.get('dalsegno') or x.get('dacapo') or x.get('tocoda')): breaks.add(bars.start[i] + bars.len[i])
            if x.tag == 'ending' and x.get('type') == 'start': breaks.add(bars.start[i])
    dry = []
    for d in a.dry:
        x, _, y = d.partition('-'); j = bars.num.index(y or x); dry.append((bars.time(x), bars.start[j] + bars.len[j]))
    nochange = [bars.time(x) for x in a.no_change if '.' in x]
    for x in a.no_change:                               # a whole bar: no change after its first beat
        if '.' not in x: t = bars.time(x); nochange += [n[0] for n in notes if t < n[0] < t + bars.len[bars.at(t)]]
    spans = plan(notes, gaps, bars, [bars.time(x) for x in a.change], nochange, dry, breaks)
    for x in a.change:
        if bars.time(x) not in {n[0] for n in notes}: print(f'NOTE: no note starts at {x}')
    write(root, part, bars, spans, gaps, notes)
    doctype = re.search(r'<!DOCTYPE[^>]*>', open(a.src, encoding='utf-8').read(4000))
    with open(a.out, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n' + (doctype[0] + '\n' if doctype else ''))
        f.write(ET.tostring(root, encoding='unicode') + '\n')
    lines = {}
    for x, y in spans:
        i = bars.at(x); lines.setdefault(bars.num[i], []).append(bars.name(x).split('.', 1)[1])
    rep = '\n'.join(f'bar {n}: pedal on beat ' + ', '.join(v) for n, v in lines.items())
    print(rep)
    if a.report: open(a.report, 'w').write(rep + '\n')


if __name__ == '__main__':
    main()
