"""Checks ugly.js (the rough-spot squiggles) in a tab of its own, muted, against a second working-out of every chord from the MusicXML.
    python3 ciab/check_ugly.py http://localhost:8807 [TAKE_ID]        (a test server, not the one in use: it presses the page's buttons)
Drives headless Chrome over its debugging port; needs numpy. --plant: spoils three things; the first three checks must say BAD."""
import json, sys, time, subprocess, tempfile, urllib.request, urllib.parse, itertools, socket, os, base64, struct
import numpy as np
URL = sys.argv[1]; TAKE = next((a for a in sys.argv[2:] if a[0] != '-'), None); PLANT = '--plant' in sys.argv
def curve(a, b):                                                             # Sethares, all 8 x 8 harmonics at once
    n = np.arange(1, 9); f, g = np.meshgrid(n * 440 * 2 ** ((a - 69) / 12), n * 440 * 2 ** ((b - 69) / 12)); x, y = np.meshgrid(1 / n, 1 / n); s = .24 / (.0207 * np.minimum(f, g) + 18.96); d = abs(f - g)
    return float((np.minimum(x, y) * (np.exp(-3.51 * s * d) - np.exp(-5.75 * s * d))).sum())
class WS:                                                                    # just enough of a WebSocket for Chrome's debugging port
    def __init__(self, url):
        u = urllib.parse.urlparse(url); self.s = socket.create_connection((u.hostname, u.port), 120); self.s.sendall(f'GET {u.path} HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode()); self.f = self.s.makefile('rb')
        while self.f.readline() not in (b'\r\n', b''): pass
    def send(self, t):
        b = t.encode(); k = os.urandom(4); n = len(b); self.s.sendall(b'\x81' + (bytes([128 | n]) if n < 126 else b'\xfe' + struct.pack('>H', n) if n < 65536 else b'\xff' + struct.pack('>Q', n)) + k + bytes(c ^ k[i % 4] for i, c in enumerate(b)))
    def recv(self):
        out = b''
        while True:
            h = self.f.read(2); n = h[1] & 127; n = struct.unpack('>H', self.f.read(2))[0] if n == 126 else struct.unpack('>Q', self.f.read(8))[0] if n == 127 else n; b = self.f.read(n)
            if h[0] & 15 in (0, 1): out += b
            if h[0] & 128 and h[0] & 15 in (0, 1): return out.decode()
C = {}
def rough(ns): return sum(C.setdefault((a, b), curve(a, b) / curve(57, 61)) for a, b in itertools.combinations(sorted(set(ns)), 2))
def extra(ns): return rough(ns) - rough([n + 60 - min(ns) for n in ns])
d = tempfile.mkdtemp(); q = socket.socket(); q.bind(('127.0.0.1', 0)); PORT = q.getsockname()[1]; q.close(); p = subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--headless=new', '--mute-audio', '--autoplay-policy=no-user-gesture-required', f'--remote-debugging-port={PORT}', '--remote-allow-origins=*', f'--user-data-dir={d}', '--window-size=1100,900', URL], stderr=subprocess.DEVNULL)
bad = []; ok = lambda c, t: (print('ok  ' if c else 'BAD ', t), bad.append(t) if not c else None)
try:
    for _ in range(50):
        try: w = next(x for x in json.load(urllib.request.urlopen(f'http://localhost:{PORT}/json')) if x['type'] == 'page' and x['url'].startswith(URL)); time.sleep(1.5); break
        except Exception: time.sleep(.2)
    ws = WS(w['webSocketDebuggerUrl']); k = [0]
    def call(m, **a):
        k[0] += 1; ws.send(json.dumps({'id': k[0], 'method': m, 'params': a}))
        while True:
            r = json.loads(ws.recv())
            if r.get('id') == k[0]:
                if 'error' in r: raise RuntimeError(r['error'])
                return r['result']
    def js(t):
        r = call('Runtime.evaluate', expression=f'(async()=>{{{t}}})()', awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in r: raise RuntimeError(r['exceptionDetails']['exception'].get('description'))
        return r['result'].get('value')
    WAIT = 'const w=t=>new Promise(r=>setTimeout(r,t));for(let i=0;i<150&&!(window.ugly&&cols.length&&document.querySelector("#svg g.system"));i++)await w(200);await w(1500);'
    js(WAIT + 'window.errs=[];addEventListener("error",e=>errs.push(e.message));addEventListener("unhandledrejection",e=>errs.push(String(e.reason)));')
    if TAKE: js(WAIT + f'await open(takes.find(t=>t.id==={json.dumps(TAKE)}));await w(500)')
    page = js('return {study:!!picker.state(),spots:ugly.spots().map(s=>({ns:s.ns,a:s.a,b:s.b,c:s.c,k:s.g.k,st:s.g.st.map(x=>x.i)})),take:cur.id}')
    r = json.load(urllib.request.urlopen(f"{URL}/score?take={urllib.parse.quote(page['take'])}&width=1000&scale=22"))
    # the same chords again: by asking of every moment which notes are sounding
    if page['study']: notes = [(i, n[1], e[0] / 24, (e[0] + e[1]) / 24) for i, s in enumerate(r['picks']['staves']) for e in s['ev'] if isinstance(e[3], list) for n in e[3]]
    else:
        on, off = ({i: e['qstamp'] for e in r['map'] for i in e.get(x, [])} for x in ('on', 'off')); st = js('const o={};document.querySelectorAll("#svg g.measure").forEach(m=>[...m.querySelectorAll(":scope > g.staff")].forEach((s,k)=>s.querySelectorAll("g.note").forEach(n=>o[n.id]=k)));return o')
        notes = [(st[i], m, on[i], off[i]) for i, m in r['notes']['pitch'].items() if i in off]
    if PLANT:                                                               # one note wrong, one chord's spot lost, every squiggle 60 px off
        s = page['spots'][0]; j = next(j for j, n in enumerate(notes) if n[0] in s['st'] and n[2] <= s['a'] < n[3]); notes[j] = (notes[j][0], notes[j][1] - 13, *notes[j][2:]); page['spots'].remove(max(page['spots'], key=lambda s: s['c'])); js("document.getElementById('ugly').style.top='60px'")
    wrong = 0; seen = 0
    for s in page['spots']:
        t = (s['a'] + s['b']) / 2; ns = sorted({m for i, m, a, b in notes if i in s['st'] and a <= t < b}); seen += 1; wrong += ns != s['ns'] or abs(extra(ns) - s['c']) > 1e-6
    ok(seen and not wrong, f"{seen} chords: notes and extra roughness the same worked out twice ({wrong} differ)")
    miss = 0
    for g in {tuple(s['st']) for s in page['spots']}:                          # and none left out
        N = [n for n in notes if n[0] in g]; T = sorted({x for n in N for x in n[2:]}); have = [(s['a'], s['b']) for s in page['spots'] if tuple(s['st']) == g]; lim = 2.5 if [s for s in page['spots'] if tuple(s['st']) == g][0]['k'] == 'piano' else .5; own = [i for i in g] if page['study'] is False or len(g) == 1 else g[1:]
        for a, b in zip(T, T[1:]):
            L = [n for n in N if n[2] <= a and n[3] >= b]; ns = {n[1] for n in L}
            if len(ns) > 1 and extra(ns) >= lim and any(n[0] in g for n in L) and not any(x <= a + 1e-6 and y > a for x, y in have): miss += 1
    ok(not miss, f'no rough chord without its spot ({miss} missing)')
    x = js('''const o=paper.getBoundingClientRect(),W=[...document.querySelectorAll('#svg g.verse text')].map(t=>t.getBoundingClientRect()).filter(b=>b.width),S=new Map(ugly.spots().map(s=>[s.key,s]));let through=0,far=0,n=0,wide=0;
      for(const g of document.querySelectorAll('#ugly g')){const p=g.querySelector('path');if(!p)continue;n++;const b=p.getBoundingClientRect(),s=S.get(g.dataset.k),h=document.getElementById(s.low.id).querySelector('g.notehead').getBoundingClientRect();
        if(W.some(w=>w.left<b.right-1&&w.right>b.left+1&&w.top+w.height*.3<b.bottom-1&&w.bottom-w.height*.3>b.top+1))through++;if(s.low.a===s.a&&(b.top<h.top||b.top-h.bottom>45||b.left>h.right||b.right<h.left))far++;if(b.right>o.right+1)wide++}
      return{n,through,far,wide}'''.replace('paper.', "document.getElementById('paper')."))
    ok(not x['through'] and not x['far'] and not x['wide'], f'squiggles drawn, through words, away from their note, off the page: {x}')
    y = js('''const w=t=>new Promise(r=>setTimeout(r,t)),P=()=>document.querySelectorAll('#ugly path').length,box=document.getElementById('uglyBox'),out={},n0=P(),c=g=>g.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:400,clientY:300}));let g=document.querySelector('#ugly g');const k=g.dataset.k;
      out.pos0=au.currentTime;c(g);out.opened=!box.hidden;out.buttons=box.querySelectorAll('[data-i]').length;document.getElementById('uMeant').click();out.meant=P()===n0-1&&!!document.querySelector('#ugly circle')&&box.hidden;
      c([...document.querySelectorAll('#ugly g')].find(x=>x.dataset.k===k));document.getElementById('uMeant').click();out.back=P()===n0;
      const t=document.getElementById('uglyOn');t.click();out.off=P()===0;t.click();out.on=P()===n0;c(document.querySelector('#ugly g'));const l=document.getElementById('uLim'),v=l.value;l.value=99;l.onchange({target:l});out.limit=P()<n0;l.value=v;l.onchange({target:l});out.limitBack=P()===n0;
      dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));out.esc=box.hidden;out.same=au.currentTime===out.pos0&&au.paused;delete out.pos0;return out''')
    ok(all(y.values()), f'buttons: {y}')
    z = js('''let worst=0,peak=0,lost=0;const N=new Map(ugly.spots().map(s=>[s.ns.join(),s]));for(const s of [...N.values()].slice(0,40)){const o=ugly.tone(s.ns,8000,1);for(const v of o)peak=Math.max(peak,Math.abs(v));const f=440*2**((s.ns[0]-69)/12);let a=0,b=0;for(let i=800;i<6800;i++){a+=o[i]*Math.cos(2*Math.PI*f*i/8000);b+=o[i]*Math.sin(2*Math.PI*f*i/8000)}if(Math.hypot(a,b)/3000<.06)lost++}
      let up=0,tune=0,n=0;for(const s of N.values())for(const t of ugly.tries(s)){n++;if(t.c>=s.c)up++;if(s.g.k==='piano'&&t.ns[0]!==s.ns[0])tune++}return{peak,lost,tries:n,worse:up,bassMoved:tune}''')
    ok(z['peak'] < 1 and not z['lost'] and not z['worse'] and not z['bassMoved'], f'sounds and suggestions: {z}')
    if page['study']:
        v = js('''const b=document.querySelector('[data-tool=II]')||[...document.querySelectorAll('#pTools [data-tool]')][1];b.click();const a=picker.active(),g=document.querySelector('#ugly g');let through=false;const f=()=>through=true;document.getElementById('paper').addEventListener('pointerdown',f,{once:true});g.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientX:-5,clientY:-5}));g.dispatchEvent(new MouseEvent('click',{bubbles:true}));const r={active:a,through,shut:document.getElementById('uglyBox').hidden};dispatchEvent(new PointerEvent('pointerup',{bubbles:true}));document.querySelector('[data-tool=listen]').click();r.version=picker.state().version;return r''')
        ok(v['active'] and v['through'] and v['shut'], f'with a picking tool pressed, squiggles let the pick through: {v}')
    e = js('return errs'); ok(not e, f'script errors: {e}')
finally: p.terminate()
sys.exit(bool(bad))
