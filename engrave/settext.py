#!/usr/bin/env python3
"""Where and how big the page texts of engrave.json ("texts": titles, credits, footnotes, copyright, page numbers) are on the scan.

    python3 engrave/settext.py engrave.json [--slack 14] [--all]

Each text is drawn in its own font at sizes round the one given and looked for within --slack points of its x, y; the best place and
size are written back into engrave.json with the likeness ("like"). Texts with "fixed" or a markup stay as they are; those already
measured are skipped unless --all. Items with one "group" get one size and one centre, the median."""
import argparse, json, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation
from scipy.signal import fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from measure import page_image                                                  # noqa: E402
DPI = 200; Q = DPI / 72


def face(t):
    if t.get('file'): return t['file'], t.get('index', 0)
    return '/System/Library/Fonts/Times.ttc', {(0, 0): 'Regular', (1, 0): 'Bold', (0, 1): 'Italic', (1, 1): 'Bold Italic'}[(int(bool(t.get('bold'))), int(bool(t.get('italic'))))]


def font(t, px):
    f, i = face(t)
    if isinstance(i, int): return ImageFont.truetype(f, px, index=i)
    return next(g for g in (ImageFont.truetype(f, px, index=k) for k in range(4)) if g.getname()[1] == i)


def job(a):
    scan, t, slack = a; pg = t.get('page') or t['from'] + (t.get('side') == 'even') * (t['from'] % 2) + (t.get('side') == 'odd') * (1 - t['from'] % 2); A = (255 - page_image(scan, pg, DPI)) / 255; best = (-9,); text = t['text'].replace('#', str(pg + t.get('offset', 0)))
    al = {'l': 0, 'c': .5, 'r': 1}[t.get('align', 'l')]
    for s in np.arange(t['size'] * .86, t['size'] * 1.15, t['size'] * .01):
        g = font(t, s * Q); x0, y0, x1, y1 = g.getbbox(text, anchor='ls'); im = Image.new('L', (int(x1 - x0) + 9, int(y1 - y0) + 9)); ImageDraw.Draw(im).text((4 - x0, 4 - y0), text, font=g, fill=255, anchor='ls'); T = np.asarray(im) / 255; ink = T > .4; halo = binary_dilation(ink, iterations=3) & ~binary_dilation(ink)
        X, Y = t['x'] * Q - al * (x1 - x0) - 4, t['y'] * Q + y0 - 4; ax, ay = int(max(0, X - slack * Q)), int(max(0, Y - slack * Q)); W = A[ay:int(Y + slack * Q) + T.shape[0], ax:int(X + slack * Q) + T.shape[1]]
        if W.shape[0] < T.shape[0] or W.shape[1] < T.shape[1]: continue
        v = fftconvolve(W, ink[::-1, ::-1].astype(float), 'valid') / ink.sum() - .7 * fftconvolve(W, halo[::-1, ::-1].astype(float), 'valid') / halo.sum(); i = np.unravel_index(np.argmax(v), v.shape)
        if v[i] > best[0]: best = (float(v[i]), round(float(s), 2), round(float((i[1] + ax + 4 + al * (x1 - x0)) / Q), 2), round(float((i[0] + ay + 4 - y0) / Q), 2))
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--slack', type=float, default=14); ap.add_argument('--all', action='store_true'); a = ap.parse_args()
    c = json.load(open(a.config)); pdf = os.path.join(os.path.dirname(os.path.abspath(a.config)), c['pdf']); do = [t for t in c['texts'] if not t.get('markup') and not t.get('fixed') and '<' not in t['text'] and (a.all or 'like' not in t)]
    with ProcessPoolExecutor(5) as ex: res = list(ex.map(job, [(pdf, t, a.slack) for t in do]))
    for t, b in zip(do, res):
        print(f"{b[0]:.2f}  size {t['size']} -> {b[1]}  x {t['x']} -> {b[2]}  y {t['y']} -> {b[3]}  {t['text'][:60]}")
        if b[0] > .4: t.update(size=b[1], x=b[2], y=b[3], like=round(b[0], 2))
    for g in {t.get('group') for t in c['texts'] if t.get('group')}:
        m = [t for t in c['texts'] if t.get('group') == g and 'like' in t]
        for t in m: t['size'] = float(np.median([x['size'] for x in m])); t['x'] = float(np.median([x['x'] for x in m]))
    json.dump(c, open(a.config, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__': main()
