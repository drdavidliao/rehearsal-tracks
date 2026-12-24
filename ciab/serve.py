"""The player for sing.py's takes: a page to keep open beside the chat, the score with a cursor that follows the singing.

    python3 ciab/serve.py HEARD_FOLDER --port 8806        (.claude/launch.json starts it in the browser pane)

HEARD_FOLDER is a score's _build/heard. The page asks every 2 s for new takes. /score draws a take with Verovio at the page's
width; /timemap gives each note's beat. A take with "pick" in
take.json can be picked into (pick.js, pick.py, pick_sing.py): POST /pick, from the page or, for Claude, with curl and "who": "Claude". Bars selected on the page are written to HEARD_FOLDER/pointing.json, so "these bars"
said in the chat can be looked up. Record (rec.js, on
the player and the board) saves the Mac's microphone to demos/ beside HEARD_FOLDER, with a .json of the cards and bars clicked meanwhile.
Sing along (along.js, along.py) plays a take and records at once; the tries go to demos/ too, named "... try".
"""
import argparse, array, html, json, math, os, plistlib, re, subprocess, tempfile, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
os.environ.setdefault('DYLD_FALLBACK_LIBRARY_PATH', '/opt/homebrew/lib')
import xml.etree.ElementTree as ET
import verovio
import along, pick
HERE = os.path.dirname(os.path.abspath(__file__)); LOCK = threading.Lock(); CACHE = {}
FONTS = verovio.toolkit().getResourcePath()


def staves(take):
    f = next(x for x in (os.path.join(take, 'show.musicxml'), os.path.join(take, 'score.musicxml')) if os.path.exists(x)); k = ('staves', f, os.path.getmtime(f))
    if k not in CACHE: r = ET.parse(f).getroot(); CACHE[k] = sum(int(p.findtext('.//staves') or 1) for p in r.findall('part'))
    return CACHE[k]


def takes(root):
    out = []
    for d in sorted(os.listdir(root), reverse=True):
        f = os.path.join(root, d, 'take.json')
        if not d.startswith('.') and os.path.exists(f): out.append({'id': d, **{k: v for k, v in json.load(open(f)).items() if k != 'timing'}, 'staves': staves(os.path.join(root, d))})
    return out


def status(root):
    try: s = json.load(open(os.path.join(root, 'status.json')))
    except (OSError, ValueError): return {}
    if s.get('pid'):
        try: os.kill(s['pid'], 0)
        except OSError: return {'failed': 'it stopped before finishing', 'bars': s['bars']}
    return s


def labelled(path):
    """the score with a short name for every part (printed at the start of each line after the first)"""
    r = ET.parse(path).getroot(); had = set()
    for s in r.iter('score-part'):
        n = (s.findtext('part-name') or '').strip(); a = s.find('part-abbreviation')
        if a is None: a = ET.Element('part-abbreviation'); s.insert(list(s).index(s.find('part-name')) + 1, a)
        if not (a.text or '').strip():
            w = n.split(); short = n if len(n) <= 9 else ' '.join(x if x.isdigit() or len(x) < 4 else x[:4] + '.' for x in w[:2]); a.text = short if short not in had else n
        had.add(a.text)
        for x in (a, s.find('part-name')):
            if len(x.text or '') > 14 and ', ' in x.text: x.text = x.text.split(', ')[0] + ','           # its other line: second()
    return ET.tostring(r, encoding='unicode')


def parts(path):
    r = ET.parse(path).getroot(); n = {s.get('id'): s.findtext('part-name') or '' for s in r.iter('score-part')}
    return [{'name': n[p.get('id')], 'staves': int(p.findtext('.//staves') or 1)} for p in r.findall('part')]


def second(svg, path):
    """names like "Thirds up, rounded" get their last words on a line below (Verovio draws a name on one line)"""
    names = {(x.text or '').split(', ')[0] + ',': x.text.split(', ', 1)[1] for s in ET.parse(path).getroot().iter('score-part') for x in (s.find('part-name'), s.find('part-abbreviation')) if x is not None and len(x.text or '') > 14 and ', ' in x.text}
    for a, b in names.items():
        svg = re.sub(r'(<text x="(\d+)" y=")(\d+)("(?:(?!</text>).)*?font-size=")(\d+)(px">)' + re.escape(html.escape(a)) + r'(</tspan>\s*</tspan>)', lambda m: f'{m[1]}{int(m[3]) - int(m[5]) // 2}{m[4]}{m[5]}{m[6]}{html.escape(a)}{m[7]}<tspan x="{m[2]}" dy="{int(int(m[5]) * 1.05)}" font-size="{m[5]}px">{html.escape(b)}</tspan>', svg, flags=re.S)
    return svg


def drawn(path, width, scale=40, spread=12):
    key = (path, width, scale, os.path.getmtime(path), spread)
    if key not in CACHE:
        with LOCK:
            tk = verovio.toolkit()
            tk.setResourcePath(FONTS)                       # kept per thread by Verovio: a worker thread starts with none
            tk.setOptions({'pageWidth': int(width * 100 / scale), 'pageHeight': 60000, 'scale': scale, 'adjustPageHeight': True, 'breaks': 'auto', 'header': 'none',
                           'footer': 'none', 'pageMarginLeft': 30 if spread == 12 else 115, 'pageMarginRight': 30, 'pageMarginTop': 40, 'pageMarginBottom': 40, 'spacingSystem': 10,
                           'mnumInterval': 1, 'octaveAlternativeSymbols': True, 'svgAdditionalAttribute': ['measure@n'], 'svgViewBox': True, 'xmlIdSeed': 7, 'condense': 'none', 'spacingStaff': spread, 'spacingBracketGroup': 11})
            if not tk.loadData(labelled(path)): raise ValueError('Verovio could not read the score')
            old = [k for k in CACHE if k[0] == path]; [CACHE.pop(k) for k in old[:-2]]                      # a page is 4 MB
            CACHE[key] = {'svg': ''.join(second(tk.renderToSVG(i + 1), path) for i in range(tk.getPageCount())), 'map': tk.renderToTimemap({'includeMeasures': True}), 'pages': tk.getPageCount()}
            if spread == 12:                                    # what ugly.js needs, where pick.py does not already say it
                CACHE[key]['notes'] = {'pitch': {i: tk.getMIDIValuesForElement(i)['pitch'] for e in CACHE[key]['map'] for i in e.get('on', [])}, 'parts': parts(path)}
    return CACHE[key]


def mixed(take, names):
    """these parts of a take together, as a .wav, placed. On a study score the pianos and held chords are lifted (dB), so that whatever is on is plainly heard, with any of the others: check_audible.py"""
    t = json.load(open(os.path.join(take, 'take.json'))); c = t.get('pick') or {}; st = c.get('stems', {}); lift = {**{st.get(p): 4.5 for p in c.get('pianos', [])}, st.get(c.get('palette')): 3, 'P': 4.5} if c else {}; names = names or [s for s in t['stems'] if s not in t.get('off', [])]; g = lambda s: 10 ** (lift.get(s, 0) / 20); voices = [s for s in t['stems'] if s != 'piano' and s not in t.get('off', [])]; graph = []; files = []
    for s, f, p in ((x, x, w) for x, w in (('I', -.35), ('II', .35), ('P', None))) if t.get('pick') else ():                                       # the arrangement's own parts
        x = DESK.sound()
        if s not in names or not x: continue
        l, r = (math.cos((p + 1) * math.pi / 4), math.sin((p + 1) * math.pi / 4)) if p is not None else (g(s), g(s))
        graph.append(f'[{len(files) // 2}:a]pan=stereo|c0={l:.4f}*c0|c1={r:.4f}*c0[x{len(files) // 2}]'); files += ['-i', os.path.join(DESK.dir(), 'sound', f"{x['version']}-{x['stage']} {f}.flac")]
    for k, s in enumerate(t['stems']):
        if s not in names: continue
        p = -.45 + .9 * voices.index(s) / (len(voices) - 1) if s in voices and len(voices) > 1 else None if s not in voices else 0; l, r = (math.cos((p + 1) * math.pi / 4), math.sin((p + 1) * math.pi / 4)) if p is not None else (1, 1); l *= g(s); r *= g(s)
        graph.append(f'[{len(files) // 2}:a]pan=stereo|c0={l:.4f}*c0|c1={r:.4f}*c0[x{len(files) // 2}]'); files += ['-i', os.path.join(take, f'stem {k}.flac')]
    n = len(graph)
    if not n: raise ValueError('no such part')
    q = subprocess.run(['ffmpeg', '-v', 'error', *files, '-filter_complex', ';'.join(graph) + ';' + ''.join(f'[x{i}]' for i in range(n)) + f'amix=inputs={n}:normalize=0,alimiter=limit=0.97:level=0:latency=1', '-f', 'wav', '-bitexact', '-'], capture_output=True)
    if q.returncode: raise RuntimeError(q.stderr.decode()[-200:])
    b = bytearray(q.stdout); i = b.index(b'data'); b[4:8] = (len(b) - 8).to_bytes(4, 'little'); b[i + 4:i + 8] = (len(b) - i - 8).to_bytes(4, 'little'); return bytes(b)          # ffmpeg cannot go back to write the lengths into a pipe


class Desk:
    """the picks (pick.py) of the takes that show a study score, and the worker that makes them sound (pick_sing.py)"""
    def __init__(self): self.lock = threading.RLock(); self.saved = []; self.key = self.picks = self.proc = None; self.log = None
    def dir(self): return os.path.join(os.path.dirname(ROOT), 'picks')

    def open(self, take):
        conf = json.load(open(os.path.join(take, 'take.json'))).get('pick'); f = os.path.join(take, 'show.musicxml')
        if not conf: return None
        with self.lock:
            k = (take, os.path.getmtime(f), os.path.getmtime(os.path.join(take, 'take.json')))
            if k != self.key:
                self.picks = pick.Picks(self.dir(), pick.Study(f, conf)); self.key = k
                if self.proc: self.proc.terminate()
                self.proc = None
            if not self.proc or self.proc.poll() is not None: self.proc = subprocess.Popen(['python3', os.path.join(HERE, 'pick_sing.py'), take, self.dir()], stdout=open(os.path.join(self.dir(), 'sound.log'), 'w'), stderr=subprocess.STDOUT)
            return self.picks

    def score(self, take, width, scale):
        p = self.open(take)
        if not p: return None
        with p.lock: return {**drawn(os.path.join(self.dir(), 'shown.musicxml'), width, scale, 29), 'picks': p.view()}

    def sound(self):
        try: x = json.load(open(os.path.join(self.dir(), 'sound.json')))
        except (OSError, ValueError): return None
        return x


class Mic:
    """Record, through the Mac's own microphone, because Claude's browser pane gives a page none. mic.swift, built once as a small app,
    writes the sound to disk as it comes (a .pcm, made a .flac at Stop, or at the next start if the server died)."""
    APP = os.path.expanduser('~/Library/Caches/ciab-mic/Arranging Mic.app'); MODE = os.environ.get('CIAB_MIC', ''); ENDS = ('.info', '.stop', '.done', '.cut', '.spec', '.wav', '.all'); DEVICE = os.environ.get('CIAB_DEVICE', '')

    def __init__(self, folder):
        self.folder = folder; self.lock = threading.RLock(); self.th = None; self.saved = None; self.error = ''; self.device = ''; self.seconds = self.level = self.heard = 0; self.sing = self.tried = None; self.info = {}
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:                              # left by a server that died
            s = os.path.join(folder, f[:-4])
            if f.endswith('.pcm') and os.path.exists(s + '.spec') and 'skew' in (json.load(open(s + '.info')) if os.path.exists(s + '.info') else {}): self.keep_try(f[:-4], json.load(open(s + '.spec')), json.load(open(s + '.info')))
            elif f.endswith('.pcm'): self.keep(f[:-4], [])

    def build(self):
        src = os.path.join(HERE, 'mic.swift'); exe = os.path.join(self.APP, 'Contents/MacOS/mic')
        if os.path.exists(exe) and os.path.getmtime(exe) > os.path.getmtime(src): return
        os.makedirs(os.path.dirname(exe), exist_ok=True)
        plistlib.dump({'CFBundleIdentifier': 'local.ciab.mic', 'CFBundleName': 'Arranging Mic', 'CFBundleExecutable': 'mic', 'CFBundlePackageType': 'APPL', 'LSUIElement': True,
                       'NSMicrophoneUsageDescription': 'Records you when you press Record in the arranging player. It stays on this Mac.'}, open(os.path.join(self.APP, 'Contents/Info.plist'), 'wb'))
        for c in (['swiftc', '-O', src, '-o', exe], ['codesign', '-f', '-s', '-', self.APP]):
            q = subprocess.run(c, capture_output=True, text=True)
            if q.returncode: raise RuntimeError(q.stderr.strip()[-300:])

    def start(self, sing=None):
        with self.lock:
            if self.on(): return
            self.sing = sing; self.info = {}; self.tried = None
            os.makedirs(self.folder, exist_ok=True); self.name = time.strftime('%Y-%m-%d %H%M%S') + (' try' if sing else ''); self.seconds = self.level = self.heard = 0; self.device = ''
            self.notes = []; self.error = ''; self.saved = None; self.th = threading.Thread(target=self.run, args=(os.path.join(self.folder, self.name),), daemon=True); self.th.start()

    def on(self): return bool(self.th and self.th.is_alive())

    def run(self, stem):
        try:
            self.build(); sing = self.sing; more = [self.MODE]
            if sing: along.save(stem + '.wav', along.compose(os.path.join(ROOT, sing['take']), sing)); json.dump(sing, open(stem + '.spec', 'w')); more = ['sing', stem + '.wav', self.DEVICE]
            subprocess.run(['open', '-g', '-n', self.APP, '--args', stem, str(os.getpid()), *more], check=True, capture_output=True)
            while not any(os.path.exists(stem + x) for x in ('.info', '.stop', '.done')): time.sleep(.05)
            info = json.load(open(stem + '.info')) if os.path.exists(stem + '.info') else {}; self.info = info; self.error = info.get('error', ''); rate = info.get('rate', 48000); self.device = info.get('device', '')
            n = 0; last = time.time()
            if info and not self.error:
                with open(stem + '.pcm', 'rb') as h:
                    while True:
                        over = os.path.exists(stem + '.done'); b = h.read()
                        if b:
                            a = array.array('h', b[:len(b) // 2 * 2]); n += len(a); self.seconds = n / rate; self.level = max(map(abs, a), default=0) / 32768; last = time.time()
                            if self.level > .0005: self.heard = self.seconds
                        elif over: break
                        elif time.time() - last > 5: self.error = 'The microphone stopped sending. What came before is saved.'; open(stem + '.stop', 'w').close(); break
                        time.sleep(.05)
            cut = os.path.exists(stem + '.cut')
            if n and sing and 'skew' in info: self.keep_try(self.name, sing, info, 'The microphone or headphones were unplugged or changed. ' if cut else '')
            elif n and not sing: self.keep(self.name, self.notes, rate)
        except Exception as e: self.error = f'Recording failed: {e}'[:300]
        if self.sing and not self.tried: self.tried = {'id': self.sing['id'], 'name': None, 'why': self.error or 'Stopped before it began, so nothing was kept.'}
        if self.sing: self.error = ''
        time.sleep(.2)
        for x in self.ENDS + (() if self.seconds else ('.pcm',)):
            if os.path.exists(stem + x): os.remove(stem + x)

    def keep(self, name, notes, rate=None):
        stem = os.path.join(self.folder, name); pcm, out = stem + '.pcm', stem + '.flac'
        if rate is None: rate = json.load(open(stem + '.info')).get('rate', 48000) if os.path.exists(stem + '.info') else 48000
        secs = round(os.path.getsize(pcm) / 2 / rate, 1)
        q = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(int(rate)), '-ac', '1', '-i', pcm, out], capture_output=True)
        if q.returncode or not os.path.exists(out): self.error = f'Not finished: the raw sound is safe in {pcm}'; return
        json.dump({'seconds': secs, 'device': self.device, 'notes': notes}, open(stem + '.json', 'w'), indent=1, ensure_ascii=False); self.saved = {'name': name, 'seconds': secs}
        for x in ('.pcm', *self.ENDS):
            if os.path.exists(stem + x): os.remove(stem + x)

    def keep_try(self, name, p, info, why=''):
        stem = os.path.join(self.folder, name); facts, no = along.finish(stem, p, info)
        if facts: json.dump(facts, open(stem + '.json', 'w'), indent=1, ensure_ascii=False)
        self.tried = {'id': p['id'], 'name': name if facts else None, 'why': why + no}
        for x in ('.pcm', *self.ENDS):
            if os.path.exists(stem + x): os.remove(stem + x)

    def tries(self, take):
        out = []
        for f in sorted(os.listdir(self.folder)) if os.path.isdir(self.folder) else []:
            if f.endswith(' try.json'):
                j = json.load(open(os.path.join(self.folder, f)))
                if j['take'] == take: out.append({'name': f[:-5], **j})
        return out

    def stop(self):
        if self.on(): open(os.path.join(self.folder, self.name + '.stop'), 'w').close(); self.th.join(30)

    def note(self, n):
        if self.on() and self.seconds and n: self.notes.append({'t': round(self.seconds, 1), **{k: n[k] for k in ('card', 'bars', 'take', 'at', 'playing') if k in n}})

    def state(self):
        on = self.on(); return {'on': on, 'waiting': on and not self.seconds, 'seconds': self.seconds if on else 0, 'level': self.level if on else 0, 'device': self.device,
                                'silent': on and self.seconds - self.heard > 3, 'saved': self.saved, 'error': self.error,
                                'sing': {'id': self.sing['id'], 'start': self.info.get('start'), 'heard': self.heard > 0, 'output': self.info.get('output', '')} if on and self.sing else None, 'tried': self.tried}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, body, kind='application/json', code=200):
        if not isinstance(body, bytes): body = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(body)

    def take(self, q):
        t = q.get('take', [''])[0]
        if t not in {x['id'] for x in takes(ROOT)}: raise KeyError(t)
        return os.path.join(ROOT, t)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        try:
            if u.path == '/': self.send(open(os.path.join(HERE, 'player.html'), encoding='utf-8').read(), 'text/html; charset=utf-8')
            elif u.path == '/board': self.send(open(os.path.join(ROOT, 'board.html'), encoding='utf-8').read(), 'text/html; charset=utf-8')   # the song's own overview page, if it has one
            elif u.path == '/rec.js': self.send(open(os.path.join(HERE, 'rec.js'), encoding='utf-8').read(), 'text/javascript; charset=utf-8')
            elif u.path == '/rec': self.send(MIC.state())
            elif u.path == '/rec/last' and MIC.saved: self.send(open(os.path.join(MIC.folder, MIC.saved['name'] + '.flac'), 'rb').read(), 'audio/flac')
            elif u.path == '/along.js': self.send(open(os.path.join(HERE, 'along.js'), encoding='utf-8').read(), 'text/javascript; charset=utf-8')
            elif u.path == '/pick.js': self.send(open(os.path.join(HERE, 'pick.js'), encoding='utf-8').read(), 'text/javascript; charset=utf-8')
            elif u.path == '/ugly.js': self.send(open(os.path.join(HERE, 'ugly.js'), encoding='utf-8').read(), 'text/javascript; charset=utf-8')
            elif u.path == '/picks/sound': self.send({'version': DESK.picks.st['version'] if DESK.picks else 0, 'sound': DESK.sound()})
            elif u.path == '/picks/before': p = DESK.open(self.take(q)); self.send([{k: v for k, v in x.items() if k != 'v'} for x in p.versions(q['to'], int(q['a'][0]), int(q['b'][0]))])
            elif u.path == '/picks/key':
                f = os.path.join(DESK.dir(), 'keys', f"{int(q['m'][0])}.flac"); self.send(open(f, 'rb').read(), 'audio/flac') if os.path.exists(f) else self.send({'error': 'not made yet'}, code=404)
            elif u.path == '/tries': self.send(MIC.tries(q['take'][0]))
            elif u.path in ('/try/voice', '/try/backing'):
                j = next(x for t in takes(ROOT) for x in MIC.tries(t['id']) if x['name'] == q['name'][0])
                if u.path == '/try/voice': self.send(open(os.path.join(MIC.folder, j['name'] + '.flac'), 'rb').read(), 'audio/flac')
                else:
                    with tempfile.TemporaryDirectory() as w: f = os.path.join(w, 'b.flac'); along.save(f, along.compose(os.path.join(ROOT, j['take']), j)[:round(j['seconds'] * along.SR)]); self.send(open(f, 'rb').read(), 'audio/flac')
            elif u.path == '/state': self.send({'takes': takes(ROOT), 'status': status(ROOT), 'board': os.path.exists(os.path.join(ROOT, 'board.html')), 'picks': DESK.picks.st['version'] if DESK.picks else 0})
            elif u.path == '/audio' and 'part' in q: self.send(mixed(self.take(q), q['part']), 'audio/wav')
            elif u.path == '/audio' and json.load(open(os.path.join(self.take(q), 'take.json'))).get('pick'): self.send(mixed(self.take(q), None), 'audio/wav')
            elif u.path == '/audio': self.send(open(os.path.join(self.take(q), 'audio.mp3'), 'rb').read(), 'audio/mpeg')
            elif u.path == '/score': f = self.take(q); show = os.path.join(f, 'show.musicxml'); w, z = max(300, min(2400, int(q['width'][0]))), max(18, min(60, int(q.get('scale', ['40'])[0]))); self.send(DESK.score(f, w, z) or drawn(show if os.path.exists(show) else os.path.join(f, 'score.musicxml'), w, z))
            else: self.send({'error': 'not found'}, code=404)
        except BrokenPipeError: pass
        except Exception as e: self.send({'error': f'{type(e).__name__}: {e}'}, code=500)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        mine = (f'http://localhost:{PORT}', f'http://127.0.0.1:{PORT}'); who = self.headers.get('Origin')
        if u.path not in ('/pointing', '/rec', '/pick') or who not in (mine if u.path == '/rec' else (None, *mine)): return self.send({'error': 'no'}, code=403)
        d = json.loads(self.rfile.read(min(200000 if u.path == '/pick' else 2000, int(self.headers.get('Content-Length') or 0))))
        if u.path == '/pick':                                                                              # {take, op, ...}: pick.py says what each takes
            try:
                take = self.take({'take': [d.get('take')]}); p = DESK.open(take)
                if d.get('op') == 'export':                                                                # a dated copy of both scores, beside HEARD_FOLDER
                    with p.lock: DESK.saved = p.export(json.load(open(os.path.join(take, 'take.json'))).get('score', 'Arrangement').split(' (')[0].replace('/', '-'), os.path.join(os.path.dirname(ROOT), 'saved'))
                    return self.send({'saved': [os.path.basename(f) for f in DESK.saved]})
                if d.get('op') == 'reveal': subprocess.run(['open', '-R', *DESK.saved], check=True) if DESK.saved else None; return self.send({})
                return self.send({'note': p.change(d), 'version': p.st['version'], 'id': p.st['hist'][-1]['id'] if p.st['hist'] else None})
            except pick.No as e: return self.send({'no': str(e)})
            except Exception as e: return self.send({'error': f'{type(e).__name__}: {e}'}, code=500)
        if u.path == '/rec':
            if d.get('do') == 'sing':
                p = d['spec']; self.take({'take': [p.get('take')]}); p = {**{k: float(p[k]) for k in ('speed', 'beat', 'a', 's', 'z')}, 'clicks': int(p['clicks']), 'per': int(p['per']), 'take': p['take'], 'hear': str(p['hear']), 'id': str(p['id']), 'bars': p['bars']}
                if not (.4 < p['speed'] <= 1 and 0 <= p['clicks'] <= 24 and 0 <= p['a'] <= p['s'] < p['z']): return self.send({'error': 'no'}, code=400)
                MIC.start(p)
            elif d.get('do') in ('start', 'stop'): {'start': MIC.start, 'stop': MIC.stop}[d['do']]()
            else: MIC.note(d.get('note'))
            return self.send(MIC.state())
        json.dump({'take': str(d.get('take')), 'bars': d.get('bars'), 'try': d.get('try')}, open(os.path.join(ROOT, 'pointing.json'), 'w')); self.send({'ok': True})


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('folder'); a.add_argument('--port', type=int, default=8806); a = a.parse_args()
    ROOT, PORT = os.path.abspath(a.folder), a.port; os.makedirs(ROOT, exist_ok=True); MIC = Mic(os.path.join(os.path.dirname(ROOT), 'demos'))
    DESK = Desk()
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
