#!/usr/bin/env python3
"""Does anybody step on anybody?  Shoe against shoe, every 1/30 s.

    python3 dance/toes.py DANCE [--apart]        --apart: with apart.json's small moves, as floor.py draws it

Three things between every two dancers: the gap between their shoes (feet; negative = one on top of the other), a foot between
the other's two feet, and bodies (the middle of the feet) too close.  Spacing bodies alone does not find feet on feet: people
stand well apart and still step across each other.  Moments a `near` line names are allowed to be closer (partners posed foot to
foot)."""
import argparse, itertools, sys
import numpy as np
from table import Dance, TableError, fwd

RAD, HALF = .20, .38                                     # the shoe as a capsule: 1.16 ft long, .40 wide
NEED = {'shoe': (.05, 0.0), 'between': (.20, .10), 'body': (1.7, .9)}          # least distance in feet: usually, in `near` moments


def seg(a, b, c, d):
    """distance between the segments ab and cd, arrays (n, 2)"""
    def pt(p, a, b):
        u = b - a
        s = np.clip(((p - a) * u).sum(-1) / np.maximum((u * u).sum(-1), 1e-9), 0, 1)
        return np.hypot(*(p - a - s[..., None] * u).T)
    x = lambda p, q, r: (q - p)[:, 0] * (r - p)[:, 1] - (q - p)[:, 1] * (r - p)[:, 0]
    m = np.minimum.reduce([pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b)])
    return np.where((x(a, b, c) * x(a, b, d) < 0) & (x(c, d, a) * x(c, d, b) < 0), 0, m)


def spells(bad, val):
    """runs of bad moments (gaps under 6 samples joined) -> (first, last, where it is worst)"""
    out, i = [], 0
    while i < len(bad):
        if bad[i]:
            j = i
            while j < len(bad) and bad[j:j + 6].any():
                j += 1
            out.append((i, min(j, len(bad) - 1), i + int(np.argmin(val[i:j]))))
            i = j
        i += 1
    return out


def gaps(dance, a, b, ts):
    """the three distances between dancers a and b at the times ts"""
    A, E = {}, {}
    for d in (a, b):
        for f in 'LR':
            q = A[d.name, f] = d.foot(f, ts)
            v = HALF * fwd(q[:, 2])
            E[d.name, f] = (q[:, :2] - v, q[:, :2] + v)
    P = lambda d, f: A[d.name, f][:, :2]
    shoe = np.min([seg(*E[a.name, f], *E[b.name, g]) for f in 'LR' for g in 'LR'], 0) - 2 * RAD
    between = np.min([seg(P(x, 'L'), P(x, 'R'), *E[y.name, g]) for x, y in ((a, b), (b, a)) for g in 'LR'], 0)
    body = np.hypot(*((P(a, 'L') + P(a, 'R') - P(b, 'L') - P(b, 'R')) / 2).T)
    return dict(shoe=shoe, between=between, body=body)


def report(dance, show=True):
    ts = np.arange(dance.t0, dance.t1, 1 / 30)
    out = {k: [] for k in NEED}
    for a, b in itertools.combinations(dance.who.values(), 2):
        near = a.may_touch(b.name, ts) | b.may_touch(a.name, ts)
        for k, v in gaps(dance, a, b, ts).items():
            for i, j, m in spells(v < np.where(near, NEED[k][1], NEED[k][0]), v):
                out[k].append((float(v[m]), a.name, b.name, f'{dance.label(ts[i])} to {dance.label(ts[j])}', float(ts[m])))
    if show:
        for k, v in out.items():
            print(f'{k}: {len(v)} places')
            for x, a, b, n, t in sorted(v, key=lambda q: q[4]):
                print(f'   {x:5.2f} ft  {a} + {b}  {n}  (worst at {t:.2f} s)')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dance'); ap.add_argument('--apart', action='store_true')
    a = ap.parse_args()
    try:
        d = Dance(a.dance)
        if a.apart:
            import floor
            floor.moved(d)
        sys.exit(any(report(d).values()))
    except TableError as e:
        sys.exit(str(e))
