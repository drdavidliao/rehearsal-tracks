#!/usr/bin/env python3
"""Reads a finished everyone-from-above video back and compares it with the step tables.

    python3 dance/check_floor.py DANCE [--bars 5-8] [--speed 0.75] [--no-apart]         the same arguments as floor.py

Where a foot should be is the table's own place (plus apart.json's small move), not what floor.py drew.
1 no shoe leaves the picture or goes under the strip; 2 at every landing the floor there has that foot's colour; 3 about half a second
before it the outline is there in that foot's colour (places another shoe covers at that moment are left out, and counted);
4 nobody steps on anybody (toes.py); 5 length, and the sound a 32nd note after the picture."""
import argparse, json, sys
import cv2, numpy as np
import check_feet, floor, late_audio, render, toes
from check_feet import say
from draw import FOOT, sole
from table import Dance, TableError, fwd, right


def check(dance, path, t0, t1, speed, apart):
    moves = json.load(open(dance.dir / 'apart.json'))['dancers'] if apart and (dance.dir / 'apart.json').exists() else {}
    if moves:
        floor.moved(dance)
    k, o = floor.frame_of(dance)
    px = lambda p: (np.atleast_2d(p) - o) * [k, -k] + [floor.W / 2, floor.FH / 2]
    ts = np.arange(dance.t0, dance.t1, 1 / 60)
    F = {(n, f): d.foot(f, ts) for n, d in dance.who.items() for f in 'LR'}
    u = np.concatenate([px(q[:, :2] + s * .55 * fwd(q[:, 2])) for q in F.values() for s in (1, -1)])
    say(u.min() > 0 and (u.max(0) < [floor.W, floor.FH]).all(), f'every shoe inside the picture: x {u[:, 0].min():.0f} to {u[:, 0].max():.0f} of {floor.W}, y {u[:, 1].min():.0f} to {u[:, 1].max():.0f} of {floor.FH}')
    jobs = []
    for n, d in dance.who.items():
        own = [q for q in d.steps if q['kind'] != 'slide']
        for q in own:
            p = np.array([q['x'], q['y']]) + (moves[n]['steps'][q['n']] if moves else 0)
            q = dict(q, place=(*p, float(d.heading(q['t'])) + q['toes']), who=n)
            before = max((z['t'] for z in own if z['foot'] == q['foot'] and z['t'] < q['t'] - 1e-6), default=-99)
            after = min((z['t'] for z in d.steps if z['foot'] == q['foot'] and z['t'] > q['t'] + 1e-6), default=999)
            if after - q['t'] > .06:
                jobs.append((q['t'] + .03, 'land', q))
            ta = max(q['t'] - .55, before + .05)
            if ta < q['t'] - .15:
                jobs.append((ta, 'ahead', q))
    jobs = sorted((j for j in jobs if t0 + 2.6 < j[0] < t1 - .05), key=lambda j: j[0])          # after the title card
    fr = check_feet.Frames(path, t0, speed)
    hue = {f: int(cv2.cvtColor(np.uint8([[FOOT[f]]]), cv2.COLOR_RGB2HSV)[0, 0, 0]) for f in 'LR'}
    res = {w: dict(ok=0, hidden=0, miss=[]) for w in ('land', 'ahead')}
    for t, what, q in jobs:
        im, c, f = fr(t), np.array(q['place'][:2]), q['foot']
        i = int(np.clip(round((t - dance.t0) * 60), 0, len(ts) - 1))
        r = res[what]
        if any(np.hypot(*(F[z][i, :2] - c)) < .45 for z in F if z != (q['who'], f)) or what == 'ahead' and np.hypot(*(F[q['who'], f][i, :2] - c)) < .35:
            r['hidden'] += 1
            continue
        if what == 'land':
            a = q['place'][2]
            pts, need = [c + g * fwd(a) + e * right(a) for g in (-.33, -.22, -.1, .28, .36) for e in (-.07, 0, .07)], 5
        else:
            pts = sole(f, q['place'], 1.10)[::6]
            need = len(pts) * (.2 if q['kind'] in ('tap', 'kick') else .35)
        hits = 0
        for x, y in px(pts).astype(int):
            z = im[max(y - 3, 0):y + 4, max(x - 3, 0):x + 4]
            if z.size:
                h = cv2.cvtColor(np.ascontiguousarray(z), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(int)
                hits += ((np.abs(h[:, 0] - hue[f]) <= 9) & (h[:, 1] > 90) & (h[:, 2] > 45)).sum() >= 4
        if hits >= need:
            r['ok'] += 1
        else:
            r['miss'].append(f"{q['who']} {q['at'][0]}:{q['at'][1]:g} {f}")
    for w, r in res.items():
        say(not r['miss'] and r['ok'] > 0, f"{'landings' if w == 'land' else 'outlines ahead'}: {r['ok']} seen in the file, {r['hidden']} under another shoe or already there, {len(r['miss'])} missing {r['miss'][:8]}")
    for w, v in toes.report(dance, False).items():
        say(not v, f'nobody steps on anybody ({w}): {len(v)} places {["%s+%s %s" % z[1:4] for z in v[:4]]}')
    n = round((t1 - t0) / speed * render.FPS)
    say(abs(fr.n - n) < 2, f'{fr.n} frames, {n} wanted')
    ms, want = late_audio.lateness(path, render.sound(dance, t0, t1, speed)), 1000 * render.late(dance, speed)
    say(max(abs(q - want) for q in ms) < 3, f'the sound is {np.round(ms, 1).tolist()} ms after the picture, {want:.1f} wanted')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dance'); ap.add_argument('--bars'); ap.add_argument('--speed', type=float, default=1.0); ap.add_argument('--no-apart', action='store_true')
    a = ap.parse_args()
    try:
        d = Dance(a.dance)
        p = render.name(d, 'Everyone from above', a.bars, a.speed)
        print(p.name)
        check(d, p, *d.span(a.bars), a.speed, not a.no_apart)
    except TableError as e:
        sys.exit(str(e))
    print('problems:', check_feet.bad)
    sys.exit(check_feet.bad > 0)
