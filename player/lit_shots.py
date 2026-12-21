#!/usr/bin/env python3
"""Pictures of the lit score at a size and some moments, through lit_demo.py, with what the page says about its own layout.

    python3 player/lit_shots.py --songs list.txt --out DIR [--song 3,7] [--at .2,.5] [--size 1280x720] [--heard 0] [--words 0] [--light]

Prints for every song: lines, notes that are on no line (lost), bars to a line, the staff's height on screen, and where things don't fit. --at is in parts of the song."""
import argparse, base64, json, os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--songs', required=True); ap.add_argument('--out', required=True); ap.add_argument('--song'); ap.add_argument('--at', default='.3')
ap.add_argument('--size', default='1280x720'); ap.add_argument('--heard'); ap.add_argument('--words', default='1'); ap.add_argument('--light', action='store_true'); ap.add_argument('--port', type=int, default=8768); ap.add_argument('--extra', default='')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
names = [s.strip().rstrip('/') for s in open(a.songs) if s.strip()]; W, H = map(int, a.size.split('x'))
srv = subprocess.Popen([sys.executable, HERE + '/lit_demo.py', '--songs', a.songs, '--port', str(a.port)]); time.sleep(1)
REPORT = '''() => { const L = Lit, n = L.lines.map(l => l.bars.length); const h = L.lines.map(l => Math.round(L.song.staff * l.k)); return { staff: Math.min(...h) + '-' + Math.max(...h), small: h.filter(x => x < 32).length, ways: [...new Set(L.sheets.map(s => s.how + s.length))].join(),
  turn: (() => { const d = L.sheets.map(s => s[s.length - 1].e - s[0].t).sort((a, b) => a - b); return d[d.length >> 1].toFixed(1) + 's, ' + L.sheets.length + ' sheets'; })(), squeeze: [...new Set(L.sheets.map(s => s.hx || 1))].join(), next: (() => { const c = L.sheets.filter(s => s.court).map(s => Math.round(L.song.staff * s.court.k)); return Math.min(...c) + '-' + Math.max(...c); })(),
  high: Math.max(...L.sheets.map(L.tall)) <= L.room + 2,
  lines: L.lines.length, bars: L.song.bars.length, per: Math.min(...n) + '-' + Math.max(...n), over: L.lines.filter(l => (l.w + L.lead) * l.k * (l.hx || 1) > L.W - L.side + 1).length,
  lost: (() => { const on = new Set(); for (const l of L.lines) { const r = build(l, l.k); r.el.remove(); r.lights.forEach(x => on.add(x.v + '/' + x.on + '/' + x.off)); } const h = new Set(L.heard);
    return L.song.lights.filter(l => h.has(l[0]) && !on.has(l[0] + '/' + l[4] + '/' + l[5])).length + '/' + L.song.lights.length; })(),
  same: JSON.stringify(L.lines.flatMap(l => l.bars.map(b => b.n))) === JSON.stringify(L.song.bars.map(b => b.n)) } }'''


class Page:
    """a headless Chrome with a profile of its own, spoken to over a pipe"""
    def __init__(self, w, h):
        self.dir = tempfile.mkdtemp(); r3, w3 = os.pipe(); r4, w4 = os.pipe()
        sh = f'exec 3<&{r3} 4>&{w4}; exec "$0" "$@"'
        self.p = subprocess.Popen(['bash', '-c', sh, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--headless=new', '--remote-debugging-pipe', '--mute-audio', '--no-first-run',
                                   f'--user-data-dir={self.dir}', f'--window-size={w},{h}', 'about:blank'], pass_fds=(r3, w4), stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        os.close(r3); os.close(w4); self.out, self.inp, self.n, self.buf, self.errs, self.s = w3, r4, 0, b'', [], None
        t = [x for x in self('Target.getTargets')['targetInfos'] if x['type'] == 'page'][0]
        self.s = self('Target.attachToTarget', targetId=t['targetId'], flatten=True)['sessionId']
        self('Runtime.enable'); self('Page.enable'); self('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=False)
    def __call__(self, m, **k):
        self.n += 1; d = dict(id=self.n, method=m, params=k); d.update(dict(sessionId=self.s) if self.s else {}); os.write(self.out, json.dumps(d).encode() + b'\0')
        while True:
            while b'\0' not in self.buf: self.buf += os.read(self.inp, 1 << 20)
            x, self.buf = self.buf.split(b'\0', 1); x = json.loads(x)
            if x.get('method') == 'Runtime.exceptionThrown': self.errs.append(x['params']['exceptionDetails'].get('exception', {}).get('description', str(x))[:400])
            if x.get('method') == 'Runtime.consoleAPICalled' and x['params']['type'] == 'error': self.errs.append(str([v.get('description', v.get('value')) for v in x['params']['args']])[:500])
            if x.get('id') == self.n:
                if 'error' in x: raise RuntimeError(x['error'])
                return x['result']
    def js(self, e): return self('Runtime.evaluate', expression=e, returnByValue=True, awaitPromise=True)['result'].get('value')
    def go(self, u): self('Page.navigate', url=u); time.sleep(.3)
    def until(self, e, secs=160):
        end = time.time() + secs
        while not self.js(f'!!({e})'):
            if time.time() > end: raise RuntimeError(f'never: {e} {self.errs[:2]} ' + str(self.js('location.href + document.title + (typeof Lit) + (typeof Lit !== "undefined" ? JSON.stringify([Lit.on, Lit.id, !!Lit.song, Lit.want, Lit.shown, Lit.pages.size, Lit.rows.size]) : document.body.innerText.slice(0,200))')))
            time.sleep(.05)
    def shot(self, f): open(f, 'wb').write(base64.b64decode(self('Page.captureScreenshot', format='png')['data']))
    def close(self): self.p.kill(); self.p.wait(); shutil.rmtree(self.dir, ignore_errors=True)


UP = "typeof Lit !== 'undefined' && Lit.shown && Lit.rows.size"
pg = Page(W, H)
try:
    for i in ([int(x) for x in a.song.split(',')] if a.song else range(1, len(names) + 1)):
        u = f'http://localhost:{a.port}/?style=broadcast&song={i}&words={a.words}&dark={0 if a.light else 1}' + (f'&heard={a.heard}' if a.heard else '') + a.extra
        t0 = time.time(); pg.go(u + '&t=0'); pg.until(UP); took = time.time() - t0; end = pg.js('Lit.song.bars[Lit.song.bars.length - 1].e')
        print(i, names[i - 1].split('/')[-1][:30], f'{took:.1f}s', json.dumps(pg.js(f'({REPORT})()')), flush=True)
        for f in a.at.split(','):
            pg.js(f"fetch('{u}&t={float(f) * end}').then(r => r.text()).then(() => 1)"); pg.until("[...Lit.rows.values()].every(r => r.drawn) && Lit.pages.size"); pg.js("Promise.all([...Lit.pages.values()]).then(() => 1)"); time.sleep(1)
            pg.js("document.documentElement.style.background = 'linear-gradient(120deg,#6a7f8e,#c9b79a 45%,#54493f)'"); pg.shot(f'{a.out}/{i:02d}-{f}.png')
    if pg.errs: print('ERRORS', len(pg.errs), pg.errs[:3])
finally: pg.close(); srv.terminate()
