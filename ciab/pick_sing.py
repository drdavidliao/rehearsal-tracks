"""The sound of what was picked (pick.py), kept up to date: serve.py starts this and it runs until the server stops.

    python3 ciab/pick_sing.py TAKE_FOLDER PICKS_FOLDER [--once]

At every change: Part I and Part II are put together at once from what Paul has already sung (a phrase picked whole is that very singing);
phrases that are new (a moved note, two sources joined in one breath, another place's words) play in piano for now where a note was moved, then
Paul sings them, whole phrases at a time, and they replace it. The piano part is always played afresh.
Writes PICKS_FOLDER/sound/VERSION-STAGE I.flac, II.flac, P.flac and then sound.json {version, stage, waiting: [[part, from, to], ...], take, failed}.
"""
import hashlib, json, os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paul                                                                        # runs this file again with ciab's Python if needed
import glob, numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from scipy.signal import resample_poly
from pick import Study, Picks, midi, U
TAKE, DIR = map(os.path.abspath, [a for a in sys.argv[1:] if not a.startswith('--')][:2]); ONCE = '--once' in sys.argv; SR = paul.SR; OUT = os.path.join(DIR, 'sound'); CACHE = os.path.join(DIR, 'sung'); [os.makedirs(d, exist_ok=True) for d in (OUT, CACHE)]
T = json.load(open(os.path.join(TAKE, 'take.json'))); SEC = 60 / T['bpm'] / U; LEAD = T['lead_in']; CONF = T['pick']; STUDY = Study(os.path.join(TAKE, 'show.musicxml'), CONF)
STEM = {}
def stem(name):
    if name not in STEM: STEM[name] = sf.read(os.path.join(TAKE, f'stem {T["stems"].index(name)}.flac'), dtype='float32')[0]
    return STEM[name]
level = lambda y: float(np.sqrt(np.mean(y[np.abs(y) > 1e-3] ** 2))) if (np.abs(y) > 1e-3).any() else 1.
TOTAL = len(stem(T['stems'][0])); LOUD = level(stem(CONF['stems'][CONF['tune']])); SOFT = level(stem('piano')); at = lambda q: round((LEAD + q * SEC) * SR)



def piano(notes, a=0, b=None):
    """[(q, d, midi)] in ticks, played; the sound from tick a to b, with its ringing"""
    y = paul.piano([[(q - a) / U, d / U, m] for q, d, m in notes], SEC * U, round((LEAD + ((b or STUDY.end) - a) * SEC + 1) * SR)); return y[round(LEAD * SR):] if a else y



def words(pid):
    """{tick: (onset, vowel, coda)} for a part's own words, each pronounced once"""
    ws = [[q, 0, 0, t, s] for q, (t, s) in sorted(STUDY.words[pid].items())]; ph = paul.pronounce(ws); return {w[0]: ph[id(w)] for w in ws if id(w) in ph}
SAID = {p: words(p) for p in STUDY.words if STUDY.words[p]}
def in_force(q): S = SAID[CONF['tune']]; return S[max((k for k in S if k <= q), default=min(S))]


OOH = {'ooh': ([], 'uw', []), 'aah': ([], 'aa', [])}


def phrases(P, t):
    """[[(q, d, midi, phones or None, clean source index or None, moved)], ...]: a singing staff's notes, ties joined, top line, one list for each breath"""
    ns = []; sp = P.st['targets'][t]['sp']; fresh = set(); was = None                    # fresh: where an ooh starts or words follow one, a breath of its own
    for e, w, p in P.dress(t):
        n = max(e['n'], key=midi)
        if e.get('ts') and ns and ns[-1][0] + ns[-1][1] == e['q']: ns[-1][1] += e['d']; continue
        if ns and ns[-1][0] == e['q']:
            if midi(n) > ns[-1][2]: ns[-1][2] = midi(n)
            continue
        if p in OOH or (was and not e.get('o')): fresh.add(e['q'])
        was = e.get('o'); s = next((s for s in sp if s['a'] <= e['q'] < s['b']), None); mv = len(n) > 3 and midi(n) != midi(n[3:6]); src = s['st'] if s and s['k'] == 'pick' and not mv else None
        ns.append([e['q'], e['d'], midi(n), None if p is None else OOH[p] if p in OOH else in_force(e['q']) if p == 'in force' else SAID[p].get(e['q']) or in_force(e['q']), src, mv])
    out = []
    for n in ns:
        if out and out[-1][-1][0] + out[-1][-1][1] == n[0] and n[0] not in fresh: out[-1].append(n)
        else: out.append([n])
    return out


WHOLE = {}
def source_phrases(i):
    """{(first tick, end): [(q, d, midi)]}: the breaths a source staff was sung in"""
    if i not in WHOLE:
        ns = []
        for e in STUDY.staves[i]['ev']:
            m = max(map(midi, e['n']))
            if e.get('ts') and ns and ns[-1][0] + ns[-1][1] == e['q']: ns[-1][1] += e['d']
            elif ns and ns[-1][0] == e['q']: ns[-1][2] = max(m, ns[-1][2])
            else: ns.append([e['q'], e['d'], m])
        out = []
        for n in ns:
            if out and out[-1][-1][0] + out[-1][-1][1] == n[0]: out[-1].append(n)
            else: out.append([n])
        WHOLE[i] = {(r[0][0], r[-1][0] + r[-1][1]): [tuple(n) for n in r] for r in out}
    return WHOLE[i]


def lay(y, x, s, a=.004, b=.01):
    """x added to y from sample s, its ends rounded off"""
    if s < 0: x = x[-s:]; s = 0
    x = np.array(x[:len(y) - s], dtype=float); n, m = min(len(x) // 2, int(a * SR)), min(len(x) // 2, int(b * SR)); x[:n] *= np.linspace(0, 1, n); x[len(x) - m:] *= np.linspace(1, 0, m); y[s:s + len(x)] += x


def sung(r):
    """a breath sung by Paul: (sound, seconds before its first note). Kept on disk: the same notes and words are never sung twice"""
    ns = [[(n[0] - r[0][0]) / U, n[1] / U, n[2], 'x' if n[3] else None, 'single'] for n in r]; key = hashlib.md5(json.dumps([[n[0] - r[0][0], n[1], n[2], n[3]] for n in r] + [T['bpm']]).encode()).hexdigest(); f = os.path.join(CACHE, key)
    if not os.path.exists(f + '.json'):
        x, lead, err = paul.run(ns, {id(a): b[3] for a, b in zip(ns, r) if b[3]}, SEC * U, 25); y = resample_poly(x, SR // paul.SR_D, 1); sf.write(f + '.flac', np.clip(y / max(1, np.abs(y).max()), -1, 1), SR); json.dump({'lead': lead, 'ms': max(map(abs, err))}, open(f + '.json', 'w'))
    return sf.read(f + '.flac')[0], json.load(open(f + '.json'))['lead']


def keys():
    """each piano key of the held chords and an octave around, for the page to sound a note the moment it is clicked"""
    d = os.path.join(DIR, 'keys'); os.makedirs(d, exist_ok=True)
    for m in range(36, 85):
        f = os.path.join(d, f'{m}.flac')
        if not os.path.exists(f): y = paul.piano([[0, 4, m]], 1, round((LEAD + 4) * SR))[round(LEAD * SR) - 100:]; sf.write(f + '.tmp', y / max(np.abs(y).max(), 1e-9) * .5, SR, format='FLAC'); os.replace(f + '.tmp', f)


def build(P, version, newer):
    st = P.st; todo = []; plain = {}
    def publish(stage, tracks, waiting, failed=''):
        os.makedirs(OUT, exist_ok=True)
        for t, y in tracks.items(): sf.write(os.path.join(OUT, f'{version}-{stage} {t}.flac'), np.clip(y, -1, 1), SR)
        tmp = os.path.join(DIR, '.sound'); json.dump({'version': version, 'stage': stage, 'waiting': waiting, 'take': os.path.basename(TAKE), 'failed': failed}, open(tmp, 'w')); os.replace(tmp, os.path.join(DIR, 'sound.json'))
        for f in sorted(os.listdir(OUT), key=lambda f: os.path.getmtime(os.path.join(OUT, f)))[:-9]: os.remove(os.path.join(OUT, f))
    tracks = {}
    for t in ('I', 'II'):
        if t not in st['targets']: continue
        y = np.zeros(TOTAL); tracks[t] = y
        for r in phrases(P, t):
            a, b = r[0][0], r[-1][0] + r[-1][1]; srcs = {n[4] for n in r}; i = next(iter(srcs)); own = CONF['stems'].get(STUDY.staves[i]['part']) if len(srcs) == 1 and i is not None else None
            if own and source_phrases(i).get((a, b)) == [tuple(n[:3]) for n in r]:                                                # the very breath that was sung
                before = max([e for _, e in source_phrases(i) if e <= a], default=0); s, e = max(at(a) - int(.35 * SR), at(before)), at(b) + int(.03 * SR); lay(y, stem(own)[s:e], s); continue
            todo.append((t, r)); keep = np.zeros(TOTAL); k = 0
            while k < len(r):                                                                                                      # for now: pieces of what was sung, piano for the rest
                j = k
                while j < len(r) and r[j][4] == r[k][4]: j += 1
                x, z = r[k][0], r[j - 1][0] + r[j - 1][1]; nm = CONF['stems'].get(STUDY.staves[r[k][4]]['part']) if r[k][4] is not None else None
                if nm: lay(keep, stem(nm)[at(x) - int(.03 * SR):at(z) - int(.03 * SR if j < len(r) else 0)], at(x) - int(.03 * SR), .01, .01)
                else: p = piano([n[:3] for n in r[k:j]], x, z); lay(keep, p[:round((z - x) * SEC * SR) + int(.15 * SR)] * LOUD * 1.2 / level(p), at(x))
                k = j
            plain[id(r)] = keep
    if 'R' in st['targets']:
        ev = []; tied = {}; roll = []
        for t in 'RL':
            for e in st['targets'][t]['ev']:
                for n in e['n']:
                    m = midi(n); k = (t, m, e['q'])
                    if e.get('ts') and k in tied: x = tied.pop(k); x[1] += e['d']
                    else: x = [e['q'], e['d'], m]; (roll if e.get('tr') else ev).append(x)
                    if e.get('tb'): tied[t, m, e['q'] + e['d']] = x
        y = piano(ev) if ev else np.zeros(TOTAL); y = np.pad(y, (0, max(0, TOTAL - len(y))))[:TOTAL]
        for q, d in {(x[0], x[1]) for x in roll}:                                                                                  # a tremolo: its notes in turn, 12 a second, growing
            ms = sorted({x[2] for x in roll if x[0] == q}); step = 1 / 12 / SEC; p = piano([(k * step, step, ms[k % len(ms)]) for k in range(int(d / step))], 0, d)[round(LEAD * SR):]; n = round(d * SEC * SR); p = p[:n]; lay(y, p * 10 ** (np.linspace(-30, 0, len(p)) / 20), at(q))
        tracks['P'] = y * SOFT / level(y) if ev or roll else y
    now = {t: y + sum((plain[id(r)] for tt, r in todo if tt == t), np.zeros(TOTAL)) if t != 'P' else y for t, y in tracks.items()}
    waiting = [[t, r[0][0], r[-1][0] + r[-1][1], int(any(n[4] is None for n in r))] for t, r in todo]; publish(0, now, waiting)
    if not todo: return
    done = {}; failed = ''
    def one(x):
        if newer(): return None
        try: return sung(x[1])
        except (Exception, SystemExit) as e: return f'{STUDY.say(x[1][0][0], x[1][0][0] + 1)}: {e}'[:200]
    with ThreadPoolExecutor(6) as ex: got = list(ex.map(one, todo))
    if newer(): return
    left = []
    for (t, r), g, w in zip(todo, got, waiting):
        if isinstance(g, str): failed = g; tracks[t] = tracks[t] + plain[id(r)]; left.append(w); continue
        y, lead = g; lay(tracks[t], y * LOUD / level(y), at(r[0][0]) - round(lead * SR))
    publish(1, tracks, left, failed)


def main():
    f = os.path.join(DIR, 'picks.json'); last = None; parent = os.getppid()
    version = lambda: json.load(open(f))['version'] if os.path.exists(f) else 0
    class Read(Picks):                                                                                                         # reads only: the server is the one that writes
        def write(self): self.tables = {}
    while True:
        try: v = version()
        except ValueError: v = last
        if v != last:
            last = v; P = Read(DIR, STUDY); t = time.time()
            try: build(P, P.st['version'], lambda: version() != P.st['version'])
            except Exception as e:
                import traceback; traceback.print_exc(); json.dump({'version': v, 'stage': -1, 'waiting': [], 'take': os.path.basename(TAKE), 'failed': f'{type(e).__name__}: {e}'}, open(os.path.join(DIR, 'sound.json'), 'w'))
            print(f'version {v}: {time.time() - t:.1f} s', flush=True)
            threading.Thread(target=keys, daemon=True).start() if not os.path.exists(os.path.join(DIR, 'keys', '84.flac')) else None
        if ONCE: return
        if os.getppid() != parent: return
        time.sleep(.08)


if __name__ == '__main__': main()
