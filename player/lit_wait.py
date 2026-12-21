#!/usr/bin/env python3
"""How long the lit score takes to show after "Lit score" is ticked: lit_wait.py --songs list.txt --song 33,37 [--ahead 6] [--port 8775]

For each song: opened with it off, `ahead` seconds later ticked; then the same in a page that has seen the song before. The page pictures are
made first, so what is timed is the chyron page's own work, not lit_demo's; the player takes about 0.13 s a page to draw and pack its own, once per opening of the song."""
import argparse, json, os, runpy, subprocess, sys, time, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument('--songs', required=True); ap.add_argument('--song', required=True); ap.add_argument('--ahead', type=float, default=0.5); ap.add_argument('--port', type=int, default=8775); a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE + '/lit_shots.py').read(); ns = {}
exec('import argparse, base64, json, os, shutil, subprocess, sys, tempfile, time\n' + src[src.index('class Page:'):src.index('UP = ')], ns)
names = [s.strip().rstrip('/') for s in open(a.songs) if s.strip()]; srv = subprocess.Popen([sys.executable, HERE + '/lit_demo.py', '--songs', a.songs, '--port', str(a.port)]); time.sleep(1); O = f'http://localhost:{a.port}'
get = lambda u: urllib.request.urlopen(O + u, timeout=120).read()
pg = ns['Page'](1280, 720)
try:
    for i in map(int, a.song.split(',')):
        u = f'/?style=broadcast&song={i}&dark=1&t=20'; get(u + '&on=0'); j = json.loads(get(f'/lit/song?id={i}')); n = len({s['p'] for s in j['systems']})
        for p in sorted({s['p'] for s in j['systems']}): get(f'/lit/page?id={i}&n={p}&words=1&dark=1')
        out = []
        for k in range(2):
            pg.go('about:blank'); pg.go(O + u + '&on=0'); pg.until("typeof Lit !== 'undefined' && Lit.id", 20); time.sleep(a.ahead)
            t = time.time(); get(u + '&on=1'); pg.until("Lit.shown && Lit.rows.size && [...Lit.rows.values()].some(r => r.drawn && r.drawn !== '')", 120); out.append(time.time() - t)
        print(f'{i} {os.path.basename(names[i - 1])[:30]}: {n} pages; first time {out[0]:.2f} s, seen before {out[1]:.2f} s', pg.errs[:2], flush=True)
finally: pg.close(); srv.terminate()
