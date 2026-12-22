"""Picking notes from a study score's staves into its empty arrangement staves, for serve.py: the notes, their history, the MusicXML.

A take that has take.json "pick" (show.py --pick=FILE) can be picked into. FILE is JSON:
    {"targets": {"I": ["P1", 1], "II": ["P2", 1], "R": ["P3", 1], "L": ["P3", 2]},     part id and staff of each arrangement staff
     "tune": "V", "published": ["V", "B", "OP"], "pianos": ["OP", "DP", "P3"],         words come from the tune; what counts as printed music
     "names": {"V": "Original voice", ...}, "stems": {"V": "Tune", ...},               what a part is called on the page; its stem in the take
     "palette": "CH",                                                                  (if there is one) a staff of held chords: one note at a time goes to a voice, on ooh or aah
     "groups": [["V", "THE SONG", "as published"], ...]}                               a heading over the first staff of each group
Everything is kept in HEARD_FOLDER/../picks/: picks.json (notes and history), arrangement.musicxml (the arrangement staves alone).

Time is in ticks, 24 a quarter, from bar 1. A staff's music is a list of events {q, d, v: voice 0 or 1, n: notes, ts/tb: tied from / to the next}
and gaps are rests. A note is [step 0-6, alter, octave] or that plus the three it was picked with, when it has been moved.
Words are not kept: they are the tune's (or the picked staff's own) at that moment. A note from the held chords has o: 'ooh' or 'aah' instead, sung on
through every such note that touches it, until a rest, the same pitch again, or nw (starts afresh).
"""
import copy, json, os, re, threading, time
import xml.etree.ElementTree as ET
from collections import defaultdict
U = 24; SEMI = (0, 2, 4, 5, 7, 9, 11); LET = 'CDEFGAB'; LETTERS = 'ABCD'
TYPES = [(96, 'whole', 0), (72, 'half', 1), (48, 'half', 0), (36, 'quarter', 1), (24, 'quarter', 0), (18, 'eighth', 1), (12, 'eighth', 0), (6, '16th', 0)]
midi = lambda n: 12 * (n[2] + 1) + SEMI[n[0]] + n[1]
moved = lambda n: len(n) > 3 and n[:3] != n[3:6]
once = lambda ns: [v for _, v in sorted({midi(n): n for n in sorted(ns, key=moved)}.items())]      # two notes of a chord on one pitch: drawn once, the moved one


class No(Exception):
    """its text is shown on the page as it is; nothing was changed"""


def cutup(d, q=0):
    """a length as printable ones, each beat easy to see: to the next beat first, then as long as may start there"""
    out = []
    while d > 0:
        room = min(d, 96 - q % 96); b = q % 96; t = min(room, 6 if q % 12 else 12) if q % 24 else next(t for t, *_ in TYPES if t <= room and (t != 96 or b == 0) and (t != 72 or b in (0, 24)) and (t != 36 or b % 48 == 0))
        if t not in (6, 12) and t not in [x[0] for x in TYPES]: raise ValueError(f'length {d} at {q}')
        out.append(t); d -= t; q += t
    return out


class Study:
    """the study score as drawn: every source note named, read once"""
    def __init__(self, path, conf):
        self.conf = conf; self.root = ET.parse(path).getroot(); self.parts = {p.get('id'): p for p in self.root.findall('part')}; self.staves = []; self.bars = []; self.words = {}; self.rounded = []; self.key = 0; k = 0
        full = {p.get('id'): p.findtext('part-name') for p in self.root.iter('score-part')}; self.of = {(p, s): t for t, (p, s) in conf['targets'].items()}
        for pid, p in self.parts.items():
            two = int(p.findtext('.//staves') or 1); evs = [[] for _ in range(two)]; rests = [[] for _ in range(two)]; start = 0; div = 1; octs = [0] * two; clef = [None] * two; words = {}
            for m in p.findall('measure'):
                c = last = top = 0; ids = {}
                for e in m:
                    if e.tag == 'attributes':
                        div = int(e.findtext('divisions') or div)
                        if e.find('key') is not None: self.key = int(e.findtext('key/fifths'))
                        for x in e.findall('clef'): clef[int(x.get('number', 1)) - 1] = x.findtext('sign') + (x.findtext('clef-octave-change') or '')
                    elif e.tag == 'direction':
                        s = int(e.findtext('staff') or 1) - 1; o = e.find('.//octave-shift')
                        if o is not None: octs[s] = 0 if o.get('type') == 'stop' else 1
                        w = e.find('.//wedge')
                        if w is not None: ids['wedge'] = w.get('type')
                    d = int(e.findtext('duration') or 0) * U // div
                    if e.tag == 'backup': c -= d
                    elif e.tag == 'forward': c += d
                    elif e.tag == 'note':
                        k += 1; e.set('id', f'n{k}'); s = int(e.findtext('staff') or 1) - 1; v = e.findtext('voice') or '1'
                        if e.find('chord') is None: last = c; c += d
                        q = start + last
                        if e.find('pitch') is None: rests[s].append({'q': q, 'd': d, 'id': f'n{k}'})
                        elif e.find('chord') is not None and e.find('notehead') is not None:                        # the small head beside a note: what it was before rounding
                            g = evs[s][-1]; self.rounded.append([g['ids'][0], 1 if midi(g['n'][0]) > midi([LET.index(e.findtext('pitch/step')), int(float(e.findtext('pitch/alter') or 0)), int(e.findtext('pitch/octave'))]) else -1, f'n{k}'])
                        else:
                            n = [LET.index(e.findtext('pitch/step')), int(float(e.findtext('pitch/alter') or 0)), int(e.findtext('pitch/octave'))]
                            if e.find('chord') is not None and evs[s] and evs[s][-1]['q'] == q and evs[s][-1]['_v'] == v: evs[s][-1]['n'].append(n); evs[s][-1]['ids'].append(f'n{k}')
                            else:
                                ty = {t.get('type') for t in e.findall('tie')}; x = {'q': q, 'd': d, '_v': v, 'n': [n], 'ids': [f'n{k}']}
                                if 'stop' in ty: x['ts'] = 1
                                if 'start' in ty: x['tb'] = 1
                                for sl in e.iter('slur'): x['s' + sl.get('type')[2]] = 1                                  # sa: starts, so: stops
                                if octs[s]: x['oc'] = 1
                                if two > 1 and clef[s] != 'GF'[s] and pid != conf.get('palette'): x['cl'] = clef[s]
                                if e.find('.//tremolo') is not None: x['tr'] = int(e.findtext('.//tremolo')); x['wd'] = ids.get('wedge')
                                evs[s].append(x)
                        l = e.find('lyric')
                        if l is not None: words[q] = [l.findtext('text'), l.findtext('syllabic') or 'single']
                    top = max(top, c)
                if pid == next(iter(self.parts)): self.bars.append((int(m.get('number')), start, start + top))
                start += top
            for s in range(two):
                vs = sorted({(x['q'] // 96, x['_v']) for x in evs[s]}); rank = {}
                for b, v in vs: rank[b, v] = sum(1 for bb, _ in rank if bb == b)
                for x in evs[s]: x['v'] = min(1, rank[x['q'] // 96, x.pop('_v')])
                evs[s].sort(key=lambda x: (x['q'], x['v'])); self.staves.append({'part': pid, 'staff': s + 1, 'two': two, 'name': conf['names'].get(pid, full[pid]), 'ev': evs[s], 'rests': rests[s], 'to': self.of.get((pid, s + 1)), 'low': {'G': 30, 'F': 18}[(clef[s] or 'G')[0]] + 7 * int((clef[s] or 'G')[1:] or 0)})        # low: the bottom line, in steps from C0
            self.words[pid] = words
        for p in self.root.iter('score-part'):                                                       # the names on the page, numbered from the top
            nm = conf['names'].get(p.get('id'))
            if nm: p.find('part-name').text = nm; a = p.find('part-abbreviation'); (a if a is not None else ET.SubElement(p, 'part-abbreviation')).text = nm
        self.tune = next(i for i, s in enumerate(self.staves) if s['part'] == conf['tune']); self.end = self.bars[-1][2]; self.at = {t: i for i, s in enumerate(self.staves) if (t := s['to'])}
        self.chords = sorted((e['q'], e['q'] + e['d'], i, e) for i, s in enumerate(self.staves) if s['part'] == conf.get('palette') for e in s['ev']); self.changes = {q for q, _, _, e in self.chords if not e.get('ts')}
        self.there = {x: {(q, midi(n)) for s in self.staves if s['part'] in conf['published'] and (s['part'] in conf['pianos']) == x for e in s['ev'] for n in e['n'] for q in range(e['q'], e['q'] + e['d'])} for x in (True, False)}
        tl = sorted(self.words[conf['tune']].items()); self.inforce = lambda q: next((w for a, w in reversed(tl) if a <= q), None)

    def is_new(self, q, m, piano):
        """this very pitch is not sounding as the note starts: a singer's note in the printed singing staves, a piano note in the printed piano"""
        return (q, m) not in self.there[piano]

    def bar(self, q): return next((b for b in reversed(self.bars) if b[1] <= q), self.bars[0])
    def say(self, a, b):
        x, y = self.bar(a)[0], self.bar(b - 1)[0]; return f'bar {x}' if x == y else f'bars {x}–{y}'
    def alter(self, step):
        k = self.key; return (1 if [3, 0, 4, 1, 5, 2, 6].index(step) < k else 0) if k > 0 else (-1 if [6, 2, 5, 1, 4, 0, 3].index(step) < -k else 0)

    def spell(self, m, up):
        o = m // 12 - 1
        for s in range(7):
            for oo in (o - 1, o, o + 1):
                if midi([s, self.alter(s), oo]) == m: return [s, self.alter(s), oo]
        prefer = {1: 1, 3: -1, 6: 1, 8: 1 if up else -1, 10: -1, 11: 0, 0: 0, 2: 0, 4: 0, 5: 0, 7: 0, 9: 0}[m % 12]
        return next([s, prefer, oo] for s in range(7) for oo in (o - 1, o, o + 1) if midi([s, prefer, oo]) == m)


def clip(evs, a, b):
    """oohs cut where a-b begins and ends (the rest of each stays, untied there); what lies in a-b, what lies outside"""
    inn, out = [], []
    for e in evs:
        if not e.get('o'): (inn if a <= e['q'] < b else out).append(e); continue
        at = sorted({e['q'], e['q'] + e['d']} | {q for q in (a, b) if e['q'] < q < e['q'] + e['d']})
        for i, (x, y) in enumerate(zip(at, at[1:])):
            ps = cutup(y - x, x); q = x
            for j, d in enumerate(ps):
                p = {**copy.deepcopy(e), 'q': q, 'd': d}; [p.pop(k, None) for k in ('ts', 'tb')]
                if (j or (e.get('ts') if not i else 1)) and q not in (a, b): p['ts'] = 1
                if (j + 1 < len(ps) or (e.get('tb') if i + 2 == len(at) else 1)) and q + d not in (a, b): p['tb'] = 1
                if (i or j): p.pop('nw', None)
                (inn if a <= q < b else out).append(p); q += d
    return inn, out


def together(evs, a, b):
    """the events that start in a-b, with the rest of any tie at the edges"""
    got = [e for e in evs if a <= e['q'] < b]; ids = {id(e) for e in got}
    for way in ('ts', 'tb'):
        grow = [e for e in got if e.get(way)]
        while grow:
            e = grow.pop(); near = [x for x in evs if id(x) not in ids and x['v'] == e['v'] and x['n'][0][:3] == e['n'][0][:3] and (x['q'] + x['d'] == e['q'] and x.get('tb') if way == 'ts' else x['q'] == e['q'] + e['d'] and x.get('ts'))]
            for x in near: got.append(x); ids.add(id(x)); grow += [x] if x.get(way) else []
    return sorted(got, key=lambda e: (e['q'], e['v']))


key_of = lambda e: json.dumps(e, sort_keys=True)


class Picks:
    def __init__(self, folder, study):
        self.dir = folder; self.study = study; self.lock = threading.RLock(); os.makedirs(folder, exist_ok=True); self.file = os.path.join(folder, 'picks.json'); self.st = {'version': 0, 'targets': {t: {'ev': [], 'sp': []} for t in study.at}, 'keep': [], 'hist': [], 'redo': []}
        if os.path.exists(self.file): self.st = json.load(open(self.file))
        now = [[s['part'], s['staff']] for s in study.staves]; was = self.st.get('staves', now)
        if was != now:                                                                                # a staff was added or moved: the stretches still name the staff they came from
            to = {i: now.index(x) if x in now else None for i, x in enumerate(was)}
            for l in [T['sp'] for T in self.st['targets'].values()] + [v['sp'] for g in self.st['keep'] for x in g['slots'].values() for v in x.values()] + [x[k] for h in self.st['hist'] + self.st['redo'] for x in h['diff'].values() for k in ('sp0', 'sp1')]:
                for s in l:
                    if s['st'] is not None: s['st'] = to.get(s['st']); s['k'] = 'copy' if s['st'] is None else s['k']
        self.st['staves'] = now
        self.write()

    # --- the notes
    def source(self, i):
        s = self.study.staves[i]; return self.st['targets'][s['to']]['ev'] if s['to'] else s['ev']

    def put(self, t, a, b, evs, sp):
        """evs replace what t has from a to b; returns how many held notes were cut short"""
        T = self.st['targets'][t]; keep = []; cut = 0; inn, out_ = clip(T['ev'], a, b); old = sorted(inn + out_, key=lambda e: (e['q'], e['v'])); evs = clip(evs, a, b)[0] if any(e.get('o') for e in evs) else evs; gone = {id(e) for e in old if a <= e['q'] < b}; more = True
        while more:                                                                                 # a tie whose beginning goes takes its end along
            more = False
            for e in old:
                if id(e) in gone or not e.get('ts'): continue
                if any(id(x) in gone and x.get('tb') and x['v'] == e['v'] and x['q'] + x['d'] == e['q'] for x in old) or (e['q'] >= b and any(x['v'] == e['v'] and x['q'] < a and x['q'] + x['d'] == e['q'] and x.get('tb') for x in old)): gone.add(id(e)); more = True
        for e in old:
            if id(e) in gone: continue
            if e['q'] < a < e['q'] + e['d']:
                cut += 1; q = e['q']; ps = cutup(a - q, q % 96)
                for i, d in enumerate(ps): x = {**copy.deepcopy(e), 'q': q, 'd': d}; x.pop('tb', None); x.update({'tb': 1} if i + 1 < len(ps) else {}); x.update({'ts': 1} if i else {}); keep.append(x); q += d
            elif e.get('tb') and any(id(x) in gone and x.get('ts') and x['v'] == e['v'] and x['q'] == e['q'] + e['d'] for x in old): x = copy.deepcopy(e); x.pop('tb'); keep.append(x); cut += 1
            else: keep.append(e)
        new = []
        for e in evs:                                                                                # held on past b, into something that is there: it ends where that begins
            z = min((x['q'] for x in keep if x['v'] == e['v'] and e['q'] < x['q'] < e['q'] + e['d']), default=None)
            if z is None: new.append(e); continue
            ps = cutup(z - e['q'], e['q']); q = e['q']
            for i, d in enumerate(ps): x = {**copy.deepcopy(e), 'q': q, 'd': d}; x.pop('tb', None); x.update({'tb': 1} if i + 1 < len(ps) else {}); x.update({'ts': 1} if i or e.get('ts') else {}); new.append(x); q += d
        evs = new
        T['ev'] = sorted(keep + [{k: v for k, v in copy.deepcopy(e).items() if k != 'ids'} for e in evs], key=lambda e: (e['q'], e['v'])); out = []
        for s in T['sp']:
            if s['a'] < a: out.append({**s, 'b': min(s['b'], a)})
            if s['b'] > b: out.append({**s, 'a': max(s['a'], b)})
        T['sp'] = sorted(out + sp, key=lambda s: s['a'])
        for q in (a, b):                                                                            # an ooh that meets its own pitch there is one note
            x = next((e for e in T['ev'] if e.get('o') and e['q'] + e['d'] == q), None); y = next((e for e in T['ev'] if e.get('o') and e['q'] == q), None)
            if x and y and x['n'] == y['n'] and x['o'] == y['o'] and not y.get('nw'): x['tb'] = y['ts'] = 1
        return cut

    def tidy(self, t):
        """a held ooh in as few notes as can be, within one chord and one stretch"""
        T = self.st['targets'][t]; edge = self.study.changes | {s['a'] for s in T['sp']}; out = []
        for e in T['ev']:
            p = next((x for x in reversed(out) if x['v'] == e['v']), None)
            if e.get('o') and e.get('ts') and p and p.get('o') and p.get('tb') and p['n'] == e['n'] and p['q'] + p['d'] == e['q'] and e['q'] not in edge: p['d'] += e['d']; p.pop('tb'); p.update({'tb': 1} if e.get('tb') else {})
            else: out.append(dict(e) if e.get('o') else e)
        T['ev'] = [p for e in out for p in (self.pieces(e) if e.get('o') else [e])]

    @staticmethod
    def pieces(e):
        ps = cutup(e['d'], e['q']); q = e['q']; out = []
        for i, d in enumerate(ps):
            x = {**copy.deepcopy(e), 'q': q, 'd': d}; [x.pop(k, None) for k in ('ts', 'tb')]; x.update({'ts': 1} if i or e.get('ts') else {}); x.update({'tb': 1} if i + 1 < len(ps) or e.get('tb') else {}); i and x.pop('nw', None); out.append(x); q += d
        return out

    def slice(self, t, a, b):
        T = self.st['targets'][t]; return {'ev': copy.deepcopy(clip(T['ev'], a, b)[0]), 'sp': [{**s, 'a': max(a, s['a']), 'b': min(b, s['b'])} for s in T['sp'] if s['a'] < b and s['b'] > a]}

    # --- changes. Each: do(self, d) -> (label, message)
    def change(self, d):
        with self.lock:
            if any(k in d and (d[k] % 6 or not 0 <= d[k] <= self.study.end) for k in 'ab') or d.get('a', 0) >= d.get('b', 1): raise No('That stretch is not a whole number of notes.')
            op = d.get('op'); who = str(d.get('who') or 'you')[:40]
            if op in ('undo', 'redo'): msg = self.back(op)
            else:
                was = {t: ({key_of(e) for e in T['ev']}, copy.deepcopy(T['sp'])) for t, T in self.st['targets'].items()}; safe = copy.deepcopy(self.st['targets'])
                if d.get('instead') and self.st['hist'] and self.st['hist'][-1]['id'] == d['instead']: self.back('undo'); self.st['redo'].pop(); was = {t: ({key_of(e) for e in T['ev']}, copy.deepcopy(T['sp'])) for t, T in self.st['targets'].items()}
                try: label, msg = {'pick': self.pick, 'ooh': self.ooh, 'vowel': self.vowel, 'fresh': self.fresh, 'erase': self.erase, 'move': self.move, 'copy': self.copy, 'keep': self.keep, 'use': self.use, 'restore': self.restore}[op](d); [self.tidy(t) for t in self.st['targets']]
                except No:
                    if d.get('instead'): self.st['targets'] = safe; self.save()
                    raise
                except Exception: self.st['targets'] = safe; raise
                diff = {}
                for t, T in self.st['targets'].items():
                    now = {key_of(e) for e in T['ev']}
                    if now != was[t][0] or T['sp'] != was[t][1]: diff[t] = {'out': [json.loads(x) for x in was[t][0] - now], 'in': [json.loads(x) for x in now - was[t][0]], 'sp0': was[t][1], 'sp1': copy.deepcopy(T['sp'])}
                if diff: self.st['hist'].append({'id': f'{time.time():.3f}', 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'who': who, 'label': label, 'diff': diff}); self.st['redo'] = []
                elif op not in ('keep',): msg = msg or 'Nothing changed.'
            self.st['version'] += 1; self.save(); return msg

    def back(self, op):
        a, b, sign = ('hist', 'redo', 0) if op == 'undo' else ('redo', 'hist', 1)
        if not self.st[a]: raise No(f'Nothing to {op}.')
        h = self.st[a].pop(); self.st[b].append(h); self.apply(self.st['targets'], h, sign); return f"{'Undone' if op == 'undo' else 'Done again'}: {h['label']}."

    @staticmethod
    def apply(targets, h, forward):
        for t, x in h['diff'].items():
            out, inn = (x['out'], x['in']) if forward else (x['in'], x['out']); gone = {key_of(e) for e in out}; T = targets[t]
            T['ev'] = sorted([e for e in T['ev'] if key_of(e) not in gone] + copy.deepcopy(inn), key=lambda e: (e['q'], e['v'])); T['sp'] = copy.deepcopy(x['sp1' if forward else 'sp0'])

    def called(self, ts):
        ts = set(ts); n = [w for t, w in (('I', 'Part I'), ('II', 'Part II')) if t in ts] + (['Piano'] if {'R', 'L'} <= ts else ['Piano, right hand'] if 'R' in ts else ['Piano, left hand'] if 'L' in ts else []); return ', '.join(n[:-1]) + ' and ' + n[-1] if len(n) > 1 else n[0]

    def pick(self, d):
        S = self.study; i = d['staff']; s = S.staves[i]; a, b = d['a'], d['b']; to = d['to']; piano = to[0] in 'RL'
        if piano and s['part'] not in S.conf['pianos']: raise No('The piano takes its notes from a piano staff.')
        if not piano and s['part'] in S.conf['pianos']: raise No('Part I and Part II take their notes from a singing staff.')
        if s['to'] in to and not piano or (piano and s['to']): raise No('Those notes are in that part already.')
        jobs = []
        for t in to:
            j = next(k for k, x in enumerate(S.staves) if x['part'] == s['part'] and x['staff'] == {'R': 1, 'L': 2}[t]) if piano else i; jobs.append((t, j))
        main = together(self.source(i), a, b); a, b = min([a] + [e['q'] for e in main]), max([b] + [e['q'] + e['d'] for e in main])
        got = {t: [e for e in together(self.source(j), a, b) if e['q'] >= a and e['q'] + e['d'] <= b or True] for t, j in jobs}
        if not any(got.values()): raise No(f"{s['name']} is empty in {S.say(a, b)}. Nothing changed.")
        if piano:                                                                                    # the other hand: held notes end where the stretch ends
            for t in got: got[t] = self.within(got[t], a, b)
        cut = 0; over = 0
        for t, j in jobs:
            over += sum(any(moved(n) for n in e['n']) for e in self.st['targets'][t]['ev'] if a <= e['q'] < b); src = S.staves[j]['to']; inherit = src and [{**x, 'a': max(a, x['a']), 'b': min(b, x['b'])} for x in self.st['targets'][src]['sp'] if x['a'] < b and x['b'] > a]
            cut += self.put(t, a, b, got[t], inherit or [{'a': a, 'b': b, 'st': j, 'k': 'pick'}])
        w = S.say(a, b); return f'{self.called(to)}, {w}', f"{self.called(to)}: {w} from {s['name']}." + (f' {over} moved note{"s were" if over > 1 else " was"} replaced; Undo brings {"them" if over > 1 else "it"} back.' if over else '') + (' A held note before it now ends there.' if cut else '')

    def ooh(self, d):
        """one note of the held chords, m, for a voice from a to b. Not over: only where the voice is empty or on an ooh already. toggle: the same note again takes it off"""
        S = self.study; i, a, b, m, to = d['staff'], d['a'], d['b'], d['m'], d['to']; s = S.staves[i]
        if s['part'] != S.conf.get('palette') or not set(to) <= {'I', 'II'}: raise No('One note of a chord goes to Part I or Part II.')
        n = next((n for q, z, j, e in S.chords if j == i and q <= a < z for n in e['n'] if midi(n) == m), None)
        if not n or any(a < q < b for q in S.changes): raise No('That note is not in the chord for all of those beats.')
        w = S.say(a, b); mine = lambda t: [e for e in clip(self.st['targets'][t]['ev'], a, b)[0] if e.get('o')]
        if d.get('toggle') and all(mine(t) and all(midi(e['n'][0]) == m and not moved(e['n'][0]) for e in mine(t)) for t in to):
            for t in to:
                for e in mine(t): self.put(t, e['q'], e['q'] + e['d'], [], [])
            return f'took {LET[n[0]]} off {self.called(to)}, {w}', f'{self.called(to)}, {w}: taken off again.'
        full = []; some = []
        for t in to:
            busy = sorted((max(a, e['q']), min(b, e['q'] + e['d'])) for e in self.st['targets'][t]['ev'] if not e.get('o') and e['q'] < b and e['q'] + e['d'] > a) if not d.get('over') else []; q = a; free = []
            for x, y in busy + [(b, b)]:
                if x > q: free.append((q, x))
                q = max(q, y)
            if not free: full.append(t); continue
            if busy: some.append(t)
            for x, y in free:
                near = next((e['o'] for e in self.st['targets'][t]['ev'] if e.get('o') and e['q'] + e['d'] == x), None)
                self.put(t, x, y, self.pieces({'q': x, 'd': y - x, 'v': 0, 'n': [list(n)], 'o': near or ('aah' if d.get('word') == 'aah' else 'ooh')}), [{'a': x, 'b': y, 'st': i, 'k': 'ooh', 'm': m}])
        if len(full) == len(to): raise No(f'{self.called(to)} {"have" if len(to) > 1 else "has"} words in all of {w}. Drag along the note to put it there instead.')
        name = LET[n[0]] + {-1: '♭', 1: '♯'}.get(n[1], '') + str(n[2]); return f'{name} to {self.called(to)}, {w}', f"{name} to {self.called([t for t in to if t not in full])}, {w}." + (f' {self.called(some + full)} keep{"" if len(some + full) > 1 else "s"} the words there; drag along the note to replace them.' if some or full else '')

    def line(self, t, a, b):
        """the oohs that touch each other, from the ones in a-b outwards"""
        ev = [e for e in self.st['targets'][t]['ev'] if e.get('o')]; got = [e for e in ev if e['q'] < b and e['q'] + e['d'] > a]; more = got[:]
        while more:
            e = more.pop(); near = [x for x in ev if not any(x is g for g in got) and (x['q'] + x['d'] == e['q'] or x['q'] == e['q'] + e['d'])]; got += near; more += near
        return got

    def vowel(self, d):
        ls = {t: self.line(t, d['a'], d['b']) for t in d['to']}; w = 'aah' if d.get('word') == 'aah' else 'ooh'; every = [e for l in ls.values() for e in l]
        if not every: raise No('There is no ooh there any more.')
        for t, l in ls.items(): ids = {id(e) for e in l}; self.st['targets'][t]['ev'] = [{**e, 'o': w} if id(e) in ids else e for e in self.st['targets'][t]['ev']]
        x = self.study.say(min(e['q'] for e in every), max(e['q'] + e['d'] for e in every)); return f'{w}, {self.called(d["to"])}, {x}', f'{self.called(d["to"])}, {x}: on “{w}”.'

    def fresh(self, d):
        """the ooh in a-b sung as a new one, or joined to the one before again"""
        done = 0
        for t in d['to']:
            ev = [dict(e) for e in self.st['targets'][t]['ev']]; self.st['targets'][t]['ev'] = ev; e = next((e for e in ev if e.get('o') and d['a'] <= e['q'] < d['b']), None); p = e and next((x for x in ev if x.get('o') and x['q'] + x['d'] == e['q']), None)
            if not p: continue
            done = 1
            if e.pop('nw', None):
                if p['n'] == e['n'] and p['o'] == e['o']: p['tb'] = e['ts'] = 1
            else: e['nw'] = 1; e.pop('ts', None); p.pop('tb', None); done = 2
        if not done: raise No('Nothing is held into that note: it starts afresh already.')
        w = self.study.say(d['a'], d['b']); return f'{"new" if done == 2 else "joined"} ooh, {self.called(d["to"])}, {w}', f'{self.called(d["to"])}, {w}: ' + ('starts afresh.' if done == 2 else 'goes on from the note before.')

    @staticmethod
    def within(evs, a, b):
        out = []
        for e in evs:
            if e['q'] >= b or e['q'] < a: continue
            if e['q'] + e['d'] > b:
                q = e['q']; ps = cutup(b - q, q % 96)
                for i, d in enumerate(ps): x = {**copy.deepcopy(e), 'q': q, 'd': d}; x.pop('tb', None); x.update({'tb': 1} if i + 1 < len(ps) else {}); x.update({'ts': 1} if i or e.get('ts') else {}); out.append(x); q += d
            else: out.append(copy.deepcopy(e))
        for e in out:
            if e.get('tb') and not any(x['q'] == e['q'] + e['d'] and x.get('ts') and x['v'] == e['v'] for x in out): e.pop('tb')
            if e.get('ts') and not any(x['q'] + x['d'] == e['q'] and x.get('tb') and x['v'] == e['v'] for x in out): e.pop('ts')
        return out

    def erase(self, d):
        a, b, to = d['a'], d['b'], d['to']; n = sum(len(e['n']) for t in to for e in self.st['targets'][t]['ev'] if e['q'] < b and e['q'] + e['d'] > a)
        cut = sum(self.put(t, a, b, [], [{'a': a, 'b': b, 'st': None, 'k': 'rest'}]) for t in to); w = self.study.say(a, b)
        return f'erased {self.called(to)}, {w}', f'{self.called(to)}: rests in {w}.' + (' A held note before it now ends there.' if cut else '') if n else f'{self.called(to)}: {w} had no notes. Marked as rests.'

    def chain(self, t, e, k):
        """every tied piece of note k of e"""
        evs = self.st['targets'][t]['ev']; p = e['n'][k][:3]; out = [(e, k)]
        for way, step in (('ts', -1), ('tb', 1)):
            x = e
            while x.get(way):
                y = next((y for y in evs if y['v'] == x['v'] and (y['q'] + y['d'] == x['q'] if step < 0 else y['q'] == x['q'] + x['d']) and any(n[:3] == p for n in y['n'])), None)
                if y is None: break
                out.append((y, sorted((i for i, n in enumerate(y['n']) if n[:3] == p), key=lambda i: moved(y['n'][i]) != moved(e['n'][k]))[0])); x = y
        return out

    def move(self, d):
        """notes: [[target, q, v, midi], ...]; by: semitones | steps: steps of the key | back: as picked | respell"""
        S = self.study; todo = {}
        for t, q, v, m in d['notes']:
            for e in self.st['targets'][t]['ev']:
                if e['q'] == q and e['v'] == v:
                    ks = sorted((k for k, n in enumerate(e['n']) if midi(n) == m), key=lambda k: not moved(e['n'][k]))              # one moved onto another of the chord: that one goes on
                    for x, kk in self.chain(t, e, ks[0]) if ks else (): todo[id(x), kk] = (t, x, kk)
        if not todo: raise No('That note is not there any more.')
        new = []
        for t, e, k in todo.values():
            n = e['n'][k]; o = n[3:6] or n[:3]
            if d.get('back'): p = o
            elif d.get('respell'):
                m = midi(n); alts = [[s, a, oo] for s in range(7) for a in (-1, 0, 1) for oo in range(n[2] - 1, n[2] + 2) if midi([s, a, oo]) == m and [s, a, oo] != n[:3]]
                if not alts: raise No('That note has no other everyday spelling.')
                p = alts[0]
            elif 'steps' in d: x = n[0] + 7 * n[2] + d['steps']; p = [x % 7, S.alter(x % 7), x // 7]
            else: p = S.spell(midi(n) + d['by'], d['by'] > 0)
            if not 21 <= midi(p) <= 108: raise No('That is off the end of the piano.')
            new.append((e, k, p + o if p != o else p))
        for e, k, p in new: e['n'][k] = p
        for e in {id(e): e for e, _, _ in new}.values(): e['n'].sort(key=midi) if len(e['n']) > 1 else None
        qs = [e['q'] for e, _, _ in new]; ts = sorted({t for t, *_ in todo.values()}); w = S.say(min(qs), max(qs) + 1)
        return f'moved {self.called(ts)}, {w}', ''

    def copy(self, d):
        S = self.study; a, b = S.bar(d['a'])[1], S.bar(d['b'] - 1)[2]; to = d['to']; dest = next((x for x in S.bars if x[0] == d['bar']), None)
        if not dest: raise No(f'There is no bar {d["bar"]}.')
        by = dest[1] - a
        if not by: raise No('That is where they are already.')
        if b + by > S.end: raise No(f'That would run past the last bar, {S.bars[-1][0]}.')
        if not any(self.st['targets'][t]['sp'] and self.slice(t, a, b)['sp'] for t in to): raise No(f'{self.called(to)} is still empty in {S.say(a, b)}.')
        rhythm = lambda x, y: [e['q'] - x for e in S.staves[S.tune]['ev'] if x <= e['q'] < y and not e.get('ts')]; skip = [x for x in S.bars if a <= x[1] < b and rhythm(x[1], x[2]) != rhythm(x[1] + by, x[2] + by) and any(s['k'] != 'rest' and s['a'] < x[2] and s['b'] > x[1] and any(not e.get('o') and s['a'] <= e['q'] < s['b'] for e in self.st['targets'][t]['ev']) for t in to if t in ('I', 'II') for s in self.st['targets'][t]['sp'])] if to[0] not in 'RL' or len(to) > 2 else []
        plan = []
        for t in to:
            for sp in self.slice(t, a, b)['sp']:
                evs = clip(self.st['targets'][t]['ev'], sp['a'], sp['b'])[0]; src = [] if sp['st'] is None else self.within(self.source(sp['st']), sp['a'] + by, sp['b'] + by); new = []; kind = sp['k']
                if sp['k'] == 'pick' and [(e['q'] + by, e['d'], e['v'], len(e['n'])) for e in evs] == [(e['q'], e['d'], e['v'], len(e['n'])) for e in src]:          # the same choice made there: that staff's notes, with the same moves
                    for e, x in zip(evs, src):
                        x = {k: v for k, v in x.items() if k != 'ids'}
                        for i, n in enumerate(e['n']):
                            if moved(n):
                                o = x['n'][i][:3]; m = midi(o) + midi(n) - midi(n[3:6]); st = o[0] + 7 * o[2] + (n[0] + 7 * n[2]) - (n[3] + 7 * n[5]); p = [st % 7, 0, st // 7]; p[1] = m - midi(p); x['n'][i] = (p if abs(p[1]) < 2 else S.spell(m, True)) + o
                        new.append(x)
                else: new = [{**copy.deepcopy(e), 'q': e['q'] + by} for e in evs]; kind = 'rest' if sp['k'] == 'rest' else 'copy'
                plan.append((t, sp['a'] + by, sp['b'] + by, new, {**sp, 'k': kind}))
        out = {x[1] + by for x in skip}
        for t, x, y, new, sp in plan:
            for _, s, e in S.bars:
                p, q = max(x, s), min(y, e)
                if p < q and not (s in out and t in ('I', 'II')): self.put(t, p, q, [n for n in new if p <= n['q'] < q], [{**sp, 'a': p, 'b': q}])
        for t in to: self.join(t)
        w = S.say(a, b); return f'{self.called(to)}, {w} copied to bar {dest[0]}', f'{self.called(to)}: {w} copied to {S.say(a + by, b + by)}.' + (f' Not bar{"s" if len(skip) > 1 else ""} {", ".join(str(S.bar(x[1] + by)[0]) for x in skip)}: the rhythm is different there.' if skip else '')

    def join(self, t):
        T = self.st['targets'][t]; out = []
        for s in T['sp']:
            if out and out[-1]['b'] == s['a'] and [out[-1].get(k) for k in ('st', 'k', 'm')] == [s.get(k) for k in ('st', 'k', 'm')] and not (s['k'] == 'ooh' and s['a'] in self.study.changes): out[-1]['b'] = s['b']
            else: out.append(dict(s))
        T['sp'] = out
        for e in T['ev']:                                                                              # ties whose other end is not there
            if e.get('tb') and not any(x['q'] == e['q'] + e['d'] and x.get('ts') and x['v'] == e['v'] for x in T['ev']): e.pop('tb')
            if e.get('ts') and not any(x['q'] + x['d'] == e['q'] and x.get('tb') and x['v'] == e['v'] for x in T['ev']): e.pop('ts')

    def group(self, d, make=False):
        g = next((g for g in self.st['keep'] if (g['to'], g['a'], g['b']) == (d['to'], d['a'], d['b'])), None)
        if not g and make: g = {'to': d['to'], 'a': d['a'], 'b': d['b'], 'slots': {}}; self.st['keep'].append(g)
        return g

    def keep(self, d):
        g = self.group(d, True); s = d.get('slot') or next((x for x in LETTERS if x not in g['slots']), None)
        if s not in LETTERS: raise No('A, B, C and D are all in use for these beats. Press one with Shift to write over it.')
        g['slots'][s] = {t: self.slice(t, d['a'], d['b']) for t in d['to']}; return '', f"Kept as {s}: {self.called(d['to'])}, {self.study.say(d['a'], d['b'])}."

    def use(self, d):
        g = self.group(d)
        if not g or d['slot'] not in g['slots']: raise No(f"There is no {d['slot']} for these beats.")
        for t, x in g['slots'][d['slot']].items(): self.put(t, d['a'], d['b'], x['ev'], copy.deepcopy(x['sp'])); self.join(t)
        return f"{self.called(d['to'])}, {self.study.say(d['a'], d['b'])}, version {d['slot']}", f"Version {d['slot']}."

    def versions(self, to, a, b):
        """what stood in a-b before, newest first, each once"""
        cur = copy.deepcopy(self.st['targets']); view = lambda T: {t: {'ev': clip(T[t]['ev'], a, b)[0], 'sp': [{**s, 'a': max(a, s['a']), 'b': min(b, s['b'])} for s in T[t]['sp'] if s['a'] < b and s['b'] > a]} for t in to}
        sig = lambda v: json.dumps({t: [(e['q'], e['d'], [n[:3] for n in e['n']]) for e in x['ev']] for t, x in v.items()}); seen = {sig(view(cur))}; out = []
        for h in reversed(self.st['hist']):
            self.apply(cur, h, 0); v = view(cur)
            if sig(v) not in seen: seen.add(sig(v)); out.append({'before': h['id'], 'label': h['label'], 'who': h['who'], 'at': h['at'][11:16], 'notes': [[LET[n[0]] + {-1: '♭', 1: '♯'}.get(n[1], '') + str(n[2]) for n in e['n']][-1] for t in to for e in v[t]['ev'] if not e.get('ts')][:12], 'v': copy.deepcopy(v)})
        return out[:12]

    def restore(self, d):
        v = next((v for v in self.versions(d['to'], d['a'], d['b']) if v['before'] == d['before']), None)
        if not v: raise No('That version is not in the history any more.')
        for t, x in v['v'].items(): self.put(t, d['a'], d['b'], x['ev'], x['sp']); self.join(t)
        w = self.study.say(d['a'], d['b']); return f"{self.called(d['to'])}, {w}, an earlier version", f"{self.called(d['to'])}, {w}: as it was before “{v['label']}”."

    # --- words, sound
    def dress(self, t):
        """[(event, [text, syllabic] or None, the part whose word it is)] for a singing staff; a note joined to the one before with no word of its own goes on with its vowel"""
        S = self.study; T = self.st['targets'][t]; out = []; end = None; last = None
        for e in T['ev']:
            if e.get('o') and not e.get('ts'):                                                        # an ooh: its word once, then on through the notes that touch it
                go = last and end == e['q'] and last.get('o') == e['o'] and not e.get('nw') and midi(last['n'][0]) != midi(e['n'][0]); out.append((e, None if go else [e['o'], 'single'], None if go else e['o'])); end = e['q'] + e['d']; last = e; continue
            joined = end == e['q'] and not (last and last.get('o')); last = e if not e.get('ts') or not last else last
            if e.get('ts') or (out and e['q'] == out[-1][0]['q']): out.append((e, None, None)); end = e['q'] + e['d']; continue
            sp = next((s for s in T['sp'] if s['a'] <= e['q'] < s['b']), None); own = S.staves[sp['st']]['part'] if sp and sp['st'] is not None and sp['k'] == 'pick' else None; w = p = None
            for p in (own, S.conf['tune']):
                if p and S.words.get(p) and e['q'] in S.words[p]: w = S.words[p][e['q']]; break
            if w is None and not joined: w = S.inforce(e['q']); p = 'in force'
            out.append((e, w, p if w else None)); end = e['q'] + e['d']
        return out

    # --- the score
    def bar_xml(self, t, num, s, e, staff, voice, dressed):
        """the elements of one bar of one staff"""
        evs = [x for x in self.st['targets'][t]['ev'] if s <= x['q'] < e]; out = []; two = len({x['v'] for x in evs}) == 2; key = {}; table = []; S = self.study; word = {id(x): w for x, w, _ in dressed}; prev = {}
        el = lambda p, tag, text=None, **k: (setattr(x := ET.SubElement(p, tag, {a.replace('_', '-'): str(v) for a, v in k.items()}), 'text', text), x)[1]
        def rest(q, d, whole=False):
            n = ET.Element('note', id=f'{t}r{q}'); el(n, 'rest', **({'measure': 'yes'} if whole else {})); el(n, 'duration', str(d)); el(n, 'voice', str(voice))
            if not whole: ty = next(x for x in TYPES if x[0] == d); el(n, 'type', ty[1]); [el(n, 'dot') for _ in range(ty[2])]
            if staff: el(n, 'staff', str(staff))
            out.append(n); table.append({'q': q, 'd': d, 'id': f'{t}r{q}'})
        for v in (0, 1) if two else (0,):
            mine = [x for x in evs if not two or x['v'] == v]; q = s; first = len(out)
            if v: b = ET.Element('backup'); el(b, 'duration', str(e - s)); out.append(b)
            if not mine: rest(s, e - s, True); continue
            for x in mine:
                if x['q'] < q: continue
                if x['q'] > q:
                    if v: f = ET.Element('forward'); el(f, 'duration', str(x['q'] - q)); el(f, 'voice', str(voice + 1)); staff and el(f, 'staff', str(staff)); out.append(f)
                    else:
                        for d in self.rests(q - s, x['q'] - s): rest(q, d); q += d
                ids = []
                for k, n in enumerate(once(x['n'])):
                    i = f"{t}n{x['q']}v{x['v']}k{k}"; ids.append(i); o = ET.Element('note', id=i)
                    if k: el(o, 'chord')
                    p = el(o, 'pitch'); el(p, 'step', LET[n[0]]); n[1] and el(p, 'alter', str(n[1])); el(p, 'octave', str(n[2])); el(o, 'duration', str(x['d']))
                    if x.get('ts'): el(o, 'tie', type='stop')
                    if x.get('tb'): el(o, 'tie', type='start')
                    el(o, 'voice', str(voice + v)); ty = next(y for y in TYPES if y[0] == x['d']); el(o, 'type', ty[1]); [el(o, 'dot') for _ in range(ty[2])]
                    was = prev.get((n[0], n[2]), S.alter(n[0]))
                    if n[1] != was and not x.get('ts'): el(o, 'accidental', {0: 'natural', 1: 'sharp', -1: 'flat', 2: 'double-sharp', -2: 'flat-flat'}[n[1]])
                    if not x.get('ts'): prev[n[0], n[2]] = n[1]
                    if two: el(o, 'stem', 'down' if v else 'up')
                    if staff: el(o, 'staff', str(staff))
                    marks = ET.Element('notations')
                    if x.get('ts'): el(marks, 'tied', type='stop')
                    if x.get('tb'): el(marks, 'tied', type='start')
                    if not k:
                        [el(marks, 'slur', type=y, number=1) for f, y in (('so', 'stop'), ('sa', 'start')) if (id(x), f) in self.sl]
                        if x.get('tr'): el(el(marks, 'ornaments'), 'tremolo', str(x['tr']), type='single')
                    if len(marks): o.append(marks)
                    if not k and word.get(id(x)): l = el(o, 'lyric', number=1); el(l, 'syllabic', word[id(x)][1]); el(l, 'text', word[id(x)][0]); x.get('o') and self.holds(t, x) and el(l, 'extend')
                    out.append(o)
                table.append({'q': x['q'], 'd': x['d'], 'v': x['v'], 'ids': ids, 'n': once(x['n']), **({'ts': 1} if x.get('ts') else {}), **({'tb': 1} if x.get('tb') else {}), **({'o': x['o'], 'nw': x.get('nw', 0)} if x.get('o') else {})}); q = x['q'] + x['d']; out[-len(ids)].set('_e', f"{x['q']} {x['d']}")
            if q < e and not v:
                for d in self.rests(q - s, e - s): rest(q, d); q += d
            elif q < e: f = ET.Element('forward'); el(f, 'duration', str(e - q)); el(f, 'voice', str(voice + 1)); staff and el(f, 'staff', str(staff)); out.append(f)
            self.beam([o for o in out[first:] if o.get('_e')], s)
        for o in out: o.attrib.pop('_e', None)
        return out, table

    @staticmethod
    def rests(a, b):
        out = []
        while a < b:
            d = next(d for d in (48, 24, 12, 6) if a % d == 0 and a + d <= b); out.append(d); a += d
        return out

    @staticmethod
    def beam(ns, s):
        """eighths and 16ths that touch, joined within half a bar"""
        g = []; groups = []
        for o in ns:
            q, d = map(int, o.get('_e').split()); short = d < 24
            if short and g and g[-1][1] + g[-1][2] == q and (g[-1][1] - s) // 48 == (q - s) // 48: g.append((o, q, d))
            else: groups.append(g); g = [(o, q, d)] if short else []
        for g in groups + [g]:
            if len(g) < 2: continue
            for i, (o, q, d) in enumerate(g):
                at = next((k for k, x in enumerate(o) if x.tag in ('notations', 'lyric')), len(o)); b = ET.Element('beam', number='1'); b.text = 'begin' if not i else 'end' if i + 1 == len(g) else 'continue'; o.insert(at, b)
                if d < 12:
                    l, r = i > 0 and g[i - 1][2] < 12 and g[i - 1][1] // 24 == q // 24, i + 1 < len(g) and g[i + 1][2] < 12 and g[i + 1][1] // 24 == q // 24; b = ET.Element('beam', number='2'); b.text = 'continue' if l and r else 'end' if l else 'begin' if r else 'backward hook' if i else 'forward hook'; o.insert(at + 1, b)

    def holds(self, t, x): return bool(x.get('tb')) or any(id(e) == id(x) for e in self.runs.get(t, ()))

    def slurs(self, t):
        evs = [e for e in self.st['targets'][t]['ev'] if not e['v']]; run = []
        for e, w, _ in self.dress(t) + [({}, 1, 0)]:                                                  # one slur over an ooh of several pitches
            if w or not e.get('o'):
                if len({midi(x['n'][0]) for x in run}) > 1: self.sl |= {(id(run[0]), 'sa'), (id(run[-1]), 'so')}; self.runs.setdefault(t, []).append(run[0])
                run = []
            if e.get('o'): run.append(e)
        for i, e in enumerate(evs):
            if e.get('sa'):
                q = e['q'] + e['d']
                for x in evs[i + 1:]:
                    if x['q'] != q or (x.get('sa') and not x.get('so')): break
                    if x.get('so'): self.sl |= {(id(e), 'sa'), (id(x), 'so')}; break
                    q += x['d']

    def write(self):
        S = self.study; self.tables = {}; self.sl = set(); self.runs = {}; root = S.root
        for pid in {p for p, _ in S.conf['targets'].values()}:
            p = S.parts[pid]; ts = sorted((s, t) for t, (q, s) in S.conf['targets'].items() if q == pid); [self.slurs(t) for _, t in ts]; dressed = {t: self.dress(t) if t in ('I', 'II') else [] for _, t in ts}; oc = {}; cl = {}
            for i, m in enumerate(p.findall('measure')):
                num, s, e = S.bars[i]; at = m.find('attributes')
                for x in list(m):
                    if x.tag in ('note', 'backup', 'forward', 'direction') or (x.tag == 'attributes' and x.get('made')): m.remove(x)
                if at is not None and at.find('divisions') is not None: at.find('divisions').text = str(U)
                new = []
                for k, (st, t) in enumerate(ts):
                    if k: b = ET.Element('backup'); ET.SubElement(b, 'duration').text = str(e - s); new.append(b)
                    els, tab = self.bar_xml(t, num, s, e, st if len(ts) > 1 else None, 1 + 4 * k, dressed[t]); self.tables.setdefault(t, []).extend(tab)
                    if len(ts) > 1: els = self.signs(t, st, els, oc, cl, s)
                    new += els
                bar = m.find('barline'); k = list(m).index(bar) if bar is not None else len(m)
                for j, x in enumerate(new): m.insert(k + j, x)
        tree = ET.ElementTree(root); tmp = os.path.join(self.dir, '.shown'); tree.write(tmp, encoding='utf-8', xml_declaration=True); os.replace(tmp, os.path.join(self.dir, 'shown.musicxml'))
        out = copy.deepcopy(root); mine = {p for p, _ in S.conf['targets'].values()}; pl = out.find('part-list')
        for x in list(pl):
            if x.tag == 'part-group' or x.get('id') not in mine: pl.remove(x)
        for x in out.findall('part'):
            if x.get('id') not in mine: out.remove(x)
        for c in out.findall('credit'): out.remove(c)
        first = out.find('part')
        for m, src in zip(first.findall('measure'), S.parts[S.conf['tune']].findall('measure')):                      # chord symbols and tempo go with it
            for h in reversed(src.findall('harmony')): m.insert(1 if m.find('attributes') is not None else 0, copy.deepcopy(h))
        for n in out.iter('note'): n.attrib.pop('id', None)
        for m in out.iter('measure'): [x.attrib.pop('made', None) for x in m.findall('attributes')]
        tmp = os.path.join(self.dir, '.arr'); ET.ElementTree(out).write(tmp, encoding='utf-8', xml_declaration=True); os.replace(tmp, os.path.join(self.dir, 'arrangement.musicxml'))

    def export(self, title, folder):
        """dated copies to keep or open in a notation program: the arrangement alone, and every staff. Never writes over an earlier one."""
        os.makedirs(folder, exist_ok=True); now = time.strftime('%Y-%m-%d %H.%M'); n = 1; kinds = ('arrangement', 'arrangement and scratchwork')
        name = lambda k: os.path.join(folder, f'{title} - {k} {now}{f" ({n})" if n > 1 else ""}.musicxml')
        while any(os.path.exists(name(k)) for k in kinds): n += 1
        tempo = next((d for d in self.study.parts[self.study.conf['tune']].iter('direction') if d.find('sound[@tempo]') is not None or d.find('.//metronome') is not None), None)
        for k, src in zip(kinds, ('arrangement', 'shown')):
            r = ET.parse(os.path.join(self.dir, src + '.musicxml')).getroot(); w = r.find('work')
            if w is None: w = ET.Element('work'); r.insert(0, w)
            t = w.find('work-title'); t = ET.SubElement(w, 'work-title') if t is None else t; t.text = title
            for x in r.iter():
                if x.tag == 'attributes': x.attrib.pop('made', None)
                elif x.tag == 'note': x.attrib.pop('id', None)
            if k == 'arrangement':
                for x in r.iter('part-name'): x.text = re.sub(r'^\d+ ', '', x.text or '')
                m = r.find('part/measure')
                if tempo is not None and not any(True for _ in m.iter('metronome')): m.insert(1 if m.find('attributes') is not None else 0, copy.deepcopy(tempo))
            for d in r.iter('direction'):                                                                    # a tempo that is only for playback: print it
                b = d.find('sound[@tempo]'); y = d.find('direction-type')
                if b is not None and d.find('.//metronome') is None and not ''.join(y.itertext()).strip(): y.clear(); z = ET.SubElement(y, 'metronome'); ET.SubElement(z, 'beat-unit').text = 'quarter'; ET.SubElement(z, 'per-minute').text = b.get('tempo')
            ET.ElementTree(r).write(name(k), encoding='utf-8', xml_declaration=True)
        return [name(k) for k in kinds]

    def signs(self, t, st, els, oc, cl, s):
        """the 8vb lines and clef changes the picked notes had: each starts before its first note and ends after its last"""
        evs = self.st['targets'][t]['ev']; T = {(e['q'], e['v']): e for e in evs}; out = []; q = s; i = 0; home = 'GF'[st - 1]; two = len({e['v'] for e in evs if e['q'] // 96 == s // 96}) == 2; v = 0
        def sign(kind, tag, place, **k): d = ET.Element('direction', placement=place); ET.SubElement(ET.SubElement(d, 'direction-type'), tag, type=kind, **k); ET.SubElement(d, 'staff').text = str(st); return d
        def clef(c): a = ET.Element('attributes', made='1'); x = ET.SubElement(a, 'clef', number=str(st)); ET.SubElement(x, 'sign').text = c; ET.SubElement(x, 'line').text = {'G': '2', 'F': '4'}[c]; return a
        while i < len(els):
            x = els[i]; j = i + 1
            while j < len(els) and els[j].find('chord') is not None: j += 1
            d = int(x.findtext('duration')); e = None
            if x.tag == 'note' and x.find('pitch') is not None: e = T.get((q, v)) or next((T[k] for k in ((q, 0), (q, 1)) if k in T), None)
            if e and not v:
                if e.get('cl') and cl.get(t, home) != e['cl']: out.append(clef(e['cl'])); cl[t] = e['cl']
                if e.get('oc') and not oc.get(t): out.append(sign('up', 'octave-shift', 'below', size='8', number='1')); oc[t] = 1
                if e.get('tr') and e.get('wd'): out.append(sign(e['wd'], 'wedge', 'above'))
            out += els[i:j]; q = q + d if x.tag != 'backup' else s; v = 1 if x.tag == 'backup' else v
            if e and not v:
                if e.get('tr') and e.get('wd'): out.append(sign('stop', 'wedge', 'above'))
                nxt = next((n for n in evs if n['q'] >= q), None)
                if oc.get(t) and not (nxt and nxt.get('oc')): out.append(sign('stop', 'octave-shift', 'below', size='8', number='1')); oc[t] = 0
                if cl.get(t, home) != home and not (nxt and nxt.get('cl')): out.append(clef(home)); cl[t] = home
            i = j
        return out

    def save(self):
        self.write(); tmp = self.file + '.new'
        with open(tmp, 'w') as f: json.dump(self.st, f, ensure_ascii=False)
        os.replace(tmp, self.file)

    def view(self):
        """what the page needs: every staff's events by the names they are drawn with, the stretches, what is still open"""
        S = self.study; staves = []
        for i, s in enumerate(S.staves):
            ev = self.tables[s['to']] if s['to'] else sorted(s['ev'] + s['rests'], key=lambda e: e['q']); draft = s['part'] not in S.conf['published'] and s['part'] != S.conf.get('palette')
            staves.append({'name': s['name'], 'part': s['part'], 'to': s['to'], 'piano': s['part'] in S.conf['pianos'], 'source': s['part'] in S.conf['published'], 'palette': s['part'] == S.conf.get('palette'), 'low': s['low'], 'ev': [[e['q'], e['d'], e.get('v', 0), [[i, midi(n), n[0] + 7 * n[2], n[1], (midi(n) - midi(n[3:6]) if moved(n) else 0) if len(n) > 3 else 0, int(draft and S.is_new(e['q'], midi(n), s['part'] in S.conf['pianos']))] for i, n in zip(e['ids'], e['n'])] if 'n' in e else e['id'], (1 if e.get('ts') else 0) + (2 if e.get('tb') else 0), *([e['o'], e['nw']] if e.get('o') else [])] for e in ev]})
        spans = []
        for t, T in self.st['targets'].items():
            for s in T['sp']:
                same = True
                if s['k'] == 'pick' and not S.staves[s['st']]['to']: src = {(e['q'], midi(n)) for e in S.staves[s['st']]['ev'] for n in e['n']}; same = all((e['q'], midi(n[3:6] or n)) in src for e in T['ev'] if s['a'] <= e['q'] < s['b'] for n in e['n'])
                spans.append({'to': t, **s, 'same': same})
        tune = S.staves[S.tune]['ev']; todo = [n for n, a, b in S.bars if any(a <= e['q'] < b for e in tune) and any(not any(s['a'] < b and s['b'] > a for s in self.st['targets'][t]['sp']) for t in ('I', 'II') if t in self.st['targets'])]
        h = self.st['hist']; r = self.st['redo']; last = h[-1] if h else None
        return {'version': self.st['version'], 'staves': staves, 'spans': spans, 'todo': todo, 'keep': [{'to': g['to'], 'a': g['a'], 'b': g['b'], 'slots': sorted(g['slots'])} for g in self.st['keep']], 'undo': last and {'label': last['label'], 'who': last['who'], 'id': last['id']}, 'redo': r[-1]['label'] if r else None, 'groups': S.conf.get('groups', []), 'tune': S.tune, 'rounded': S.rounded, 'last': next((min(x) for g in reversed(h) if (x := [e['q'] for t in g['diff'].values() for e in t['in'] + t['out']])), None)}
