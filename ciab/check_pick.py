"""Does pick.py keep the notes right? Runs every kind of change on a copy of a take, at random too, and reads the written score back.

    python3 ciab/check_pick.py HEARD_FOLDER/TAKE        (a take with take.json "pick"; nothing in it is changed)
"""
import json, os, random, sys, tempfile, copy
import xml.etree.ElementTree as ET
from pick import *
take = sys.argv[1]; conf = json.load(open(os.path.join(take, 'take.json')))['pick']; S = Study(os.path.join(take, 'show.musicxml'), conf); D = tempfile.mkdtemp(); P = Picks(D, S); bad = []; F = os.path.join(D, 'shown.musicxml')


def sounding(root, pid, staff):
    """{(start, end, midi)} of a staff, ties joined, read from the file with nothing of pick.py's"""
    out = []; open_ = {}; start = 0; p = next(x for x in root.findall('part') if x.get('id') == pid); div = 1; full = []
    for m in p.findall('measure'):
        c = last = top = 0; fill = {}
        for e in m:
            div = int(e.findtext('divisions') or div) if e.tag == 'attributes' else div; d = int(e.findtext('duration') or 0) * 24 / div
            if e.tag == 'backup': c -= d
            elif e.tag == 'forward': fill[e.findtext('voice')] = fill.get(e.findtext('voice'), 0) + d; c += d
            elif e.tag == 'note':
                if e.find('chord') is None: last = c; c += d; fill[e.findtext('voice')] = fill.get(e.findtext('voice'), 0) + d
                top = max(top, c)
                if e.find('pitch') is None or int(e.findtext('staff') or 1) != staff or (e.find('chord') is not None and e.find('notehead') is not None): continue
                k = 12 * int(e.findtext('pitch/octave')) + 12 + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[e.findtext('pitch/step')] + int(e.findtext('pitch/alter') or 0); ty = {t.get('type') for t in e.findall('tie')}
                if 'stop' in ty:
                    if (k, start + last) not in open_: bad.append(('tie from nowhere', pid, m.get('number'), k)); x = [start + last, 0, k]; out.append(x)
                    else: x = open_.pop((k, start + last))
                else: x = [start + last, 0, k]; out.append(x)
                x[1] = start + last + d
                if 'start' in ty: open_[k, start + last + d] = x
            top = max(top, c)
        full.append(set(fill.values())); start += top
    if open_: bad.append(('tie to nowhere', pid, list(open_)[:3]))
    return {tuple(x) for x in out}, full


def signs(root, pid, staff):
    """{start: (clef, 8vb open)} for each first-voice chord of a staff, read from the file in its written order"""
    out = {}; clef = 'GF'[staff - 1]; o8 = ''; start = 0
    for m in next(x for x in root.findall('part') if x.get('id') == pid).findall('measure'):
        c = top = 0; seen = 0
        for e in m:
            d = int(e.findtext('duration') or 0); st = int(e.findtext('staff') or 1)
            if e.tag == 'attributes':
                for x in e.findall('clef'):
                    if int(x.get('number') or 1) == staff: clef = x.findtext('sign')
            elif e.tag == 'direction' and st == staff and e.find('.//octave-shift') is not None: k = e.find('.//octave-shift').get('type'); o8 = '' if k == 'stop' else k
            elif e.tag == 'backup': c -= d
            elif e.tag == 'forward': c += d
            elif e.tag == 'note' and e.find('chord') is None:
                if st == staff and e.find('pitch') is not None: out.setdefault(start + c, (clef, o8))
                c += d
            top = max(top, c)
        start += top
    if o8: bad.append(('8vb never ends', pid, staff))
    return out


def same(what):
    r = ET.parse(F).getroot()
    for t, (pid, st) in conf['targets'].items():
        got, full = sounding(r, pid, st); want = []; ends = {}
        for e in P.st['targets'][t]['ev']:
            for n in once(e['n']):
                if e.get('ts') and (midi(n), e['q']) in ends: x = ends.pop((midi(n), e['q'])); x[1] = e['q'] + e['d']
                else: x = [e['q'], e['q'] + e['d'], midi(n)]; want.append(x)
                if e.get('tb'): ends[midi(n), e['q'] + e['d']] = x
        if got != {tuple(x) for x in want}: bad.append((what, t, 'file differs from the notes', sorted(got ^ {tuple(x) for x in want})[:4]))
        for i, f in enumerate(full):
            if f != {96}: bad.append((what, t, 'bar not full', i + 1, f))
        if t in 'RL':
            home = 'GF'[st - 1]; want = {}; [want.setdefault(e['q'], (e.get('cl') or home, 'up' if e.get('oc') else '')) for e in sorted(P.st['targets'][t]['ev'], key=lambda e: e['v'])]; g = signs(r, pid, st); w = [(q, g.get(q), x) for q, x in want.items() if g.get(q) != x]
            if w: bad.append((what, t, 'clef or 8vb', len(w), w[:3]))
        sp = P.st['targets'][t]['sp']
        if any(a['b'] > b['a'] for a, b in zip(sp, sp[1:])): bad.append((what, t, 'stretches overlap'))
        if any(not any(s['a'] <= e['q'] < s['b'] for s in sp) for e in P.st['targets'][t]['ev']): bad.append((what, t, 'a note outside every stretch'))


bar = lambda n, q=0: S.bars[n - 1][1] + round(q * 24); idx = {(s['part'], s['staff']): i for i, s in enumerate(S.staves)}; snap = lambda: json.dumps(P.st['targets'], sort_keys=True)
raw = ET.parse(os.path.join(take, 'show.musicxml')).getroot()
for i, s in enumerate(S.staves):                                             # every source, picked whole, comes out as it went in
    if s['to'] or s['part'] == conf.get('palette'): continue
    piano = s['part'] in conf['pianos']
    P.change({'op': 'pick', 'staff': i, 'a': 0, 'b': S.end, 'to': ['R', 'L'] if piano else ['I']}); r = ET.parse(F).getroot()
    if piano:
        a, b = signs(raw, s['part'], s['staff']), signs(r, *conf['targets'][{1: 'R', 2: 'L'}[s['staff']]])
        if a != b: x = [(q, a.get(q), b.get(q)) for q in sorted(a | b) if a.get(q) != b.get(q)]; bad.append(('whole staff clef or 8vb', s['name'], s['staff'], len(x), x[:4]))
        print(s['name'], s['staff'], 'notes under 8vb', sum(1 for x in a.values() if x[1]), 'in the other clef', sum(1 for x in a.values() if x[0] != 'GF'[s['staff'] - 1]))
    if sounding(raw, s['part'], s['staff'])[0] != sounding(r, *(conf['targets'][{1: 'R', 2: 'L'}[s['staff']]] if piano else conf['targets']['I']))[0]: bad.append(('whole staff', s['name'], sorted(sounding(raw, s['part'], s['staff'])[0] ^ sounding(r, *(conf['targets'][{1: 'R', 2: 'L'}[s['staff']]] if piano else conf['targets']['I']))[0])[:5]))
    same('whole ' + s['name'])
rnd = random.Random(int(os.environ.get('SEED', 5))); n = {}; state = [snap()]
for k in range(int(os.environ.get('N', 150))):
    op = rnd.choice(['pick'] * 5 + (['ooh'] * 7 + ['vowel', 'fresh', 'fresh'] if S.chords else []) + ['move'] * 4 + ['erase', 'erase', 'copy', 'undo', 'redo', 'keep', 'use', 'restore']); a = rnd.randrange(0, S.end - 96, 12); b = a + rnd.choice([12, 24, 48, 96, 180, 396]); b = min(b, S.end); to = rnd.choice([['I'], ['II'], ['I', 'II'], ['R', 'L'], ['R'], ['L']])
    d = {'op': op, 'a': a, 'b': b, 'to': to}
    if op == 'pick': d['staff'] = rnd.choice([i for i, s in enumerate(S.staves) if (s['part'] in conf['pianos']) == (to[0] in 'RL')])
    if op in ('ooh', 'vowel', 'fresh'):
        to = d['to'] = rnd.choice([['I'], ['II'], ['I', 'II']]); d['word'] = rnd.choice(['ooh', 'aah'])
        if op == 'ooh':
            q, _, i, e = rnd.choice(S.chords); a = max(x for x in S.changes if x <= q); b = min([x for x in S.changes if x > q] + [max(z for _, z, *_ in S.chords)]); d.update(staff=i, m=midi(rnd.choice(e['n'])))
            if rnd.random() < .4 and b - a > 24: a = rnd.randrange(a, b - 12, 12); b = rnd.randrange(a + 12, b + 1, 12); d['over'] = 1
            elif rnd.random() < .5: d['toggle'] = 1
            d.update(a=a, b=b)
    if op == 'move':
        t = rnd.choice(list(P.st['targets'])); ev = P.st['targets'][t]['ev']
        if not ev: continue
        e = rnd.sample(ev, min(3, len(ev))); d = {'op': 'move', 'notes': [[t, x['q'], x['v'], midi(rnd.choice(x['n']))] for x in e], **rnd.choice([{'by': rnd.randint(-5, 5)}, {'steps': rnd.randint(-3, 3)}, {'back': 1}, {'respell': 1}])}
    if op == 'copy': d['bar'] = rnd.randint(1, 116)
    if op == 'use':
        if not P.st['keep']: continue
        g = rnd.choice(P.st['keep']); d = {'op': 'use', 'to': g['to'], 'a': g['a'], 'b': g['b'], 'slot': next(iter(g['slots']))}
    if op == 'restore':
        v = P.versions(to, a, b)
        if not v: continue
        d['before'] = rnd.choice(v)['before']
    was = snap(); h = len(P.st['hist']); before = copy.deepcopy(P.st['targets'])
    try: P.change(d)
    except No as e:
        n['refused'] = n.get('refused', 0) + 1
        if snap() != was: bad.append((k, op, 'refused, yet changed', str(e)))
        continue
    n[op] = n.get(op, 0) + 1; same(f'{k} {op}')
    if op == 'ooh':                                                            # a click leaves every word alone; what was empty or on ooh is on that note, or taken off; nothing outside the beats changes
        for t in P.st['targets']:
            cover = lambda T, words: {(x, midi(n), e.get('o')) for e in T['ev'] if bool(e.get('o')) != words for n in e['n'] for x in range(e['q'], e['q'] + e['d'], 6)}; w0, w1, o0, o1 = cover(before[t], True), cover(P.st['targets'][t], True), cover(before[t], False), cover(P.st['targets'][t], False); inn = lambda x: d['a'] <= x[0] < d['b']
            if t not in d['to'] and (w0, o0) != (w1, o1): bad.append((k, op, t, 'the other part changed'))
            if {x for x in o0 if not inn(x)} != {x for x in o1 if not inn(x)}: bad.append((k, op, t, 'an ooh outside changed'))
            if not d.get('over') and w0 != w1: bad.append((k, op, t, 'a click took words away'))
            if t in d['to']:
                free = {x for x in range(d['a'], d['b'], 6)} - ({x[0] for x in w0} if not d.get('over') else set()); got = {x[0] for x in o1 if inn(x) and x[1] == d['m']}
                if got != free and not (d.get('toggle') and not any(inn(x) for x in o1)): bad.append((k, op, t, 'not the beats asked for', d, sorted(got ^ free)[:4]))
    lyr = ET.parse(F).getroot()                                                # an ooh has its word where it starts, and only there
    for t in ('I', 'II'):
        want = []; p = None
        for e in P.st['targets'][t]['ev']:
            if e.get('o') and not e.get('ts') and not (p and p.get('o') == e['o'] and p['q'] + p['d'] == e['q'] and midi(p['n'][0]) != midi(e['n'][0]) and not e.get('nw')): want.append(e['o'])
            p = e
        got = [l.text for l in next(x for x in lyr.findall('part') if x.get('id') == conf['targets'][t][0]).iter('text') if l.text in ('ooh', 'aah')]
        if got != want: bad.append((k, op, t, 'ooh words', len(got), len(want)))
    if len(P.st['hist']) > h and op not in ('redo',):                               # undo gives back exactly what was, redo what is
        now = snap(); P.change({'op': 'undo'}); u = snap(); P.change({'op': 'redo'})
        if json.loads(u) != json.loads(was): bad.append((k, op, 'undo is not exact'))
        if json.loads(snap()) != json.loads(now): bad.append((k, op, 'redo is not exact'))
    if len(bad) > 12: break
again = Picks(D, Study(os.path.join(take, 'show.musicxml'), conf))
if json.dumps(again.st['targets'], sort_keys=True) != snap(): bad.append('not the same after closing and opening')
if S.chords:                                                                   # a staff put in above: every stretch still names the staff it came from
    f = os.path.join(D, 'picks.json'); x = json.load(open(f)); names = x['staves']; tgt = [[(s['a'], s['b'], names[s['st']] if s['st'] is not None else None) for s in T['sp']] for T in x['targets'].values()]; raw = ET.parse(os.path.join(take, 'show.musicxml')); g = raw.getroot(); pal = conf['palette']; order = g.findall('part'); pick_ = next(p for p in order if p.get('id') == pal); g.remove(pick_); g.insert(1, pick_); raw.write(os.path.join(D, 'other.musicxml')); O = Picks(D, Study(os.path.join(D, 'other.musicxml'), conf)); now = O.st['staves']
    if now == names or [[(s['a'], s['b'], now[s['st']] if s['st'] is not None else None) for s in T['sp']] for T in O.st['targets'].values()] != tgt: bad.append('the stretches lost their staves')
P.view(); print(n, os.path.getsize(os.path.join(D, 'picks.json')) // 1024, 'KB'); print('no faults' if not bad else 'FAULTS'); [print('  ', x) for x in bad[:14]]
