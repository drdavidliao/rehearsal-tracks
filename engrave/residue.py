#!/usr/bin/env python3
"""Ink that only one of the two has: marks the print has and the engraving lacks (scan only), or the other way round (engraving only).

    python3 engrave/residue.py engrave.json ly/score.pdf OUT_DIR [--tol 1.6] [--least 5] [--pages 1-4]

A blob counts when it is farther than --tol points from any ink of the other, and at least --least square points big. Each is
listed with its page and place, and shown in OUT_DIR/residue-*.png (scan left, engraving right). Slurs, ties and held words' lines
that run a little apart show up too: every crop is a place to look at, not a verdict. Marks that sit on top of other ink can't be seen here."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, label, find_objects, binary_dilation
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E                                                             # noqa: E402
from measure import page_image, rotate                                          # noqa: E402
DPI = 200; Q = DPI / 72


def page(a):
    cfg, pdf, n, tol, least = a; song = E.Song(cfg); pg = next(p for p in song.layout['pages'] if p['page'] == n); p0 = song.layout['pages'][0]['page']
    s = rotate(page_image(os.path.join(song.dir, song.c['pdf']), n + 1, DPI), pg['angle'])[0].clip(0, 255); m = page_image(pdf, n - p0 + 1, DPI).clip(0, 255)
    h, w = min(s.shape[0], m.shape[0]), min(s.shape[1], m.shape[1]); s, m = s[:h, :w], m[:h, :w]; S, G = s < 140, m < 140; out = []
    for side, x, y in (('scan only', S, G), ('engraving only', G, S)):
        far = x & (distance_transform_edt(~y) > tol * Q); lab, k = label(binary_dilation(far, iterations=3))
        for i, sl in enumerate(find_objects(lab)):
            area = (far[sl] & (lab[sl] == i + 1)).sum() / Q / Q
            if area >= least: out.append((side, n + 1, sl[1].start / Q, sl[0].start / Q, sl[1].stop / Q, sl[0].stop / Q, round(float(area), 1)))
    pics = []
    for o in out:
        cx, cy = (o[2] + o[4]) / 2, (o[3] + o[5]) / 2; W, H = max(70, o[4] - o[2] + 30), max(50, o[5] - o[3] + 26); b = [int(max(0, v) * Q) for v in (cx - W / 2, cy - H / 2, cx + W / 2, cy + H / 2)]
        pics.append((s[b[1]:b[3], b[0]:b[2]].astype(np.uint8), m[b[1]:b[3], b[0]:b[2]].astype(np.uint8)))
    return out, pics


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('pdf'); ap.add_argument('out'); ap.add_argument('--tol', type=float, default=1.6); ap.add_argument('--least', type=float, default=1.2); ap.add_argument('--pages'); ap.add_argument('--bottom', type=float, default=1e9, help='nothing below this y'); ap.add_argument('--top', type=float, default=0, help='nothing above this y'); ap.add_argument('--wide', type=float, default=1e9, help='leave out blobs wider than this many points'); a = ap.parse_args()
    cfg = os.path.abspath(a.config); song = E.Song(cfg); ns = [p['page'] for p in song.layout['pages']]; os.makedirs(a.out, exist_ok=True)
    if a.pages: lo, _, hi = a.pages.partition('-'); ns = [n for n in ns if int(lo) <= n + 1 <= int(hi or lo)]
    rows, pics = [], []
    with ProcessPoolExecutor(5) as ex:
        for o, p in ex.map(page, [(cfg, os.path.abspath(a.pdf), n, a.tol, a.least) for n in ns]):
            for r, q in zip(o, p):
                if a.top < r[3] and r[5] < a.bottom and r[4] - r[2] < a.wide: rows.append(r); pics.append(q)
    for f in os.listdir(a.out):
        if f.startswith('residue-'): os.remove(os.path.join(a.out, f))
    cells = []
    for i, (r, (u, v)) in enumerate(zip(rows, pics)):
        W = Image.new('RGB', (u.shape[1] + v.shape[1] + 12, max(u.shape[0], v.shape[0]) + 16), (200, 200, 200) if r[0] == 'scan only' else (170, 190, 255)); W.paste(Image.fromarray(u), (2, 14)); W.paste(Image.fromarray(v), (u.shape[1] + 8, 14))
        ImageDraw.Draw(W).text((3, 1), f'{i + 1}: p{r[1]} {r[2]:.0f},{r[3]:.0f} {r[0]}', fill=(160, 0, 0)); cells.append(W)
        print(f'{i + 1:3d} p{r[1]} x {r[2]:.0f}-{r[4]:.0f} y {r[3]:.0f}-{r[5]:.0f} {r[0]} {r[6]}')
    sheet, x, y, row, n = Image.new('RGB', (1600, 1500), 'white'), 0, 0, 0, 1
    for c in cells:
        if x + c.width > 1600: x, y, row = 0, y + row + 4, 0
        if y + c.height > 1500: sheet.save(f'{a.out}/residue-{n:02d}.png'); n += 1; sheet = Image.new('RGB', (1600, 1500), 'white'); x = y = row = 0
        sheet.paste(c, (x, y)); x += c.width + 4; row = max(row, c.height)
    sheet.save(f'{a.out}/residue-{n:02d}.png'); print(f'{len(rows)} blobs on {n} sheets')


if __name__ == '__main__': main()
