#!/usr/bin/env python3
"""Holds the room still: a similarity (shift, turn, scale) per frame that lays the far wall on one reference frame.

    python3 dance/footage/stabilise.py DANCE        -> work/film/stab.npz (M: film px -> canvas px), and how steady it is

[wall] in film.toml: the reference frame's time, how much of the frame's height is wall, and something upright (a door frame, a pipe).
1. SIFT on the wall only: chairs nearer the camera move against it when the camera moves, and pull scale and tilt.
2. Every frame against a keyframe, a new keyframe when too little matches; every 15 frames also straight against the reference, and the chain's
   drift in between is taken out, spread evenly.
3. Smoothed round the middle of the frame: scale hard (a flicker of half a percent makes people ill), turn and place lightly.  There must be
   no zoom in the film: smoothing across one lags it by several percent, and the script says so when it sees one.
4. The upright thing is measured in the steadied frames and its tilt and place taken out, smoothed over a second.  Then it is measured
   AGAIN in the result, which is the check: whether the wall still correlates says little, whether the upright stands still says it all."""
import cv2, numpy as np
import sys
from scipy.ndimage import median_filter
from scipy.signal import savgol_filter
from film import Film, Reader, run, warp

S, KEEP, EVERY = .5, 60, 15


def upright(gray, x, y0, y1, width, dark=True, half=40):
    """an upright bar near canvas x -> (x at the middle height, tilt in degrees from vertical, rows used) or None.  In every row the strongest pair
    of edges the right distance apart, darker (or lighter) inside than on both sides; then a straight line through the rows, outliers out."""
    g = gray.astype(np.float32) * (1 if dark else -1)
    lo, hi = max(8, int(x - half)), min(g.shape[1] - 9, int(x + half))
    ys, xs = [], []
    for y in range(max(0, int(y0)), min(g.shape[0], int(y1))):
        row = g[y]
        e = row[lo + 1:hi + 1] - row[lo - 1:hi - 1]
        best = None
        for i in np.argsort(e)[:6]:
            q = e[i + width[0]:i + width[1] + 1]
            if e[i] > -10 or not len(q):
                continue
            j = i + width[0] + int(q.argmax())
            a, b = lo + i, lo + j
            if e[j] < 10 or min(row[a - 6:a - 1].mean(), row[b + 2:b + 7].mean()) - row[a + 2:b - 1].mean() < 12:
                continue
            if best is None or e[j] - e[i] > best[0]:
                best = (e[j] - e[i], (a + b) / 2)
        if best:
            ys.append(y); xs.append(best[1])
    if len(ys) < 20:
        return None
    ys, xs = np.array(ys, float), np.array(xs)
    keep = np.ones(len(ys), bool)
    for _ in range(4):
        k, c = np.polyfit(ys[keep], xs[keep], 1)
        r = np.abs(xs - c - k * ys)
        keep = r < max(1.5, 2.5 * np.median(r[keep]))
        if keep.sum() < 20:
            return None
    return c + k * (y0 + y1) / 2, float(np.degrees(np.arctan(k))), int(keep.sum())


def h3(M):
    return np.vstack([M, [0, 0, 1]])


def sim(s, a, m, at):
    """scale, angle (rad), and where the point m goes -> 2 x 3"""
    R = s * np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return np.column_stack([R, np.asarray(at) - R @ m])


def parts(M, m):
    return np.hypot(M[0, 0], M[1, 0]), np.arctan2(M[1, 0], M[0, 0]), *warp(M, m)


def measure(F, M, w, every):
    """the upright in every few steadied frames -> frame, x, tilt"""
    rd, out = Reader(F.path), []
    for k in range(0, len(M), every):
        g = cv2.cvtColor(rd(k), cv2.COLOR_BGR2GRAY)
        g = cv2.warpAffine(g, M[k], (g.shape[1], g.shape[0]), borderValue=255 if w.get('dark', True) else 0)
        r = upright(g, w['x'], *w['y'], w['width'], w.get('dark', True))
        if r:
            out.append((k, r[0], r[1]))
    return np.array(out).reshape(-1, 3)


def main():
    F = Film(sys.argv[1])
    w, pts = F.conf['wall'], F.pts()
    n = len(pts)
    sift, bf = cv2.SIFT_create(nfeatures=2000), cv2.BFMatcher(cv2.NORM_L2)

    def feat(im):
        g = cv2.cvtColor(cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        m = np.zeros_like(g)
        m[:int(len(g) * w['top'])] = 255
        k, d = sift.detectAndCompute(g, m)
        return np.float32([q.pt for q in k]).reshape(-1, 2), d

    def match(a, b):
        if min(len(a[0]), len(b[0])) < 12:
            return None, 0
        good = [q[0] for q in bf.knnMatch(a[1], b[1], k=2) if len(q) == 2 and q[0].distance < .75 * q[1].distance]
        if len(good) < 12:
            return None, 0
        M, ok = cv2.estimateAffinePartial2D(a[0][[q.queryIdx for q in good]], b[0][[q.trainIdx for q in good]], method=cv2.RANSAC, ransacReprojThreshold=2.0, maxIters=4000)
        return (h3(M), int(ok.sum())) if M is not None else (None, 0)

    ref = int(F.nearest(w['reference']))
    rd = Reader(F.path)
    R = feat(rd(ref))
    rd = Reader(F.path)
    T, direct, lost = [], {}, 0                                                 # T: frame -> the first frame; direct: frame -> reference
    key = kT = prev = None
    for k in range(n):
        f = feat(rd(k))
        if key is None:
            T.append(np.eye(3)); key, kT = f, T[-1]
        else:
            M, m = match(f, key)
            if m < KEEP:
                key, kT = prev, T[-1]
                M, m = match(f, key)
            lost += M is None
            T.append(kT @ M if M is not None else T[-1])
        if k % EVERY == 0 or k in (ref, n - 1):
            M, m = match(f, R)
            if m >= KEEP:
                direct[k] = M
        prev = f
    if not direct:
        print('nothing matches the reference frame: choose another [wall] reference, or a larger top')
        return 1
    mid = np.array([F_dim(F) * S / 2]).reshape(2)
    ks = np.array(sorted(direct))
    near = lambda k: direct[k] @ np.linalg.inv(T[k])                            # what takes the chain to the reference there
    p = np.array([parts(near(k)[:2], mid) for k in ks])
    D = np.column_stack([np.interp(np.arange(n), ks, p[:, i]) for i in range(4)])
    raw = [sim(D[k, 0], D[k, 1], mid, D[k, 2:]) @ T[k] for k in range(n)]
    q = np.array([parts(M[:2], mid) for M in raw])
    q[:, 1] = np.unwrap(q[:, 1])
    fps = (n - 1) / (pts[-1] - pts[0])
    sg = lambda v, sec: savgol_filter(v, max(5, int(sec * fps) | 1), 2) if n > int(sec * fps) + 5 else v
    s = np.column_stack([sg(q[:, 0], 1.5), sg(q[:, 1], .3), sg(q[:, 2], .3), sg(q[:, 3], .3)])
    M = np.array([sim(s[k, 0], s[k, 1], mid / S, s[k, 2:] / S) for k in range(n)])
    step = np.abs(np.diff(s[:, 0])).max()
    print(f'{n} frames, {len(ks)} matched straight to the reference, {lost} with no match; scale {s[:, 0].min():.3f} to {s[:, 0].max():.3f}, '
          f'at most {100 * step:.2f} % from frame to frame{"   A ZOOM? smoothing lags it" if step > .004 else ""}')
    if 'plumb' in w:
        u = w['plumb']
        a = measure(F, M, u, 3)
        if len(a) < 10:
            print('the [wall] plumb thing was not found: x is in canvas px, the reference frame\'s')
            return 1
        ok = (np.abs(a[:, 1] - median_filter(a[:, 1], 9, mode='nearest')) < 4) & (np.abs(a[:, 2] - median_filter(a[:, 2], 9, mode='nearest')) < .8)
        a = a[ok]                                                               # an arm across the bar
        x, tilt = (sg(np.interp(np.arange(n), a[:, 0], a[:, i]), 1.0) for i in (1, 2))
        y = sum(u['y']) / 2
        M = np.array([(h3(sim(1, np.radians(tilt[k]), np.array([x[k], y]), [np.median(x), y])) @ h3(M[k]))[:2] for k in range(n)])
        b = measure(F, M, u, 5)
        dev = np.abs(b[:, 1] - np.median(b[:, 1]))
        print(f'the upright in the result, {len(b)} of {len(range(0, n, 5))} frames looked at: 95 % within {np.percentile(dev, 95):.1f} px of its place and {np.percentile(np.abs(b[:, 2]), 95):.2f} degrees of plumb; '
              f'worst {dev.max():.1f} px at film {pts[int(b[dev.argmax(), 0])]:.1f} s')
    np.savez(F.work / 'stab.npz', M=M, pts=pts)
    return 0


def F_dim(F):
    c = cv2.VideoCapture(str(F.path))
    return np.array([c.get(cv2.CAP_PROP_FRAME_WIDTH), c.get(cv2.CAP_PROP_FRAME_HEIGHT)])


if __name__ == '__main__':
    run(main)
