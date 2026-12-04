#!/usr/bin/env python3
"""The step tables against the film: which way each dancer faces, and where along the stage they are.

    python3 dance/footage/against_table.py DANCE [WHO...]

Evidence the tables were not read from (they come from feet): the width and order of the shoulders says front, side or back, the hips'
place along the stage says where.  Prints the correlation per dancer and the passages that differ.  Each of those is a mistake in the table
or a slip of the dancer's: look (sheet.py), decide, and write the decided slips into film.toml, so that they are not weighed again:
    [[slip]]  who = "B"  from = "5:1"  to = "6:1"  why = "turned the other way; everybody else turns left"
Somebody's wrong turn on one evening is not the choreography.  One person who knows it best is the reference, others are compared with them."""
import sys
import numpy as np
from film import SURE, Film, run, warp

FACE, PLACE = .75, 1.8                                   # how much facing (sine) and place (ft) may differ


def main():
    F = Film(sys.argv[1])
    d, P, N, stab = F.dance, F.pose(), F.people(), F.stab()
    bad = 0
    slips = [(q['who'], *(d.at(*map(float, q[k].split(':'))) for k in ('from', 'to')), q.get('why', '')) for q in F.conf.get('slip', [])]
    ts = np.arange(d.beats[0][0], d.t1 - 1, .1)
    ms = F.nearest(F.to_film(ts))
    rows = {}
    for w, me in d.who.items():
        if w not in N or sys.argv[2:] and w not in sys.argv[2:]:
            continue
        r = []
        for t, m in zip(ts, ms):
            j = N[w][m] if m < len(N[w]) else None
            if j is None or any(q[0] == w and q[1] <= t < q[2] for q in slips) or P[m]['kp'][j][[5, 6, 11, 12], 2].min() < SURE:
                continue
            kp = P[m]['kp'][j]
            torso = np.hypot(*(kp[[5, 6], :2].mean(0) - kp[[11, 12], :2].mean(0)))
            c = me.centre(t)
            r.append((t, (kp[5, 0] - kp[6, 0]) / torso, np.cos(np.radians(float(me.heading(t)))), warp(stab[m], kp[[11, 12]].mean(0))[0], c[0], c[1]))
        rows[w] = np.array(r)
    R = np.concatenate(list(rows.values()))
    # the stage in the film: canvas x = a + b * x + c * y + d * x * y  (people further away are nearer the middle)
    X = np.column_stack([np.ones(len(R)), R[:, 4], R[:, 5], R[:, 4] * R[:, 5]])
    k = np.linalg.lstsq(X, R[:, 3], rcond=None)[0]
    for w, r in rows.items():
        wide = np.percentile(np.abs(r[:, 1]), 90)
        e = np.column_stack([r[:, 1] / wide - r[:, 2], (r[:, 3] - k[0] - k[2] * r[:, 5]) / (k[1] + k[3] * r[:, 5]) - r[:, 4]])
        f, p = np.corrcoef(r[:, 1], r[:, 2])[0, 1], np.corrcoef(r[:, 3], -r[:, 4])[0, 1]
        turned = np.abs(r[:, 2]).std() > .02
        ok = (f > .8 or not turned) and np.percentile(np.abs(e[:, 1]), 95) < 2
        bad += not ok
        print('ok  ' if ok else 'BAD ', f'{w}: facing matches {f:.2f}, place along the stage {p:.2f}, half within {np.median(np.abs(e[:, 1])):.1f} ft, 95 % within {np.percentile(np.abs(e[:, 1]), 95):.1f} ft')
        for i, lim, what in ((0, FACE, 'faces another way'), (1, PLACE, 'is somewhere else')):
            t = r[np.abs(e[:, i]) > lim, 0]
            for g in np.split(t, np.nonzero(np.diff(t) > .35)[0] + 1) if len(t) else ():
                if len(g) > 2:
                    print(f'      on film {w} {what}, {d.label(g[0])} to {d.label(g[-1])}')
    for q in slips:
        print(f'      left out as a slip: {q[0]} {d.label(q[1])} to {d.label(q[2])}, {q[3]}')
    print('problems:', bad)
    return bad > 0


if __name__ == '__main__':
    run(main)
