#!/usr/bin/env python3
"""How much bigger or smaller the print sets each kind of movable text than the engraving does (after fit.py has made ly/trace.pdf).

    python3 engrave/sizes.py engrave.json [kinds, default word,box,num,dyn,lyr]
Each object's picture is tried on the scan at sizes 0.8 to 1.3; the median of the best sizes says what to multiply engrave.json's sizes by."""
import os, sys
from urllib.parse import unquote
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import zoom, binary_dilation
from scipy.signal import fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E                                                             # noqa: E402
from fit import REACH, DPI, Q                                                   # noqa: E402
from measure import page_image                                                  # noqa: E402


def job(a):
    cfg, n, kinds = a; import pdfplumber
    song = E.Song(cfg); pdf = os.path.join(song.dir, 'ly', 'trace.pdf'); p0 = song.systems[0]['page']; out = []
    scan = (255 - page_image(os.path.join(song.dir, song.c['pdf']), n + 1, DPI)) / 255; mine = (255 - page_image(pdf, n - p0 + 1, DPI)) / 255; seen = {}
    with pdfplumber.open(pdf) as d: links = [(unquote(x['uri']), x['x0'], x['top'], x['x1'], x['bottom']) for x in d.pages[n - p0].annots if x.get('uri')]
    for u, x0, y0, x1, y1 in links:
        k = u.split('|')[0]
        if k not in kinds or seen.get(k, 0) >= 8 or (k == 'lyr' and x1 - x0 < 18): continue
        seen[k] = seen.get(k, 0) + 1; l, r, up, dn = (v * Q for v in REACH[k]); X0, Y0, X1, Y1 = (int(v * Q) for v in (x0, y0, x1, y1)); T = mine[max(0, Y0 - 2):Y1 + 3, max(0, X0 - 2):X1 + 3]
        A = scan[max(0, int(Y0 - up)):int(Y1 + dn) + 20, max(0, int(X0 - l)):int(X1 + r) + 60]; best = (0, 0)
        for s in np.arange(.8, 1.32, .02):
            t = zoom(T, s, order=1) > .45
            if t.sum() < 10 or t.shape[0] > A.shape[0] or t.shape[1] > A.shape[1]: continue
            ha = binary_dilation(t, iterations=4) & ~binary_dilation(t); v = fftconvolve(A, t[::-1, ::-1].astype(float), 'valid') / t.sum() - .7 * fftconvolve(A, ha[::-1, ::-1].astype(float), 'valid') / ha.sum(); best = max(best, (float(v.max()), round(float(s), 2)))
        out.append((k, best[1], round(best[0], 2), u))
    return out


if __name__ == '__main__':
    cfg = os.path.abspath(sys.argv[1]); kinds = (sys.argv[2] if len(sys.argv) > 2 else 'word,box,num,dyn,lyr').split(','); song = E.Song(cfg); by = {}
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(job, [(cfg, p['page'], kinds) for p in song.layout['pages']]):
            for k, s, v, u in r: by.setdefault(k, []).append((s, v, u))
    for k, l in by.items():
        good = [s for s, v, _ in l if v > .5]; print(k, 'median size', np.median(good) if good else None, f'from {len(good)} of {len(l)}', sorted(good)[:3], sorted(good)[-3:], [x for x in l if x[1] <= .5][:4])
