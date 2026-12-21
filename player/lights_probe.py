#!/usr/bin/env python3
"""Can a song's map light its score? Two checks, changing nothing (LIT_SCORES.md).

    python3 player/lights_probe.py "song folder" ...                       # share of mapped noteheads that lie on ink
    python3 player/lights_probe.py "song folder" --at 131.5 --parts A,B --out still.png     # one moment, drawn lit

Positions are read on the PDF's media box, as the player reads them. On the crop box, a cropped scan looks wrong when it isn't.
"""
import argparse, io, json, os, subprocess
import numpy as np
from PIL import Image, ImageChops, ImageDraw

COLOURS = [(230, 60, 60), (240, 150, 0), (190, 170, 0), (0, 150, 90), (40, 100, 230), (150, 70, 200), (0, 160, 190), (200, 60, 140)]


def page(pdf, k, scale, mode):
    r = subprocess.run(['pdftoppm', '-r', str(72 * scale), '-f', str(k + 1), '-l', str(k + 1), pdf], capture_output=True, check=True)
    return Image.open(io.BytesIO(r.stdout)).convert(mode)


def on_ink(m, pdf):
    ok = tot = 0
    pages = {}
    for n in m['notes']:
        for h in n['heads']:
            if h['page'] not in pages: pages[h['page']] = np.asarray(page(pdf, h['page'], 2, 'L'))
            a, x, y = pages[h['page']], int(h['x'] * 2), int(h['y'] * 2)
            w = a[max(0, y - 5):y + 6, max(0, x - 6):x + 7]
            tot += 1; ok += bool(w.size) and (w < 128).mean() > .22
    return ok, tot


def still(m, pdf, t, parts, out, k=3):
    keys = [v['key'] for v in m['voices']] if m.get('voices') else sorted({n['part'] for n in m['notes']})
    b = next(b for b in m['bars'] if b['beat_t'][0] <= t < b['end_t'])
    s = next(s for s in m['systems'] if (s['page'], s['sys']) == (b['page'], b['sys']))
    im = page(pdf, b['page'], k, 'RGB')
    light = Image.new('RGB', im.size, 'white'); d = ImageDraw.Draw(light)
    for n in m['notes']:
        if n['part'] not in (parts or keys) or not n['start'] <= t < n['end']: continue
        c = tuple(int(v + (255 - v) * .35) for v in COLOURS[keys.index(n['part']) % len(COLOURS)])
        for h in n['heads']:
            if h['page'] == b['page']: d.ellipse([(h['x'] - 7) * k, (h['y'] - 6) * k, (h['x'] + 7) * k, (h['y'] + 6) * k], fill=c)
    ImageChops.multiply(im, light).crop((0, int((s['top'] - 18) * k), im.width, int((s['bottom'] + 26) * k))).save(out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folders', nargs='+'); ap.add_argument('--at', type=float); ap.add_argument('--parts'); ap.add_argument('--out', default='still.png')
    a = ap.parse_args()
    for f in a.folders:
        m = json.load(open(os.path.join(f, 'player map.json'))); pdf = os.path.join(f, m['score'])
        if a.at is not None: still(m, pdf, a.at, a.parts and a.parts.split(','), a.out); print(a.out)
        else: ok, tot = on_ink(m, pdf); print(f'{ok}/{tot} heads on ink  {os.path.basename(os.path.normpath(f))}')
