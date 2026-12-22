"""Hear some bars sung by DECtalk's Perfect Paul: quick, exactly in time, with the words. The usual way to listen while writing.

    python3 ciab/paul.py score.musicxml 14-18 [--note="what changed"] [--no-piano] [--hold=7]

Every part with words is sung (two parts: a little left and right), the piano plays its own part. DECtalk is given each sound's
length and pitch (phoneme<ms,tone>, tone = MIDI - 35, so C2 to C5), reports where each sound began, and is corrected until every
vowel starts on its note; a second note on one syllable is the vowel again at the new pitch. A run of notes with no rest between
is one call. A first note under a fermata is held --hold seconds, and grows from
nothing if a hairpin is under it (a tremolo is rolled). Words are said as DECtalk says them (SAY holds the exceptions). It ends by measuring the sound: pitch in each note.
Needs DECtalk in ~/Models/dectalk-src/dectalk/dist (github.com/dectalk/dectalk) and the Salamander piano samples.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sing import BOX, PY, cut
if os.path.realpath(sys.prefix) != os.path.realpath(os.path.join(BOX, 'engine/soulx/.venv')): os.execv(PY, [PY, '-W', 'ignore', *sys.argv])
import glob, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pyworld as pw, soundfile as sf
from scipy.signal import resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); DT = os.path.expanduser('~/Models/dectalk-src/dectalk/dist'); BIN = os.path.expanduser('~/Library/Caches/ciab-mic/dtphon')
SALA = os.path.expanduser('~/Pianos/SalamanderGrandPianoV3_48khz24bit'); SR, SR_D = 44100, 11025; LAT = 2 * 71 / SR_D; LEAD = .4; CONS, CMIN, VMIN, PASSES = 65, 28, 70, 8
CODES = dict(enumerate('_ iy ih ey eh ae aa ay aw ah ao ow oy uh uw rr yu ax ix ir er ar or ur w yx r l hx rx lx m n nx el dz en f v th dh s z sh zh p b t d k g dx tx q ch jh df'.split()))
VOW = set('iy ih ey eh ae aa ay aw ah ao ow oy uh uw rr yu ax ix ir er ar or ur el en'.split())
STARTS = set('p r,p l,b r,b l,t r,t w,d r,k r,k l,k w,g r,g l,f r,f l,th r,sh r,s p,s t,s k,s m,s n,s l,s w,s p r,s t r,s k r'.split(','))
SAY = {'really': ['r iy', 'l iy'], "fav'rite": ['f ey v', 'r ix t'], 'i': ['ay'], 'oh': ['ow'], 'o': ['ow'], "'neath": ['n iy th'], 'alleluia': ['ae l', 'l ey', 'l uw', 'yx ah'], 'da': ['d aa'], 'dum': ['d ah m'], 'doo': ['d uw'], 'ooh': ['uw'], 'ah': ['aa'], 'the': ['dh ax'], 'a': ['ax'], 'to': ['t uw'], 'into': ['ih n', 't uw'], "'cause": ['k ah z'], "'em": ['ax m'], 'every': ['eh v', 'r iy']}
OPEN = {'ay': 'aa', 'aw': 'aa', 'ey': 'eh', 'oy': 'ao'}
GLIDE = 75
NAMES = 'C C# D Eb E F F# G Ab A Bb B'.split(); name = lambda m: f'{NAMES[m % 12]}{m // 12 - 1}'; say = lambda t: re.sub(r"[^\w']", '', t.replace('’', "'")).lower()


def dectalk(text):
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(f'{HERE}/dtphon.c'):
        os.makedirs(os.path.dirname(BIN), exist_ok=True); subprocess.run(['clang', '-w', f'-I{DT}/include', '-o', BIN, f'{HERE}/dtphon.c', f'-L{DT}/lib', '-ltts', f'-Wl,-rpath,{DT}/lib'], check=True)
    for k in range(5):                                                                                                       # some words before a full stop give nothing (“rest.”, “o.”), a comma does; and now and then it hangs
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([BIN, f'{d}/o'], input=text if not k else re.sub(r'\.$', ',', text), text=True, cwd=DT, capture_output=True, timeout=25, check=True); x = np.fromfile(f'{d}/o', '<i2').astype(np.float32) / 32768
        ph = [(CODES.get(int(a) % 256, '?'), int(b)) for a, b, _ in (l.split() for l in r.stdout.splitlines()[1:])]
        if len(x) and any(p in VOW for p, _ in ph): return x, ph
    sys.exit(f'DECtalk gave nothing for {text}')


def read(path):
    """{part: [(start q, length q, midi, syllable or None, 'begin|middle|end|single')]} ties joined; piano as (start, length, midi)"""
    r = ET.parse(path).getroot(); names = {p.get('id'): p.findtext('part-name') for p in r.iter('score-part')}; out = {}
    for p in r.findall('part'):
        ns = []; tied = {}; div = 1; bar = 0.
        for m in p.findall('measure'):
            c = last = top = 0.
            for e in m:
                if e.tag == 'attributes' and e.find('divisions') is not None: div = int(e.findtext('divisions'))
                d = float(e.findtext('duration') or 0) / div
                if e.tag == 'backup': c -= d
                elif e.tag == 'forward': c += d
                elif e.tag == 'note' and e.find('grace') is None:
                    if e.find('chord') is None: last = c; c += d
                    q = e.find('pitch')
                    if q is not None:
                        k = 12 * (int(q.findtext('octave')) + 1) + {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}[q.findtext('step')] + int(float(q.findtext('alter') or 0)); ty = {t.get('type') for t in e.findall('tie')}; v = (k, e.findtext('voice'))
                        if 'stop' in ty and v in tied: tied[v][1] += d
                        else:
                            l = e.find('lyric'); n = [bar + last, d, k, l.findtext('text') if l is not None else None, (l.findtext('syllabic') or 'single') if l is not None else None]; ns.append(n); tied[v] = n
                        if 'start' not in ty: tied.pop(v, None)
                top = max(top, c)
            bar += top
        out[names[p.get('id')]] = sorted(ns, key=lambda n: (n[0], n[2]))
    return out


def opening(path, seconds, sec):
    """(end quarter of the opening note, extra seconds if it is under a fermata) when bar 1 starts on a held or rolled note, else zeros; and which parts grow through it"""
    r = ET.parse(path).getroot(); names = {p.get('id'): p.findtext('part-name') for p in r.iter('score-part')}; q = 0; held = False; grow = set(); trem = set()
    for p in r.findall('part'):
        m = p.find('measure'); div = int(m.findtext('attributes/divisions') or 1)
        for n in m.findall('note'):
            if n.find('pitch') is not None:
                ferm = n.find('.//fermata') is not None; roll = n.find('.//tremolo') is not None; held = held or ferm
                if ferm or roll: q = float(n.findtext('duration')) / div
                if roll: trem.add(names[p.get('id')])
                break
        if any(w.get('type') == 'crescendo' for w in m.iter('wedge')): grow.add(names[p.get('id')])
    return (q, max(0, seconds - q * sec) if held else 0, grow, trem)


def pronounce(notes):
    """a (onset, vowel, coda) for each printed syllable, from DECtalk's own pronunciation of the whole word"""
    words = []; cur = []
    for n in notes:
        if n[3] is None: continue
        if n[4] in ('begin', 'single') or not cur: cur = []; words.append(cur)
        cur.append(n)
    key = {id(w): say(''.join(n[3] for n in w)) for w in words}
    with ThreadPoolExecutor(6) as ex: heard = dict(zip(todo := sorted({k for k in key.values() if k not in SAY}), ex.map(lambda w: [p for p, _ in dectalk(w + '.')[1] if p not in ('_', 'q', '?')], todo)))
    out = {}
    for w in words:
        k = key[id(w)]
        if k in SAY and len(SAY[k]) == len(w): sy = [s.split() for s in SAY[k]]
        else:
            ph = heard.get(k) or ' '.join(SAY[k]).split(); ph = [{'dx': 't', 'df': 'd', 'tx': 't', 'lx': 'l', 'rx': 'r'}.get(p, p) for p in ph]; vs = [i for i, p in enumerate(ph) if p in VOW]
            if len(vs) == len(w) + 1 and ph[-1] in ('ix', 'ax') and ph[-2] in 'p b t d k g'.split(): ph.pop(); vs.pop()     # the puff after a final stop: “can't(uh)”
            if len(vs) != len(w): sys.exit(f'“{k}” is printed in {len(w)} syllables, DECtalk says {" ".join(ph)}: add it to SAY')
            at = [0]
            for a, b in zip(vs, vs[1:]):                                       # as many consonants go to the next syllable as can start a word
                c = b
                while c - 1 > a and (c == b and ph[c - 1] != 'nx' or ' '.join(ph[c - 1:b]) in STARTS): c -= 1
                at.append(c)
            sy = [ph[i:j] for i, j in zip(at, at[1:] + [len(ph)])]
        for n, s in zip(w, sy): v = next(i for i, p in enumerate(s) if p in VOW); out[id(n)] = (s[:v], s[v], s[v + 1:])
    return out


def run(ns, ph, sec, before):
    """one unbroken run of notes -> (sound, seconds into it of the first vowel, [error ms])"""
    T = [(n[0] - ns[0][0]) * sec * 1000 for n in ns]; end = T[-1] + ns[-1][1] * sec * 1000 - before; S = []
    for i, n in enumerate(ns):                                                  # the coda is sung on a syllable's last note
        o, v, c = ph.get(id(n), ([], None, [])); S.append([o, v or S[-1][1], c])
        if v is None: S[-1][2] = S[-2][2]; S[-2][2] = []; S[-2][1] = OPEN.get(S[-2][1], S[-2][1])      # and so is a diphthong's glide
    for a, b in zip(S, S[1:]):
        if a[2] and b[0] and a[2][-1] == b[0][0]: a[2] = a[2][:-1]              # "it's so": said once
    told = [i for i in range(len(S)) if not (i and S[i][1] == S[i - 1][1] and not S[i][0] and not S[i - 1][2])]      # DECtalk reports one vowel held over two notes once
    L = []
    for i, (o, v, c) in enumerate(S):
        room = (T[i + 1] if i + 1 < len(S) else end) - T[i]; m = len(c) + (len(S[i + 1][0]) if i + 1 < len(S) else 0); k = min(CONS, max(CMIN, (room - VMIN) / max(m, 1))); L.append([max(30, room - k * m), k])
    best = None
    for _ in range(PASSES):
        t = [f'_<100,{ns[0][2] - 35}>'] + [f'{p}<{CONS},{ns[0][2] - 35}>' for p in S[0][0]]      # the silence has the pitch, or DECtalk scoops up into the first note
        for i, (o, v, c) in enumerate(S):
            tone = ns[i][2] - 35; d = max(26, round(L[i][0])); nxt = ns[i + 1][2] - 35 if i + 1 < len(S) else tone; e = min(GLIDE, d // 2) if nxt != tone and not c else 0; e = 0 if e and S[i + 1][0] else e
            t.append(f'{v}<{d - e},{tone}>' + (f'{v}<{e},{nxt}>' if e else '')); t += [f'{p}<{round(L[i][1])},{nxt if k == len(c) - 1 and i + 1 < len(S) and not S[i + 1][0] else tone}>' for k, p in enumerate(c)]      # DECtalk slides to a new pitch: set off early, arrive on time
            if i + 1 < len(S): t += [f'{p}<{round(L[i][1])},{ns[i + 1][2] - 35}>' for p in S[i + 1][0]]
        x, heard = dectalk('[:np][:phoneme arpabet speak on][' + ''.join(t) + ']'); vs = [s / SR_D * 1000 for p, s in heard if p in VOW]
        if len(vs) < len(told): sys.exit(f'DECtalk sang {len(vs)} vowels of {len(told)}: {"".join(t)} -> {heard}')
        got = dict(zip(told, vs)); err = []
        for i in range(len(S)): err.append(got[i] - vs[0] - T[i] if i in got else err[-1]); worst = max(map(abs, err))
        if best is None or worst < best[0]: best = (worst, x, vs[0], err)
        if worst < 7: break                                                      # DECtalk's own step is 6.4 ms
        for i in range(len(S) - 1): L[i][0] = max(26, L[i][0] - .9 * (err[i + 1] - err[i]))
    return best[1], best[2] / 1000 + LAT, best[3]


MADE = {}; FILES = []
def piano(ns, sec, total):
    y = np.zeros(total); have = {}; FILES[:] = FILES or glob.glob(SALA + '/**/*v8.wav', recursive=True)
    for f in FILES:
        g = re.match(r'([A-G]#?)(\d)v8', os.path.basename(f))
        if g: have[12 * (int(g[2]) + 1) + 'C C# D D# E F F# G G# A A# B'.split().index(g[1])] = f
    made = MADE
    for q, d, m, *_ in ns:
        if m not in made:
            k = min(have, key=lambda x: abs(x - m)); w, r = sf.read(have[k], frames=48000 * 5); w = w.mean(1); on = np.argmax(np.abs(w) > .02 * np.abs(w).max()); w = w[max(0, on - 48):]; step = 2 ** ((m - k) / 12) * r / SR; made[m] = np.interp(np.arange(0, len(w) - 1, step), np.arange(len(w)), w)
        w = made[m][:int((d * sec + .25) * SR)].copy(); f = min(len(w), int(.25 * SR)); w[-f:] *= np.linspace(1, 0, f) ** 2; s = int((LEAD + q * sec) * SR); w = w[:max(0, total - s)]; y[s:s + len(w)] += w
    return y



def steady(ns, sec, total):
    """notes that sound as long as they are written, for held chords: a piano's die away within a bar or two. The same tone as held() in pick.js"""
    y = np.zeros(total); tone = np.array([1, .55, .35, .18, .08, .04])
    for q, d, m, *_ in ns:
        s = int((LEAD + q * sec) * SR); n = min(int(d * sec * SR), total - s); t = np.arange(max(0, n)) / SR; f = 440 * 2 ** ((m - 69) / 12); w = sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(tone))
        u = min(n // 2, int(.02 * SR)); w[:u] *= np.linspace(0, 1, u); w[n - u:] *= np.linspace(1, 0, u); y[s:s + n] += w
    return y


def main():
    began = time.time(); args = [x for x in sys.argv[1:] if not x.startswith('--')]; opt = dict((x[2:].split('=', 1) + [''])[:2] for x in sys.argv[1:] if x.startswith('--'))
    src = os.path.abspath(args[0]); a, b = map(int, (args[1] + '-' + args[1]).split('-')[:2]); heard = os.path.join(os.path.dirname(src), '_build', 'heard'); work = tempfile.mkdtemp(); piece = os.path.join(work, 'excerpt.musicxml')
    bpm = cut(src, a, b, piece) or 100; sec = 60 / bpm; parts = read(piece); hq, extra, grow, trem = opening(piece, float(opt.get('hold') or 7), sec); xq = extra / sec
    for ns in parts.values():                                                                                              # a held first note: longer, and everything after it later
        for n in ns: n[0], n[1] = (n[0], n[1] + xq) if n[0] < hq else (n[0] + xq, n[1])
    total = int((LEAD + ((b - a + 1) * 4 + xq) * sec + 1.2) * SR); sung = {p: ns for p, ns in parts.items() if any(n[3] for n in ns)}; jobs = []
    for p, ns in sung.items():
        ns[:] = [n for i, n in enumerate(ns) if not (i + 1 < len(ns) and ns[i + 1][0] == n[0])]                        # a divided part: its top line
        while ns and ns[0][3] is None: ns[0][3:] = ['ah', 'single']                                                       # the excerpt starts inside a word
        ph = pronounce(ns); runs = [[ns[0]]]
        for n, m in zip(ns, ns[1:]): (runs[-1].append(m) if m[0] - n[0] - n[1] < 1e-6 else runs.append([m]))
        for i, r in enumerate(runs):
            gap = (runs[i + 1][0][0] - r[-1][0] - r[-1][1]) * sec * 1000 if i + 1 < len(runs) else 1e9; need = CONS * len(ph[id(runs[i + 1][0])][0]) if i + 1 < len(runs) and id(runs[i + 1][0]) in ph else 0; jobs.append((p, r, ph, max(25, need - gap + 25)))
    with ThreadPoolExecutor(8) as ex: done = list(ex.map(lambda j: run(j[1], j[2], sec, j[3]), jobs))
    voice = {p: np.zeros(total) for p in sung}; late = []
    for (p, r, *_), (x, lead, err) in zip(jobs, done):
        y = resample_poly(x, SR // SR_D, 1); s = round((LEAD + r[0][0] * sec - lead) * SR); y = y[max(0, -s):]; s = max(0, s); y = y[:total - s]; voice[p][s:s + len(y)] += y; late += [(abs(e), p, n) for e, n in zip(err, r)]
    at = lambda n: n[0] - xq if n[0] >= hq and xq else n[0]; where = lambda n: f'bar {a + int(at(n) // 4)} beat {at(n) % 4 + 1:.3g}'; bad = []; slurs = []; good = 0
    for p, ns in sung.items():                                                                                              # what is in the sound, not what was asked for
        z = voice[p][::4].copy(); f, t = pw.dio(z, SR / 4, f0_floor=60, f0_ceil=800, frame_period=5.0); f = pw.stonemask(z, f, t, SR // 4); h = pw.harvest(z, SR / 4, f0_floor=60, f0_ceil=800, frame_period=5.0)[0]
        for n, m in zip(ns, ns[1:]):                                                                                        # two notes on one word: when does the pitch really move?
            if m[3] is None and m[2] != n[2] and abs(n[0] + n[1] - m[0]) < 1e-6:
                x = LEAD + m[0] * sec; w = (t > x - .15) & (t < x + .15) & (f > 0); up = np.sign(m[2] - n[2]); c = np.nonzero(up * (12 * np.log2(f[w] / 440) + 69 - (n[2] + m[2]) / 2) > 0)[0]; slurs.append(f'{p} {where(m)}: {name(n[2])} to {name(m[2])} ' + (f'{(t[w][c[0]] - x) * 1000:+.0f} ms' if len(c) else 'does not move'))
        for n in ns:
            s, e = LEAD + n[0] * sec, LEAD + (n[0] + n[1]) * sec; offs = []
            for g in (f, h[:len(f)]):                                                                                       # two trackers: one slips by an octave, the other reads the hiss of an f as a note; wrong = both say so
                k = g[(t > s + .25 * (e - s)) & (t < s + .6 * (e - s))]; k = k[k > 0]
                if len(k) > 2: offs.append(12 * np.log2(np.median(k) / 440) + 69 - n[2])
            off = min(offs, key=abs) if offs else None
            if off is not None and abs(off) < .5: good += 1
            else: bad.append(f'{p} {where(n)}: {name(n[2])} ' + ('not heard' if off is None else f'{off * 100:+.0f} cents'))
    level = lambda y: np.sqrt(np.mean(y[np.abs(y) > 1e-3] ** 2)) if (np.abs(y) > 1e-3).any() else 1; mix = np.zeros((total, 2)); pans = np.linspace(-.45, .45, len(voice)) if len(voice) > 1 else [0]
    swell = np.ones(total); i, j = int(LEAD * SR), int((LEAD + hq * sec + extra) * SR); swell[i:j] = 10 ** (np.linspace(-36, 0, j - i) / 20)
    stems = {}
    for (p, y), pan in zip(voice.items(), pans): y = y * (swell if hq and p in grow else 1); stems[p] = y / level(y); mix += (y / level(y))[:, None] * [np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]
    keys = [n for p, ns in parts.items() if p not in sung for n in ns]
    if keys and 'no-piano' not in opt:
        if hq and trem & set(parts):                                                                                        # a rolled opening note: its pitches in turn, 12 a second
            first = sorted({n[2] for n in keys if n[0] < hq}); step = 1 / 12 / sec; keys = [n for n in keys if n[0] >= hq] + [[k * step, step, first[k % len(first)]] for k in range(int((hq + xq) / step))]
        y = piano(keys, sec, total) * (swell if hq and grow - set(sung) else 1); mix += (y / level(y))[:, None] * .5; stems['piano'] = y / level(y) * .5
    loud = .8 / np.abs(mix).max(); mix *= loud; sf.write(os.path.join(work, 'm.wav'), mix, SR); new = time.strftime('%Y-%m-%d %H%M%S') + f' bars {a}-{b} paul'; tmp = os.path.join(heard, '.' + new); os.makedirs(tmp)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(work, 'm.wav'), '-b:a', '192k', os.path.join(tmp, 'audio.mp3')], check=True); shutil.copy(piece, os.path.join(tmp, 'score.musicxml'))
    for k, y in enumerate(stems.values()): sf.write(os.path.join(tmp, f'stem {k}.flac'), y * loud, SR)                        # for singing along with one part, or the piano only
    json.dump({'score': os.path.basename(src), 'bars': [a, b], 'kind': 'paul', 'bpm': bpm, 'lead_in': LEAD, 'hold': [hq, extra] if extra else None, 'piano': bool(keys) and 'no-piano' not in opt, 'note': opt.get('note', ''), 'stems': list(stems), 'took': round(time.time() - began, 1)}, open(os.path.join(tmp, 'take.json'), 'w'), indent=1)
    if 'stems' in opt: [sf.write(os.path.join(opt['stems'], p + '.wav'), y, SR) for p, y in voice.items()]
    os.rename(tmp, os.path.join(heard, new)); shutil.rmtree(work); w = max(late, key=lambda x: x[0])
    print(f'{time.time() - began:.0f} s; {len(late)} notes: latest or earliest vowel {w[0]:.0f} ms ({w[1]} {where(w[2])}), {good} at the written pitch'); print('\n'.join('  ' + x for x in bad + ['second note of a word, heard in the sound: ' + '; '.join(slurs)] * bool(slurs)))


if __name__ == '__main__': main()
