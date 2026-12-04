#!/usr/bin/env python3
"""The film tools against the invented film's truth (make_film.py): song position, steadying, names, the drawn table.   python3 dance/example/check_film.py"""
import pathlib, pickle, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'footage'), str(HERE)]
import make_film
from film import Film, warp

F = Film(HERE)
T = pickle.load(open(F.work / 'truth.pkl', 'rb'))
bad = 0


def say(ok, s):
    global bad
    bad += not ok
    print('ok  ' if ok else 'BAD ', s)


sp, o = F.sync()
e = max(abs((t / sp + o) - (t / T['speed'] + T['offset'])) for t in (0, F.dance.t1))
say(e < .035, f'sync: speed {sp:.4f}, offset {o:.3f}; at most {1000 * e:.0f} ms from the truth')
# steadied: points of the wall must stay where they are, whatever the phone did
M, ref = F.stab(), None
wall = np.array([[300, 200], [900, 180], [1250, 250], [760, 420.]])                 # in the still camera's picture
q = np.array([warp(M[k], warp(T['M'][k], wall)) for k in range(len(M))])
d = np.hypot(*(q - np.median(q, 0)).transpose(2, 0, 1))
raw = np.array([warp(A, wall) for A in T['M']])
r = np.hypot(*(raw - np.median(raw, 0)).transpose(2, 0, 1))
say(np.percentile(d, 95) < 1.5, f'steadied: 95 % of wall points within {np.percentile(d, 95):.2f} px of their place, worst {d.max():.1f} (in the film itself {np.percentile(r, 95):.0f} and {r.max():.0f})')
N = F.people()
for w in N:
    right = sum(n is not None and T['who'][m][n] == w for m, n in enumerate(N[w]))
    wrong = sum(n is not None and T['who'][m][n] != w for m, n in enumerate(N[w]))
    there = sum(w in q for q in T['who'])
    say(wrong <= .015 * there and right > .95 * there, f'{w}: {right} of {there} detections named right, {wrong} of somebody else')
# the one in teal: their blue trousers, nobody else's colour, must be gone from the footage video
import cv2
v = HERE / f'Footage, {F.dance.title}.mp4'
if v.exists():
    cap, seen, k = cv2.VideoCapture(str(v)), [], 0
    while True:
        ok, im = cap.read()
        if not ok:
            break
        lab = cv2.cvtColor(im[60:], cv2.COLOR_BGR2LAB).astype(int)
        want = cv2.cvtColor(np.uint8([[make_film.LEGS['X'][::-1]]]), cv2.COLOR_BGR2LAB)[0, 0].astype(int)
        m = cv2.erode((np.abs(lab - want).max(2) < 12).astype(np.uint8), np.ones((5, 5), np.uint8))
        if m.sum() > 40:
            seen.append((int(m.sum()), k / 30))
        k += 1
    most = max(seen, default=(0, 0))
    say(most[0] < 500, f'covered: of the trousers of the one in teal never more than {most[0]} px show (at {most[1]:.1f} s), a sliver at the edge of a dancer cut out of the patch; in {len(seen)} of {k} frames')
print('problems:', bad)
sys.exit(bad > 0)
