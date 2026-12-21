#!/usr/bin/env python3
"""The engraving laid over the scan: black where both have ink, red only the scan, blue only the engraving.

    python3 engrave/overlay.py engrave.json ly/score.pdf OUT_DIR [--pages 1-3] [--dpi 150] [--sheet N]
--sheet puts N pages side by side in OUT_DIR/sheet-*.png"""
import argparse, json, os, subprocess, io
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image


def page(pdf, n, dpi):
    o = subprocess.run(['pdftoppm', '-r', str(dpi), '-gray', '-cropbox', '-f', str(n), '-l', str(n), pdf], capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(o)).convert('L')).astype(int)


def both(a, b):
    h, w = max(a.shape[0], b.shape[0]), max(a.shape[1], b.shape[1]); p = lambda x: np.pad(x, ((0, h - x.shape[0]), (0, w - x.shape[1])), constant_values=255)
    a, b = p(a), p(b); m = np.minimum(a, b)
    return Image.fromarray(np.stack([b, m, a], -1).astype(np.uint8))          # scan ink alone -> red, engraving alone -> blue


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('config'); ap.add_argument('pdf'); ap.add_argument('out'); ap.add_argument('--pages'); ap.add_argument('--dpi', type=int, default=150); ap.add_argument('--sheet', type=int); a = ap.parse_args()
    c = json.load(open(a.config)); d = os.path.dirname(os.path.abspath(a.config)); scan = os.path.join(d, c['pdf']); lay = json.load(open(os.path.join(d, c['layout']))); os.makedirs(a.out, exist_ok=True)
    pages = [p['page'] + 1 for p in lay['pages']]; first = pages[0]
    if a.pages: lo, _, hi = a.pages.partition('-'); pages = [p for p in pages if int(lo) <= p <= int(hi or lo)]
    def one(p):
        im = both(page(scan, p, a.dpi), page(a.pdf, p - first + 1, a.dpi)); im.save(f'{a.out}/over-{p:02d}.png'); return im
    with ThreadPoolExecutor(4) as ex: ims = list(ex.map(one, pages))
    if a.sheet:
        for k in range(0, len(ims), a.sheet):
            r = ims[k:k + a.sheet]; W = Image.new('RGB', (sum(i.width for i in r), max(i.height for i in r)), 'white'); x = 0
            for i in r: W.paste(i, (x, 0)); x += i.width
            W.save(f'{a.out}/sheet-{k // a.sheet + 1:02d}.png')


if __name__ == '__main__': main()
