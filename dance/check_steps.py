#!/usr/bin/env python3
"""Checks on the step tables themselves, before anything is drawn.

    python3 dance/check_steps.py DANCE

1 weight alternates left and right (hop and swivel put it on both feet); 2 the feet of every bar are those of expect.txt, which is
typed from the film or the notes and never copied from the tables; 3 both feet down are never crossed or on top of each other, in
the body's own view, except round a step whose word says so (behind, cross, front); 4 no step is longer than 3.6 ft, no toes are turned more than 50 degrees against the body, no foot moves
faster than 32 ft/s; 5 a copied passage starts facing the way the original did (mirrored and turned as the copy says), or its
places in the room are wrong; 6 nobody steps on anybody (toes.py; with apart.json, if there is one).
Prints every guess and every unknown bar, so that they are asked about and not forgotten."""
import sys
import numpy as np
import floor, toes
from table import WEIGHT, Dance, TableError, right

CROSS, STACK, LONG, TOES, FAST = -.25, .45, 3.6, 50, 32
bad = 0


def say(ok, text):
    global bad
    bad += not ok
    print('ok  ' if ok else 'BAD ', text)


def expected(dance):
    """expect.txt: DANCER FIRST-BAR feet of that bar, feet of the next, ... -> {dancer: {bar: feet}}"""
    f, out = dance.dir / 'expect.txt', {}
    for raw in f.read_text().splitlines() if f.exists() else ():
        q = raw.split('#')[0].split()
        if q:
            out.setdefault(q[0], {}).update({int(q[1]) + i: v.replace('-', '') for i, v in enumerate(q[2:])})
    return out


def check(dance):
    want = expected(dance)
    say(bool(want), 'expect.txt gives the feet per bar' if want else 'no expect.txt: nothing independent to compare the feet with')
    for n, d in dance.who.items():
        m = lambda q: f"{q['at'][0]}:{q['at'][1]:g} {q['foot']}"
        w = [q for q in d.steps if q['kind'] in WEIGHT]
        twice = [m(b) for a, b in zip(w, w[1:]) if a['kind'] == b['kind'] == 'step' and a['foot'] == b['foot']]
        say(not twice, f'{n}: weight alternates {"" if not twice else "BUT twice on the same foot: " + ", ".join(twice)}')
        sort = lambda s: ''.join(sorted(s)) if s in ('rl', 'lr') else s
        wrong = [f'bar {b} has {d.feet_in(b) or "-"}, expected {v or "-"}' for b, v in want.get(n, {}).items() if sort(d.feet_in(b)) != sort(v)]
        if want:
            say(n in want and not wrong, f'{n}: feet as in expect.txt in {len(want.get(n, {})) - len(wrong)} bars {"; ".join(wrong)}')
        ts = np.arange(dance.t0, dance.t1, 1 / 60)
        L, R = d.foot('L', ts), d.foot('R', ts)
        down = (L[:, 3] < .02) & (R[:, 3] < .02)
        v = R[:, :2] - L[:, :2]
        side, dist = np.where(down, (v * right(d.heading(ts))).sum(1), 9), np.where(down, np.hypot(*v.T), 9)
        for q in d.steps:                                                       # a step that says it crosses, until the next one lands
            if any(w in q['word'] for w in ('behind', 'cross', 'front')):
                side[(ts >= q['lift']) & (ts < min([z['t'] for z in d.steps if z['t'] > q['t'] + .01] + [q['t'] + 1]) + .02)] = 9
        for val, lim, what in ((side, CROSS, 'crossed: left-right gap'), (dist, STACK, 'on top of each other:')):
            p = [f'{val[k]:.2f} ft at {dance.label(ts[i])}' for i, j, k in toes.spells(val < lim, val)]
            say(not p, f'{n}: own feet never {what} {"least %.2f ft" % val.min() if not p else ", ".join(p)}')
        long_ = [f"{m(q)} {np.hypot(*(q['p'] - q['from'])[:2]):.1f} ft" for q in d.steps if q['kind'] != 'slide' and np.hypot(*(q['p'] - q['from'])[:2]) > LONG]
        turned = [f"{m(q)} {q['toes']:+.0f}" for q in d.steps if abs(q['toes']) > TOES]
        fast = max(float(np.hypot(*np.gradient(q[:, :2], ts, axis=0).T).max()) for q in (L, R))
        say(not long_ and not turned and fast < FAST, f'{n}: steps under {LONG} ft, toes within {TOES} degrees of the body, fastest foot {fast:.0f} ft/s {" ".join(long_ + turned)}')
        seen = {}
        for q in d.steps + d.turns:
            if 'copied' in q:
                seen.setdefault(id(q['copied']), q['copied'])
        for c in seen.values():
            src = dance.who[c['who'] or n]
            h0, h1 = src.facing(dance.at(c['b0']) + 1e-6), d.facing(dance.at(c['dst']) + 1e-6)
            e = (h1 - ((-1 if c['mirror'] else 1) * h0 + c['rotate']) + 180) % 360 - 180
            say(abs(e) < 1, f"{n}: the copy of {src.name}'s bars {c['b0']}-{c['b1']} at bar {c['dst']} starts facing the same way {'' if abs(e) < 1 else f'({e:+.0f} degrees off)'}")
        g = [m(q) for q in d.steps if q['src'] == 'guess']
        print('    ', f"{n}: {len(g)} guesses{': ' + ', '.join(g) if g else ''}; {len(d.ask)} unknown stretches")
    a = floor.moved(dance)
    for k, v in toes.report(dance, False).items():
        say(not v, f'nobody steps on anybody ({k}{", with apart.json" if a else ""}): {len(v)} places {["%s+%s %s" % q[1:4] for q in v[:4]]}')


if __name__ == '__main__':
    try:
        check(Dance(sys.argv[1]))
    except TableError as e:
        sys.exit(str(e))
    print('problems:', bad)
    sys.exit(bad > 0)
