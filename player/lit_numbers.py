#!/usr/bin/env python3
"""What the lit score takes for a number over the start of a page's top line (and leaves out), as one picture to look through.

    python3 player/lit_numbers.py --songs list.txt --out FILE.png [--song 3,7] [--port 8790]

One crop a page: the print at the top line's start, with the part left out boxed in red and the song, page and first bar under it.
Every box should hold a page number or a bar number and nothing else; a crop without a box should have no number left over its clef."""
import argparse, base64, io, os, re, subprocess, sys, time
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--songs', required=True); ap.add_argument('--out', required=True); ap.add_argument('--song'); ap.add_argument('--port', type=int, default=8790); a = ap.parse_args()
src = open(HERE + '/lit_shots.py').read(); exec('import json, shutil, tempfile\n' + src[src.index('class Page:'):src.index('pg = Page(')])
n = sum(1 for s in open(a.songs) if s.strip()); srv = subprocess.Popen([sys.executable, HERE + '/lit_demo.py', '--songs', a.songs, '--port', str(a.port)]); time.sleep(1); pg = Page(1280, 720); tiles = []
try:
    for i in ([int(x) for x in a.song.split(',')] if a.song else range(1, n + 1)):
        pg.go(f'http://localhost:{a.port}/?style=broadcast&song={i}&words=1&dark=0&t=0'); pg.until(UP)
        got = pg.js('''(async () => { Lit.pages.clear(); const out = [], j = Lit.song; for (const p of new Set(j.systems.map(s => s.p))) { const s = j.systems.filter(s => s.p === p).sort((a, b) => a.staves[0][0] - b.staves[0][0])[0], im = await page(p), ox = j.pages[p][2];
          const c = document.createElement('canvas'); c.width = 300; c.height = 170; const g = c.getContext('2d'), x = s.x0 - 12, y = s.staves[0][0] - 45, k = 3; g.fillStyle = '#fff'; g.fillRect(0, 0, 300, 170); g.drawImage(im.c, (x - ox) * PX, y * PX, 100 * PX, 57 * PX, 0, 0, 300, 171);
          if (s.folio) { const f = s.folio; g.strokeStyle = 'red'; g.lineWidth = 2; g.strokeRect((f[0] - x) * k, (f[1] - y) * k, (f[2] - f[0]) * k, (f[3] - f[1]) * k); }
          out.push([p + 1, s.bars[0] && s.bars[0].n, !!s.folio, c.toDataURL()]); } return out; })()''')
        for p, b, f, u in got or []: tiles.append((f'{i} p{p} bar {b}' + ('' if f else '  -'), Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB')))
        print(i, len(got or []), 'pages', sum(1 for g in got or [] if g[2]), 'numbers left out', pg.errs[:2], flush=True)
finally: pg.close(); srv.terminate()
cols = 9; im = Image.new('RGB', (cols * 210, (len(tiles) + cols - 1) // cols * 140), '#888'); d = ImageDraw.Draw(im)
for k, (t, x) in enumerate(tiles): im.paste(x.resize((204, 116)), (k % cols * 210, k // cols * 140)); d.text((k % cols * 210 + 4, k // cols * 140 + 120), t, fill='white')
im.save(a.out)
