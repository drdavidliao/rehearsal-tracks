#!/usr/bin/env python3
"""Room for everybody's feet: moves landings a little, so that nobody steps on anybody in the view from above.

    python3 dance/apart.py DANCE        -> DANCE/apart.json, which floor.py adds to the tables;  then: toes.py DANCE --apart

The least movement that keeps the shoes of different dancers apart.  Only LANDINGS move: a planted foot never slides, and beats,
feet, toe angles and turns stay as they are.  Landings close in time keep their distance to each other (a dancer's steps stay
the same size); landings of one foot on one spot (swivels) move together.  The feet videos keep the tables' own places.
Run it again after any change to a step table (floor.py refuses a stale apart.json).

Shoes are three discs each, legs and body discs between the feet; the cost is smooth, so L-BFGS solves it in seconds."""
import itertools, json, sys
import numpy as np
from scipy.optimize import minimize
import floor, toes
from table import Dance, TableError, fwd

OFF = (-.36, 0, .36)                                     # the discs along a shoe, feet from its middle
SHOES, LEGS, BODY = (.90, .48), (.75, .42), (1.95, 1.2)  # least distance between discs: usually, in `near` moments


def solve(dance, log=print):
    ts = np.arange(dance.t0, dance.t1, 1 / 30)
    n, who = len(ts), dance.who
    var, idx = [], {}                                                           # one move (x, y) per landing; step -1 = where the foot starts
    for w, d in who.items():
        for f, i in [('L', -1), ('R', -1)] + [(q['foot'], q['n']) for q in d.steps]:
            idx[w, f, i] = len(var)
            var.append((w, f, i))
    N = len(var)
    G = {}                                                                      # per shoe: its path, its direction, the landings either side of every moment and how far between
    for w, d in who.items():
        for f in 'LR':
            a = d.foot(f, ts)
            own = [idx[w, f, -1]] + [idx[w, f, q['n']] for q in d.steps if q['foot'] == f]
            _, _, T, L, _ = d._f[f]
            i = np.searchsorted(T, ts + 1e-9, 'right')
            G[w, f] = (a[:, :2], fwd(a[:, 2]), np.array(own)[i], np.array(own)[np.minimum(i + 1, len(own) - 1)], floor.ease((ts - L[i]) / (T[i] - L[i])))
    E = []                                                                      # springs between landings of one dancer, stronger the nearer in time
    for w, d in who.items():
        seq = [(None, 'L', -1), (None, 'R', -1)] + [(q['t'], q['foot'], q['n']) for q in d.steps]
        last = {}
        for k, (t, f, i) in enumerate(seq):
            for j in (k - 1, k - 2):
                if j >= 0:
                    t2 = seq[j][0]
                    E.append((idx[w, seq[j][1], seq[j][2]], idx[w, f, i], 1 / max(t - t2, .25) if t2 is not None and t - t2 < 8 else .12))
            if i >= 0 and np.hypot(*(d.steps[i]['p'] - d.steps[i]['from'])[:2]) < .12:
                E.append((last[f], idx[w, f, i], 60))                           # the same spot
            last[f] = idx[w, f, i]
    E1, E2, EW = (np.array(v) for v in zip(*E))
    a, b = (np.array(v) for v in floor.frame_of(dance))
    half = np.array([floor.W, floor.FH]) / 2 / a
    lo, hi = b - half + [.62, .72], b + half - [.62, .72]
    pairs = [(x, y, who[x].may_touch(y, ts) | who[y].may_touch(x, ts)) for x, y in itertools.combinations(who, 2)]

    def cost(z, kw):
        o = z.reshape(N, 2)
        g, c = np.zeros_like(o), 0.0
        P = {k: v[0] + o[v[2]] * (1 - v[4])[:, None] + o[v[3]] * v[4][:, None] for k, v in G.items()}
        D = {k: np.zeros((n, 2)) for k in G}

        def push(a, b, need, near, wt=1.0):
            """a, b: the (shoe, weight, offset along the shoe) that make one point each"""
            nonlocal c
            pa, pb = (sum(wi * (P[k] + off * G[k][1]) for k, wi, off in q) for q in (a, b))
            d = pa - pb
            r = np.hypot(*d.T) + 1e-9
            h = np.maximum(np.where(near, need[1], need[0]) - r, 0)
            if h.any():
                c += wt * kw * (h ** 2).sum()
                gr = (-2 * wt * kw * h / r)[:, None] * d
                for k, wi, _ in a:
                    D[k] += wi * gr
                for k, wi, _ in b:
                    D[k] -= wi * gr
        for A, B, near in pairs:
            mid = lambda w: [((w, 'L'), .5, 0), ((w, 'R'), .5, 0)]
            if np.hypot(*((P[A, 'L'] + P[A, 'R'] - P[B, 'L'] - P[B, 'R']) / 2).T).min() > 4.5:
                continue
            for f, h, i, j in itertools.product('LR', 'LR', OFF, OFF):
                push([((A, f), 1, i)], [((B, h), 1, j)], SHOES, near)
            push(mid(A), mid(B), BODY, near, .6)
            for X, Y in ((A, B), (B, A)):
                for h, i, lam in itertools.product('LR', OFF, (.3, .5, .7)):
                    push([((X, 'L'), 1 - lam, 0), ((X, 'R'), lam, 0)], [((Y, h), 1, i)], LEGS, near)
        for k, (_, _, p, q, u) in G.items():
            for a, s in ((lo, 1), (hi, -1)):                                    # inside the picture
                h = np.maximum(s * (a - P[k]), 0)
                c += 40 * (h ** 2).sum()
                D[k] -= 80 * s * h
            for i in (0, 1):
                g[:, i] += np.bincount(p, D[k][:, i] * (1 - u), N) + np.bincount(q, D[k][:, i] * u, N)
        d = o[E1] - o[E2]
        c += 8 * (EW[:, None] * d ** 2).sum() + .25 * (o ** 2).sum()
        e = 16 * EW[:, None] * d
        for i in (0, 1):
            g[:, i] += np.bincount(E1, e[:, i], N) - np.bincount(E2, e[:, i], N)
        return c, (g + .5 * o).ravel()

    z = np.zeros(2 * N)
    for kw in (10.0, 60.0, 300.0):
        z = minimize(cost, z, args=(kw,), jac=True, method='L-BFGS-B', options=dict(maxiter=250)).x
    o = z.reshape(N, 2)
    out = dict(sums={w: floor.table_sum(d) for w, d in who.items()}, dancers={})
    for w, d in who.items():
        m = np.array([np.hypot(*o[idx[w, q['foot'], q['n']]]) for q in d.steps])
        out['dancers'][w] = dict(start={f: np.round(o[idx[w, f, -1]], 4).tolist() for f in 'LR'}, steps=[np.round(o[idx[w, q['foot'], q['n']]], 4).tolist() for q in d.steps])
        if len(m):
            q = d.steps[int(m.argmax())]
            log(f"{w}: half the landings moved by under {np.median(m):.2f} ft, the most {m.max():.2f} ft, at {q['at'][0]}:{q['at'][1]:g}")
    return out


if __name__ == '__main__':
    try:
        d = Dance(sys.argv[1])
        before = {k: len(v) for k, v in toes.report(d, False).items()}
        r = solve(d)
        (d.dir / 'apart.json').write_text(json.dumps(r, indent=1) + '\n')
        floor.moved(d)
        after = {k: len(v) for k, v in toes.report(d, False).items()}
        print('places too close, before and after:', ', '.join(f'{k} {before[k]} -> {after[k]}' for k in before))
        sys.exit(any(after.values()))
    except TableError as e:
        sys.exit(str(e))
