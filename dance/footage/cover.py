"""The patch over somebody who must not be seen in the footage ([cover] who in film.toml): where it is in every film frame.

The whole person, in every frame they are in, standing or not: a patch over part of a body draws the eye to it, and a rule for when it
is needed misses the one time.  The patch is flat and of their shirt's colour.  Dancers in front of them are cut out of it.

What it took, each item after a miss:
- found by shirt colour, whatever name the detection got, plus detections named as them whose shirt could not be read, if those join up in
  place and time with surely-them ones (the naming also calls others by their name);
- a box that holds only part of them grows to every box it overlaps that is not clearly somebody else, and to their standing height;
- detection gaps up to 3 s are covered by the boxes at BOTH ends joined, in wall coordinates: they move during the gap;
- only people clearly not them are cut out: named as somebody else, feet nearer the camera, and neither shirt nor trousers like theirs, one of
  the two clearly read.  The shirt alone is not enough: that of somebody half hidden behind a dancer reads as the dancer's.  When in doubt the
  patch wins, so now and then it hides a dancer.
Look at the result as whole pictures, not crops chosen by the same labels: strip.py --film writes review sheets."""
import numpy as np
import people
from film import SURE, warp

HOLD, BEFORE, FAR = 3.0, 1.0, .6                         # s held through a gap; s covered before they are first seen; body heights between a gap's ends


def overlap(p, q):
    """shared area over the smaller box's"""
    wh = np.minimum(p[2:], q[2:]) - np.maximum(p[:2], q[:2])
    return 0.0 if wh.min() <= 0 else wh.prod() / max(min((p[2:] - p[:2]).prod(), (q[2:] - q[:2]).prod()), 1)


def join(p, q):
    return np.r_[np.minimum(p[:2], q[:2]), np.maximum(p[2:], q[2:])]


def plan(F, P, stab):
    """-> per film frame the patch (film px) or None, per frame the people cut out of it (joints, box height), the patch's colour (BGR), the surely-them boxes"""
    import cv2
    w = F.conf['cover']['who']
    G, N, n = people.colours(F, P), F.people(), len(P)
    ab = lambda q: np.asarray(q[1:3], float)
    med = {v: np.median([G[m][j][0] for m, j in enumerate(N[v]) if j is not None and G[m][j][0] is not None], 0) for v in N}
    room = min(np.hypot(*(ab(med[w]) - ab(med[v]))) for v in N if v != w)       # how far the nearest other shirt is, in colour
    off = lambda m, j: None if G[m][j][0] is None else np.hypot(*(ab(G[m][j][0]) - ab(med[w]))) / room
    trousers = {v: np.median([G[m][j][1] for m, j in enumerate(N[v]) if j is not None and G[m][j][1] is not None], 0) for v in N}
    rooml = min(np.hypot(*(trousers[w] - trousers[v])[1:]) + abs(trousers[w][0] - trousers[v][0]) / 2 for v in N if v != w)

    def other(m, j):
        """clearly not them: no garment looks like theirs, and at least one was read"""
        q = [off(m, j), None if G[m][j][1] is None else (np.hypot(*(G[m][j][1] - trousers[w])[1:]) + abs(G[m][j][1][0] - trousers[w][0]) / 2) / rooml]
        q = [v for v in q if v is not None]
        return bool(q) and min(q) >= .6
    sure, maybe = [None] * n, [None] * n
    for m, p in enumerate(P):
        o = [off(m, j) for j in range(len(p['xyxy']))]
        c = [j for j, v in enumerate(o) if v is not None and v < .35]
        if c:
            sure[m] = p['xyxy'][min(c, key=lambda j: o[j])].astype(float)
        elif N[w][m] is not None and (o[N[w][m]] is None or o[N[w][m]] < .6):
            maybe[m] = p['xyxy'][N[w][m]].astype(float)
    if not any(q is not None for q in sure):
        raise SystemExit(f'[cover]: {w} is never surely seen')
    tall = float(np.percentile([q[3] - q[1] for q in sure if q is not None], 90))
    pts = np.array([p['pts'] for p in P])

    def canvas(m, b):
        q = warp(stab[m], [[b[0], b[1]], [b[2], b[1]], [b[0], b[3]], [b[2], b[3]]])
        return np.r_[q.min(0), q.max(0)]

    def film(m, c):
        A = np.linalg.inv(np.vstack([stab[m], [0, 0, 1]]))[:2]
        q = warp(A, [[c[0], c[1]], [c[2], c[1]], [c[0], c[3]], [c[2], c[3]]])
        return np.r_[q.min(0), q.max(0)]

    def grow(m, b, need):
        b = b.copy()
        for j, d in enumerate(P[m]['xyxy']):
            v = off(m, j)
            if (v is None or v < .6) and overlap(b, d) >= need and d[2] - d[0] < 2 * (b[2] - b[0]) + .1 * tall:
                b = join(b, d)
        b[3] = max(b[3], b[1] + tall)
        return b
    linked = [False] * n
    for order in (range(n), range(n - 1, -1, -1)):
        last = None
        for m in order:
            if sure[m] is not None:
                last = (m, canvas(m, sure[m]))
            elif maybe[m] is not None and last and abs(pts[m] - pts[last[0]]) <= HOLD and (linked[m] or overlap(canvas(m, maybe[m]), last[1]) >= .3):
                linked[m], last = True, (m, canvas(m, maybe[m]))
    box = [grow(m, sure[m], .7) if sure[m] is not None else grow(m, maybe[m], .7) if linked[m] else None for m in range(n)]
    seen = [m for m in range(n) if sure[m] is not None]
    for a, b in zip(seen, seen[1:]):                                            # between two sure ones
        if b - a < 2 or pts[b] - pts[a] > HOLD:
            continue
        ca, cb = canvas(a, box[a]), canvas(b, box[b])
        if abs((ca[0] + ca[2] - cb[0] - cb[2]) / 2) <= FAR * tall:
            for m in range(a + 1, b):
                c = join(ca, cb)
                box[m] = grow(m, film(m, join(c, canvas(m, box[m])) if box[m] is not None else c), .3)
    have = [m for m in range(n) if box[m] is not None]
    for a, b in zip(have, have[1:] + [None]):                                   # any other gap: the last box stays, up to HOLD
        for m in range(a + 1, n if b is None else b):
            if pts[m] - pts[a] <= HOLD:
                box[m] = grow(m, film(m, canvas(a, box[a])), .3)
            elif b is not None and pts[b] - pts[m] <= BEFORE:
                box[m] = grow(m, film(m, canvas(b, box[b])), .3)
    for m in range(have[0]):
        if pts[have[0]] - pts[m] <= BEFORE:
            box[m] = grow(m, film(m, canvas(have[0], box[have[0]])), .3)
    floor = np.interp(np.arange(n), seen, [canvas(m, sure[m])[3] for m in seen])          # where their own feet are, in the room
    named = {(m, j) for v in N if v != w for m, j in enumerate(N[v]) if j is not None}
    front = [[(P[m]['kp'][j], d[3] - d[1], d) for j, d in enumerate(P[m]['xyxy'])
              if c is not None and (m, j) in named and other(m, j) and canvas(m, d)[3] > floor[m] + .03 * tall and overlap(c, d) > 0] for m, c in enumerate(box)]
    col = cv2.cvtColor(np.uint8([[med[w]]]), cv2.COLOR_LAB2BGR)[0, 0]
    return box, front, col, sure


LIMBS = [(5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16), (5, 6), (11, 12), (5, 11), (6, 12)]


def patch(im, b, front, col):
    """one film frame with the patch laid on"""
    import cv2
    w, h = b[2] - b[0], b[3] - b[1]
    m = np.zeros(im.shape[:2], np.float32)
    cv2.rectangle(m, (int(b[0] - .10 * w), int(b[1] - .06 * h)), (int(b[2] + .10 * w), int(b[3] + .04 * h)), 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(1.0, .02 * h))
    c = np.zeros(im.shape[:2], np.uint8)
    for kp, high, _ in front:
        ok, T = kp[:, 2] > SURE, lambda j: tuple(int(v) for v in kp[j, :2])
        for a, z in LIMBS:
            if ok[a] and ok[z]:
                cv2.line(c, T(a), T(z), 1, max(4, int(.08 * high)))
        if ok[[5, 6, 11, 12]].all():
            q = kp[[5, 6, 12, 11], :2]
            cv2.fillPoly(c, [np.round(q.mean(0) + 1.15 * (q - q.mean(0))).astype(np.int32)], 1)
        ears = [j for j in (3, 4) if ok[j]] or [j for j in (0,) if ok[j]]
        if ears:
            cv2.circle(c, tuple(int(v) for v in kp[ears, :2].mean(0)), int(.06 * high), 1, -1)
    if c.any():
        m *= 1 - cv2.GaussianBlur(cv2.erode(c, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2)          # the patch wins at the edges
    return (im * (1 - m[..., None]) + col.astype(np.float32) * m[..., None]).astype(np.uint8)
