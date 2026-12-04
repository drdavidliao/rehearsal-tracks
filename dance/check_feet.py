#!/usr/bin/env python3
"""Reads a finished feet video back and compares it with the step table.

    python3 dance/check_feet.py DANCE WHO [--bars 5-8] [--speed 0.75]         the same arguments as feet.py

What should be on screen is worked out here from the table's beats, feet and turns, and looked for in the file's pixels; only
the layout (where the lane is) comes from feet.py.
1 length; 2 at every step's moment the tile on the NOW line has that foot's colour, filled for a step and hollow for a tap or kick;
3 every cue is lit at its moment, toes arrows the right way; 4 through every turn the AUDIENCE marker stands where the table says
the audience is; 5 a finished turn is gone from the lane; 6 wait, free and ask cards: there on every beat of theirs with the right
colour and the right part of the bar boxes filled, and nowhere else; 7 the sound is a 32nd note after the picture."""
import argparse, sys
import cv2, numpy as np
import feet, late_audio, render
from draw import FOOT, GREEN, YELLOW
from table import Dance, TableError

bad = 0


def say(ok, text):
    global bad
    bad += not ok
    print('ok  ' if ok else 'BAD ', text)


class Frames:
    """RGB pictures by time, decoded in order where possible"""

    def __init__(s, path, t0, speed):
        s.cap, s.n0, s.speed = cv2.VideoCapture(str(path)), render.first_frame(t0, speed), speed
        s.n, s.pos, s.im = int(s.cap.get(cv2.CAP_PROP_FRAME_COUNT)), -1, None

    def __call__(s, t):
        i = int(np.ceil(t / s.speed * render.FPS - s.n0 - 1e-6))                # the first frame at or after t
        i = min(max(i, 0), s.n - 1)
        if not s.pos <= i < s.pos + 300:
            s.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            s.pos = i - 1
        while s.pos < i:
            ok, s.im = s.cap.read()
            s.pos += 1
            if not ok:
                raise SystemExit(f'frame {s.pos} of {s.n} does not decode')
        return s.im[:, :, ::-1]


def like(px, col, tol=90):
    return np.abs(px.astype(int) - col).sum(-1) < tol


def check(dance, me, path, t0, t1, speed):
    fr = Frames(path, t0, speed)
    n = round((t1 - t0) / speed * render.FPS)
    say(abs(fr.n - n) < 2, f'{fr.n} frames, {n} wanted')
    start = t0 + 2.0                                                            # the title card has faded
    inside = lambda t: start < t < t1 - .1
    good, miss = 0, []
    steps = [q for q in me.steps if q['kind'] != 'slide' and inside(q['t'])]
    for q in steps:
        x, r = feet.tile(me, q)
        f = fr(q['t'])
        ring = np.array([f[int(feet.NOW_Y + (r + 2) * np.sin(a)), int(x + (r + 2) * np.cos(a))] for a in np.radians([50, 70, 110, 130, 230, 250, 290, 310])])
        core = f[feet.NOW_Y - r + 8:feet.NOW_Y - r + 14, x - 8:x + 8].reshape(-1, 3)
        solid = like(core, FOOT[q['foot']]).mean() > .5
        ok = solid if q['kind'] in ('step', 'hop', 'swivel') else not solid and like(ring, FOOT[q['foot']]).sum() >= 4
        good += ok
        miss += [] if ok else [f"{q['at'][0]}:{q['at'][1]:g} {q['foot']}"]
    say(good == len(steps), f'the right tile on the NOW line at its moment: {good} of {len(steps)} {miss[:8]}')
    good, miss, cues = 0, [], [q for q in me.cues if inside(q[0])]
    for t, w in cues:
        f = fr(t)
        rows = np.vstack([f[feet.NOW_Y - 16:feet.NOW_Y - 8], f[feet.NOW_Y + 8:feet.NOW_Y + 16]])
        ok = like(rows[:, feet.TURN_X - 60:feet.TURN_X + 62], YELLOW).mean() > .45
        if w in '<>':
            dark = lambda a, b: (f[feet.NOW_Y - 13:feet.NOW_Y - 5, a:b].max(2) < 90).sum()
            ok &= (dark(feet.TURN_X - 60, feet.TURN_X - 32) > dark(feet.TURN_X + 34, feet.TURN_X + 62)) == (w == '<')
        good += bool(ok)
        miss += [] if ok else [f'{dance.label(t)} {w}']
    say(good == len(cues), f'cues lit at their moment, toes arrows the right way: {good} of {len(cues)} {miss[:8]}')

    covered = lambda t: any(r['a'] <= t < r['b'] for r in (*me.free, *me.ask, *me.wait))
    off = []
    ts = [t for r in me.turns for t in np.linspace(r['a'], r['b'], 9) if inside(t) and not covered(t)]
    for t in ts:
        f = fr(t)[feet.TOP + 120:feet.H - feet.MAP - 5, :feet.FW]
        m = (f.min(2) > 236).astype(np.uint8)
        c = [q for q in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0] if 500 < cv2.contourArea(q) < 3000 and cv2.contourArea(q) / cv2.minEnclosingTriangle(q)[0] > .75]
        if not c:
            off.append((180.0, t))
            continue
        u = max(c, key=cv2.contourArea).reshape(-1, 2).mean(0) + [0, feet.TOP + 120]
        got = np.degrees(np.arctan2((u[0] - feet.CX) / 318, -(u[1] - feet.MID + 40) / 560))
        want = -float(me.facing(t))                                             # the audience as the body sees it: turned right by 90 = audience on the left
        off.append((abs((got - want + 180) % 360 - 180), t))
    worst = max(off, default=(0, 0))
    say(worst[0] < 48, f'the AUDIENCE marker through {len(me.turns)} turns, {len(ts)} moments: at most {worst[0]:.0f} degrees from the table, at {dance.label(worst[1])}')
    late = [dance.label(r['b']) for r in me.turns if r['word'] and inside(r['b'] + .25) for dt in (.04, .12)
            if not any(abs(r['b'] + dt - q[0]) < .25 for q in cues) and not any(0 < q['b'] - r['b'] - dt and q['a'] < r['b'] + dt + .1 for q in me.turns if q['word'])
            and like(fr(r['b'] + dt)[feet.NOW_Y + 12:feet.NOW_Y + 150, feet.TURN_X - 50:feet.TURN_X + 50], YELLOW, 60).any()]
    say(not late, f'a finished turn is gone from the lane {late}')

    edge = lambda t: fr(t)[feet.H - feet.MAP - 60:feet.H - feet.MAP - 30, 60:feet.FW - 60].reshape(-1, 3)
    wrong, n = [], 0
    for t, b, i in dance.beats:
        t += .2 * dance.beat_len
        if not inside(t):
            continue
        n += 1
        now = {k: next((r for r in getattr(me, k) if r['a'] <= t < r['b']), None) for k in ('free', 'ask', 'wait')}
        f = fr(t)
        seen = {'free': like(edge(t), (16, 44, 22), 24).mean() > .6, 'ask': like(edge(t), (46, 36, 10), 24).mean() > .6,
                'wait': like(f[feet.wait_box_y(False), 44:feet.FW - 44], (150, 150, 165), 40).mean() > .8}
        for k in now:
            if seen[k] != bool(now[k]):
                wrong.append(f'{b}:{i} {k} card {"shown" if seen[k] else "missing"}')
        r = now['free'] or now['wait']
        if r:
            bt = [x for x, *_ in dance.beats if r['a'] - 1e-6 <= x < r['b'] - 1e-6]
            done = sum(x <= t for x in bt) - 1
            col = YELLOW if len(bt) - done <= 4 else GREEN if now['free'] else (176, 182, 200)
            y = feet.wait_box_y(bool(now['free'])) + 17
            for x, u, w in feet.boxes(len(bt), done):
                full = like(f[y, int(x) + 5:int(x + w) - 4], col).mean()
                if abs(full - u) > .03:
                    wrong.append(f'{b}:{i} box filled {full:.2f}, not {u:.2f}')
    say(not wrong, f'cards on {n} beats: {len(wrong)} wrong {wrong[:6]}')
    ms = late_audio.lateness(path, render.sound(dance, t0, t1, speed))
    want = 1000 * render.late(dance, speed)
    say(max(abs(q - want) for q in ms) < 3, f'the sound is {np.round(ms, 1).tolist()} ms after the picture, {want:.1f} wanted')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dance'); ap.add_argument('who'); ap.add_argument('--bars'); ap.add_argument('--speed', type=float, default=1.0)
    a = ap.parse_args()
    try:
        d = Dance(a.dance)
        p = render.name(d, f"{a.who}'s feet", a.bars, a.speed)
        print(p.name)
        check(d, d.who[a.who], p, *d.span(a.bars), a.speed)
    except TableError as e:
        sys.exit(str(e))
    print('problems:', bad)
    sys.exit(bad > 0)
