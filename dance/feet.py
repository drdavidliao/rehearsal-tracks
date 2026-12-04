#!/usr/bin/env python3
"""One dancer's view of their own feet, for a phone held flat in front of them: the picture is fixed to the body, so the shoes
point up the screen and the floor slides and turns underneath.  Turning away from a wall or a laptop loses the screen;
this one turns with the dancer.

    python3 dance/feet.py DANCE WHO [--bars 5-8] [--speed 0.75] [--fresh]      -> DANCE/WHO's feet, TITLE....mp4
    python3 dance/feet.py DANCE WHO --still 3:1 5:2.5 OUT.png                  stills (moments, or seconds)

Camera: eyes 4.9 ft up, looking down and a little ahead at the point between the feet, turned with the body.
Left = cyan, right = orange.  Solid with a white edge = has the weight; dim = on the floor without it.
Dashed outline = where the next foot lands; "?" in it and in the lane = a guess in the table.
Lane on the right (does not turn): steps and turns slide down to the NOW line and reach it at their moment.  A turn's tile is as
tall as the turn is long and shows the way the BODY goes; a count 4 3 2 1 runs before it, and the tile drains while it happens.
The light comes from the audience's side and stays there, so it sweeps round you as you turn.
Along the bottom everyone from above, audience at the top, this dancer bright."""
import argparse, sys
import cv2, numpy as np
from PIL import Image, ImageDraw
import render
from draw import *
from table import Dance, TableError, ease, fwd, right

W, H = 1080, 1920
LANE = 290                                               # px, on the right
FW = W - LANE                                            # the floor's width on screen
CX, MID = FW // 2, 1150                                  # the point between the feet on screen
TOP, MAP = 250, 264                                      # headline, strip of everyone
NOW_Y, PX = 1370, 385.0                                  # the NOW line; lane px per second
FOCAL, CAM = 985.0, np.array([0, -.75, 4.9])
LOOK = np.array([0, .55, 0.0]) - CAM
LOOK /= np.linalg.norm(LOOK)
UP = np.cross([1.0, 0, 0], LOOK)
LX = W - LANE                                            # the lane's left edge
TURN_X = LX + 212
AHEAD = 1.7                                              # s: outlines and turn arrows appear this long before
Q = 4                                                    # the light is computed at a quarter of the size
_xs, _ys = np.meshgrid((np.arange(FW // Q + 1) + .5) * Q, (np.arange(H // Q) + .5) * Q)
_r = LOOK + ((_xs - CX) / FOCAL)[..., None] * np.array([1., 0, 0]) - ((_ys - MID) / FOCAL)[..., None] * UP
_k = CAM[2] / np.maximum(-_r[..., 2], .05)
FLOOR = np.stack([CAM[0] + _k * _r[..., 0], CAM[1] + _k * _r[..., 1]], -1)          # body x, y of the floor at each of those pixels
LIT, UNLIT = np.array([112, 106, 98.]), np.array([17, 17, 25.])
SHOUT = lambda s: s.split()[0].strip(',:').isupper()     # headlines that start in capitals are yellow


class View:
    """the camera at one moment: room feet -> screen"""

    def __init__(s, me, t):
        s.c, h = me.centre(t), float(me.heading(t))
        s.h, s.M = h, np.stack([right(h), fwd(h)], 1)    # room -> (right, ahead)

    def body(s, p):
        return (np.atleast_2d(p) - s.c) @ s.M

    def px_body(s, b, z=0.0):
        b = np.atleast_2d(b)
        v = np.column_stack([b, np.broadcast_to(z, len(b))]) - CAM
        d = np.maximum(v @ LOOK, .05)
        return np.column_stack([CX + FOCAL * v[:, 0] / d, MID - FOCAL * (v @ UP) / d])

    def px(s, p, z=0.0):
        return s.px_body(s.body(p), z)


def tile(me, q):
    """a step's circle in the lane: centre x, radius.  Both feet at once stand side by side; quick steps are smaller."""
    if q['kind'] in ('hop', 'swivel'):
        return LX + (44 if q['foot'] == 'L' else 100), 25
    quick = any(o is not q and abs(o['t'] - q['t']) < .33 for o in me.steps if o['kind'] != 'slide')
    return LX + 102, 28 if quick else 40 if q['kind'] == 'step' else 34


def marker(me, t, room_angle=0.0):
    """where the marker for a direction in the room sits: on an ellipse round the feet, kept on the floor part of the screen"""
    b = np.radians(room_angle - float(me.heading(t)))
    o = np.array([CX, MID + 0.0])
    e = np.array([o[0] + 318 * np.sin(b), np.clip(o[1] - 40 - 560 * np.cos(b), TOP + 230, H - MAP - 70)])
    if e[0] > 590 and abs(e[1] - NOW_Y) < 110:           # clear of the word NOW
        e[1] = NOW_Y - 110 if e[1] < NOW_Y else NOW_Y + 110
    n = np.array([318 * np.sin(b), -560 * np.cos(b)])
    return e, n / np.linalg.norm(n)


def wait_state(me, dance, t):
    """the wait or free stretch at t -> (its record, its beats, beats left counting this one, fraction gone)"""
    r = next((r for r in (*me.wait, *me.free) if r['a'] <= t < r['b']), None)
    if r:
        bt = dance.beat_t[(dance.beat_t >= r['a'] - 1e-6) & (dance.beat_t < r['b'] - 1e-6)]
        return r, bt, int((bt > t).sum()) + 1, (t - r['a']) / (r['b'] - r['a'])


class Scene:
    size = (W, H)

    def __init__(s, folder, who, t0=None, tables=None):
        s.dance = Dance(folder, tables)
        if who not in s.dance.who:
            raise TableError(f'no dancer {who}; there are {", ".join(s.dance.names)}')
        s.me = s.dance.who[who]
        s.others = [d for n, d in s.dance.who.items() if n != who]
        s.t0 = s.dance.t0 if t0 is None else t0
        s.card_end = s.t0 + 1.6
        s.tiles = {id(q): tile(s.me, q) for q in s.me.steps}
        e = np.concatenate([np.concatenate([d.foot(f, np.arange(s.dance.t0, s.dance.t1, .1))[:, :2] for f in 'LR']) for d in s.dance.who.values()])
        lo, hi = e.min(0) - .8, e.max(0) + .8
        s.map_k = min((MAP - 12) / (hi - lo)[1], (W - 260) / (hi - lo)[0])
        s.map_o = (lo + hi) / 2

    def motion(s, ts):
        return np.concatenate([np.column_stack([d.foot('L', ts), d.foot('R', ts), d.heading(ts)]) for d in s.dance.who.values()], 1)

    # ---- the floor
    def floor(s, v, people):
        w = FLOOR @ v.M.T + v.c
        X, Y = w[..., 0], w[..., 1]
        b = .04 + .96 / (1 + np.exp((v.c[1] - Y + .35) / .95))                  # bright towards the audience
        sh = np.zeros_like(X)
        c01 = lambda e: np.clip(e, 0, 1)
        for feet in people:                                                     # shadows fall upstage: two legs that join into a body
            c = feet.mean(0)
            for f in feet:
                u = f[1] - Y
                xc = f[0] + (c[0] + .45 * (f[0] - c[0]) - f[0]) * c01(u / 2.2)
                sh = np.maximum(sh, c01((.23 + .03 * u - np.abs(X - xc)) / .10 + .5) * (u > -.05) * c01(1.25 - u / 4))
            u = c[1] - Y
            sh = np.maximum(sh, c01((.62 - np.abs(X - c[0])) / .16 + .5) * c01((u - 1.9) / .3) * c01((6 - u) / 3))
        im = UNLIT + (LIT - UNLIT) * (b * (1 - .78 * sh))[..., None]
        return cv2.resize(im.astype(np.float32), ((FW // Q + 1) * Q, H), interpolation=cv2.INTER_LINEAR)[:, :FW]

    def shoe(s, im, v, f, q, col=None, up=0.0):
        """the shoe at q = x, y, angle, height, weight; up = heel in the air, weight on the ball"""
        col, z, w = col or FOOT[f], q[3], q[4]
        rise = lambda y: z + up * .85 * np.maximum(0, .18 - y)
        if z > .01 or up > .01:
            poly(im, v.px(sole(f, q)), (0, 0, 0), .5)                           # its shadow on the floor
        a = 1.0 if w > .6 else .75 if w > .3 else .42
        base, top = v.px(sole(f, q, 1.05), rise(SOLE[:, 1])), v.px(sole(f, q, .90), rise(SOLE[:, 1]) + .16)
        poly(im, base, mix(col, a * .45)); poly(im, top, mix(col, a))
        line(im, base, (16, 16, 18), 4, True)
        if w > .6:
            p = sole(f, q, 1.05)                                                # the edge towards the audience shines
            d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
            n = np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
            n = n if ((p - p.mean(0)) * n).sum() > 0 else -n
            for i in np.nonzero(n[:, 1] > .35)[0]:
                line(im, base[[i, (i + 1) % len(p)]], (255, 246, 235), 8)
            line(im, base, (245, 245, 250), 3, True)
        for y in (.02, .11, .20):                                               # laces
            line(im, v.px(on_foot(q, [(-.07, y), (.07, y)], f), rise(np.array([y, y])) + .17), mix((26, 20, 20) if a > .5 else (100, 90, 90), 1), 5)

    # ---- one picture
    def frame(s, t):
        me, dance = s.me, s.dance
        v = View(me, t)
        im = np.zeros((H, W, 3), np.uint8)
        mine = {f: me.foot(f, t) for f in 'LR'}
        theirs = {d.name: {f: d.foot(f, t) for f in 'LR'} for d in s.others}
        im[:, :FW] = s.floor(v, [np.array([q['L'][:2], q['R'][:2]]) for q in (mine, *theirs.values())])
        x0, y0 = np.floor(v.c)
        for i in np.arange(-26, 27) + x0:                                       # boards run towards the audience: no cross lines, a calmer picture when it turns
            b = v.body(np.column_stack([np.full(157, i), np.linspace(y0 - 26, y0 + 26, 157)]))
            b = b[b[:, 1] > -3]
            if len(b) > 1:
                line(im, v.px_body(b), (36, 29, 30), 3)
        for q in theirs.values():
            for f in 'LR':
                s.shoe(im, v, f, [*q[f][:4], .4], (182, 168, 170))
        for q in me.steps:                                                      # the last prints, fading
            if 0 < t - q['t'] < 1.5 and q['kind'] != 'slide':
                poly(im, v.px(sole(q['foot'], q['p'])), mix(FOOT[q['foot']], 1), .20 * (1 - (t - q['t']) / 1.5))
        ahead = [q for q in me.steps if q['t'] > t and q['kind'] != 'slide'][:2]
        for j, q in reversed(list(enumerate(ahead))):
            if q['t'] - t < AHEAD:
                dashed(im, v.px(sole(q['foot'], q['p'], 1.12), q['z']), mix(FOOT[q['foot']], (.95, .4)[j]), (7, 4)[j])
        for f in sorted('LR', key=lambda f: mine[f][3]):
            s.shoe(im, v, f, mine[f], up=me.heel_up(f, t))
        pil = Image.fromarray(im)
        d = ImageDraw.Draw(pil, 'RGBA')
        for q in ahead:
            if q['src'] == 'guess' and q['t'] - t < AHEAD and q is ahead[0]:
                u = v.px([q['p'][:2]])[0]
                mid(d, u[0], u[1] - 36, '?', font(60), WHITE)
        s.ring(d, v, t)
        s.bearings(d, v, t, theirs)
        s.wait_card(d, t)
        s.ask_card(d, t)
        s.lane(d, t)
        s.headline(d, t)
        s.countdown(d, t)
        s.everyone(pil, d, t, {me.name: mine, **theirs})
        if t < s.card_end + .3:
            pil = Image.blend(pil, s.title(), 1 - float(ease((t - s.card_end) / .3)))
        return np.asarray(pil)

    def ring(s, d, v, t):
        """round the feet: the way the body turns next, draining while it turns; the path itself for a walk round somebody"""
        r = next((r for r in s.me.turns if r['word'] and r['a'] - AHEAD < t < r['b']), None)
        if not r:
            return
        col = mix(YELLOW, 1 if t >= r['a'] else .75 * float(ease((t - r['a'] + AHEAD) / 1.2)), (68, 64, 62))          # mixed and not see-through: the line's joints would show
        if r['path']:
            p = v.px(s.me.centre(np.linspace(max(t, r['a']), r['b'], 60)))
            if np.linalg.norm(np.diff(p, axis=0), axis=1).sum() < 60:
                return
        else:
            left = 1 - np.clip((t - r['a']) / (r['b'] - r['a']), 0, 1)
            a = np.radians(np.linspace(0, np.clip(r['deg'], -340, 340) * .83, 80))[int((1 - left) * 70):]
            p = v.px_body(np.column_stack([1.75 * np.sin(a), 1.75 * np.cos(a)]))
        d.line([tuple(q) for q in p], fill=col, width=16, joint='curve')
        d.polygon([tuple(q) for q in arrow_head(p, 46, .7)], fill=col)

    def bearings(s, d, v, t, theirs):
        """AUDIENCE and the partner always on screen, at the edge if need be; everyone else named beside their shoes, never over anything"""
        f, boxes = font(30), [(FW - 110, NOW_Y - 30, FW, NOW_Y + 30)]
        clash = lambda b: any(b[0] < c[2] and b[2] > c[0] and b[1] < c[3] and b[3] > c[1] for c in boxes)

        def label(x, y, text, col):
            w = d.textlength(text, font=f)
            x = float(np.clip(x - w / 2, 14, FW - w - 14))
            return (x - 8, y - 2, x + w + 8, y + 38), lambda: (d.rounded_rectangle((x - 8, y - 2, x + w + 8, y + 38), 8, fill=DARK + (235,)), d.text((x, y), text, font=f, fill=col))

        def edge(angle, text, col):
            e, n = marker(s.me, t, angle)
            m = np.array([-n[1], n[0]])
            for k in (0, -105, 105, -210, 210):                                 # the second marker moves away from the first
                g = e + [0, k]
                b, put = label(g[0], g[1] + 30 if n[1] < .35 else g[1] - 68, text, col)
                whole = (min(b[0], g[0] - 30), min(b[1], g[1] - 42), max(b[2], g[0] + 30), max(b[3], g[1] + 42))
                if not clash(whole):
                    break
            d.polygon([tuple(g + n * 40), tuple(g + m * 26 - n * 4), tuple(g - m * 26 - n * 4)], fill=col)
            put(); boxes.append(whole)
        edge(0, 'AUDIENCE', (255, 255, 255))
        p = s.me.partner(t)
        for n, q in sorted(theirs.items(), key=lambda z: z[0] != p):
            c = (q['L'][:2] + q['R'][:2]) / 2
            b, u = v.body(c)[0], v.px(c)[0]
            inside = b[1] > -1.6 and 60 < u[0] < FW - 60 and 430 < u[1] < H - MAP - 60
            col = (210, 206, 222) if n == p else (170, 166, 182)
            if inside:
                for y in (u[1] - 135, u[1] + 80, u[1] - 185, u[1] + 130, u[1] - 235, u[1] + 180):
                    box, put = label(u[0], y, n, col)
                    if TOP + 20 < y < H - MAP - 50 and not clash(box):
                        put(); boxes.append(box)
                        break
            elif n == p:
                w = c - v.c
                edge(float(np.degrees(np.arctan2(w[0], w[1]))), n, col)

    # ---- cards over the floor
    def big_count(s, d, x, y, left, age, col):
        f = font(285 if age < .12 else 250)                                     # it jumps a little on each beat
        mid(d, x, y - f.size * .62, str(left), f, col)

    def wait_card(s, d, t):
        got = wait_state(s.me, s.dance, t)
        if not got:
            return
        r, bt, left, gone = got
        free, done = r['kind'] == 'free', len(bt) - left
        col = YELLOW if left <= 4 else GREEN if free else (176, 182, 200)
        y0, y1 = (TOP, H - MAP) if free else (TOP + 20, 905)                    # free covers the floor; waiting leaves the parked feet in view
        text = r['text'] + [''] * 3
        d.rectangle((0, y0, FW, y1), fill=(16, 44, 22) if free else (20, 20, 27))
        if free:
            d.rectangle((6, y0 + 6, FW - 7, y1 - 8), outline=col, width=12)
        k = 270 if free else 0
        mid(d, FW / 2, y0 + 22 + k * 3 // 4, text[0], fit(d, text[0], FW - 60, (76, 68, 60, 50)), GREEN if free else (176, 182, 200))
        mid(d, FW / 2, y0 + (325 if free else 112), text[1], font(44), (225, 225, 232))
        cx, top, hh, hw = 190, y0 + 185 + k, 165, 105                           # an hourglass
        m, bot, f = top + hh, top + 2 * hh, np.sqrt(1 - gone)
        d.polygon([(cx - hw * f, m - hh * f), (cx + hw * f, m - hh * f), (cx, m)], fill=col)
        d.polygon([(cx - hw * f, m + hh * f), (cx + hw * f, m + hh * f), (cx + hw, bot), (cx - hw, bot)], fill=col)
        for q in ([(cx - hw, top), (cx + hw, top), (cx, m)], [(cx, m), (cx + hw, bot), (cx - hw, bot)]):
            d.line([*q, q[0]], fill=WHITE, width=6, joint='curve')
        s.big_count(d, 530, top + 130, left, t - bt[done], col)
        mid(d, 530, top + 268, text[2] if left <= 4 and text[2] else 'beats left', font(44) if len(text[2]) < 16 or left > 4 else font(34), col)
        for x, u, w in boxes(len(bt), done):
            y = wait_box_y(free)
            if u:
                d.rectangle((x, y, x + w * u, y + 34), fill=col)
            d.rectangle((x, y, x + w, y + 34), outline=(150, 150, 165), width=3)

    def ask_card(s, d, t):
        """bars nobody can answer yet: the question and a count, no invented steps"""
        r = next((r for r in s.me.ask if r['a'] <= t < r['b']), None)
        if not r:
            return
        bt = s.dance.beat_t[(s.dance.beat_t >= r['a'] - 1e-6) & (s.dance.beat_t < r['b'] - 1e-6)]
        left = int((bt > t).sum()) + 1
        d.rectangle((0, TOP, FW, H - MAP), fill=(46, 36, 10))
        d.rectangle((6, TOP + 6, FW - 7, H - MAP - 8), outline=YELLOW, width=12)
        mid(d, FW / 2, 330, r['text'][0], fit(d, r['text'][0], FW - 80, (120, 100, 80)), YELLOW)
        mid(d, FW / 2, 490, 'not known yet', font(34), (215, 200, 150))
        for i, q in enumerate(wrap(d, ' '.join(r['text'][1:]), font(44), FW - 100)):
            mid(d, FW / 2, 600 + 62 * i, q, font(44), WHITE)
        s.big_count(d, FW / 2, 1130, left, t - bt[len(bt) - left], YELLOW)
        mid(d, FW / 2, 1270, 'beats left', font(44), YELLOW)

    # ---- the lane
    def lane(s, d, t):
        me, dance = s.me, s.dance
        d.rectangle((LX, 0, W, H), fill=PANEL + (242,))
        d.line((LX, 0, LX, H), fill=(70, 68, 80), width=3)
        Y = lambda tt: NOW_Y - (tt - t) * PX
        for x, b, i in dance.beats:
            y = Y(x)
            if TOP < y < NOW_Y + 190:
                d.line((LX + 4, y, W, y), fill=(86, 84, 98) if i == 1 else (46, 45, 54), width=4 if i == 1 else 2)
                if i == 1:
                    busy = any(abs(x - c) < .05 for c, _ in me.cues) or any(r['a'] - .02 < x < r['b'] for r in me.turns if r['word'])
                    q = f'bar {b}'
                    d.text((LX + 8 if busy else W - 12 - d.textlength(q, font=font(26)), y - (32 if not busy else 62)), q, font=font(26), fill=(130, 128, 142))
        for r in (*me.wait, *me.free, *me.ask):                                 # a long bar with the beat numbers on it
            y1, y0 = min(Y(r['a']), NOW_Y if r['a'] <= t else 1e9), max(Y(r['b']), TOP)
            if y1 < TOP or t > r['b']:
                continue
            c, fill = {'free': (GREEN, (28, 92, 34)), 'wait': ((176, 182, 200), (52, 54, 66)), 'ask': (YELLOW, (96, 78, 18))}[r['kind']]
            d.rounded_rectangle((LX + 42, y0, W - 88, max(y1, y0 + 1)), 14, fill=fill, outline=c, width=4)
            for x, b, i in dance.beats:
                if r['a'] - 1e-6 <= x < r['b'] - 1e-6 and TOP + 30 < Y(x) < NOW_Y + 20:
                    up = 26 if i == 1 else 0                                    # beat 1 sits inside the bar's lower end
                    mid(d, LX + 74, Y(x) - 24 - up, str(i), font(40), WHITE if i == 1 else c)
                    if i == 1:
                        mid(d, LX + 148, Y(x) - 18 - up, {'free': 'FREE', 'wait': 'WAIT', 'ask': 'ASK'}[r['kind']], font(28), c)
        for r in me.turns:
            if not r['word']:
                continue
            y1, y0 = Y(r['a']), Y(r['b'])
            if y1 < 200 or t > r['b']:
                continue
            on = r['a'] <= t
            y1 = min(y1, NOW_Y) if on else y1
            d.rounded_rectangle((TURN_X - 66, y0, TURN_X + 66, max(y1, y0 + 8)), 18, fill=YELLOW, outline=YELLOW, width=4)
            if y1 - y0 > 110:
                ink, cy, full = (24, 22, 16), (y0 + y1) / 2, y1 - y0 > 200
                turn_arrow(d, TURN_X, cy - (46 if full else 8), 44 if full else 28, r['deg'], ink, 11 if full else 8)
                for k, (q, z) in enumerate([(f"{abs(r['deg']):g}°", 44), (r['word'], 30)] if full else [(r['word'], 26)]):
                    mid(d, TURN_X, cy + (24 if full else 30) + 50 * k, q, fit(d, q, 124, (z, 24, 20)), ink)
        for q in me.steps:
            y = Y(q['t'])
            if q['kind'] == 'slide' or not TOP - 20 < y < NOW_Y + 150 or t - q['t'] > .3:
                continue
            hit = -.12 < t - q['t'] < .2
            x, r = s.tiles[id(q)]
            c, solid = FOOT[q['foot']], q['kind'] not in ('tap', 'kick')
            f = font(44 if r > 30 else 34)
            r += 6 if hit else 0
            d.ellipse((x - r, y - r, x + r, y + r), fill=c if solid else PANEL, outline=c if not solid else WHITE if hit else None, width=7 if not solid else 6 if hit else 0)
            mid(d, x, y - f.size * .58, q['foot'], f, (20, 18, 22) if solid else c)
            if q['kind'] not in ('hop', 'swivel'):
                w = 'KICK' if q['kind'] == 'kick' else q['word']
                mid(d, x - 12, y + r, w, fit(d, w, 128, (28, 24, 20)), c)
            if q['src'] == 'guess':
                d.text((x - r - 26, y - 46), '?', font=font(48), fill=WHITE)
        for tc, w in me.cues:
            y = Y(tc)
            if not TOP - 20 < y < NOW_Y + 150 or t - tc > .3:
                continue
            hit = -.12 < t - tc < .2
            on = hit or w in '<>'
            d.rounded_rectangle((TURN_X - 66, y - 22, TURN_X + 68, y + 22), 12, fill=YELLOW if on else PANEL, outline=WHITE if hit else YELLOW, width=4 if hit else 3)
            ink = (24, 22, 16) if on else YELLOW
            if w in '<>':
                g, cx = (-1 if w == '<' else 1), TURN_X + 1
                d.polygon([(cx + g * 58, y), (cx + g * 36, y - 15), (cx + g * 36, y + 15)], fill=ink)
                mid(d, cx - g * 12, y - 18, 'toes', font(28), ink)
            else:
                f = fit(d, w, 120, (30, 26, 22, 18))
                mid(d, TURN_X + 1, y - f.size * .6, w, f, ink)
        d.rectangle((LX, NOW_Y - 4, W, NOW_Y + 4), fill=(255, 255, 255))
        d.text((LX - 92, NOW_Y - 22), 'NOW', font=font(38), fill=(255, 255, 255))

    def headline(s, d, t):
        d.rectangle((0, 0, W, TOP), fill=PANEL)
        g = next((r for r in s.me.do if r['a'] <= t < r['b']), None)
        n = next((r for r in s.me.do if r['a'] > t), None)
        x1 = W - 24 - 236
        if g:
            d.text((36, 28), g['text'][0], font=fit(d, g['text'][0], x1 - 60, (80, 70, 60, 50, 40)), fill=YELLOW if SHOUT(g['text'][0]) else WHITE)
        if n:
            q = 'next: ' + n['text'][0]
            d.text((36, 130), q, font=fit(d, q, x1 - 60, (46, 40, 34, 28)), fill=YELLOW if SHOUT(n['text'][0]) else (150, 148, 162))
        bar, beat = s.dance.where(t)
        if beat:
            d.text((36, 196), f'bar {bar}  beat {beat}', font=font(32), fill=(130, 128, 142))
        name = s.me.name
        d.rounded_rectangle((x1, 24, W - 24, 160), 20, fill=WHITE)
        mid(d, (x1 + W - 24) / 2, 30, name, fit(d, name, 210, (64, 50, 40, 30)), (20, 18, 24))
        mid(d, (x1 + W - 24) / 2, 108, 'feet', font(36), (80, 78, 92))

    def countdown(s, d, t):
        """4 3 2 1 in beats before every turn with a word and every count line"""
        if any(r['a'] <= t < r['b'] for r in (*s.me.ask, *[q for q in s.me.turns if q['word']])):
            return                                                              # not "turn left" in the middle of a right turn
        for t1, lab in sorted([(r['a'], r['word'].lower() + (' right' if r['deg'] > 0 else ' left')) for r in s.me.turns if r['word']] + s.me.counts):
            b = s.dance.beat_t[s.dance.beat_t < t1 - .02][-4:]
            if len(b) and b[0] <= t < t1:
                d.rounded_rectangle((36, 285, 286, 475), 26, fill=PANEL + (225,), outline=YELLOW, width=5)
                mid(d, 161, 285, str(len(b) - int((b <= t + 1e-6).sum()) + 1), font(120), YELLOW)
                mid(d, 161, 422, lab, fit(d, lab, 230, (34, 28, 22)), YELLOW)
                return

    def everyone(s, pil, d, t, feet):
        """the strip along the bottom: all dancers from above"""
        y0 = H - MAP
        d.rectangle((0, y0, W, H), fill=DARK)
        im = np.array(pil.crop((0, y0, W, H)))
        px = lambda p: (np.atleast_2d(p) - s.map_o) * [s.map_k, -s.map_k] + [(W - 220) / 2, MAP / 2]
        for n, q in feet.items():
            w, mine = s.dance.who[n], n == s.me.name
            c, a = w.centre(t), float(w.heading(t))
            poly(im, px(circle(c, .72)), w.colour, .85 if mine else .28)
            poly(im, px([c + 1.15 * fwd(a), c + .74 * fwd(a) + .28 * right(a), c + .74 * fwd(a) - .28 * right(a)]), w.colour, 1 if mine else .5)
            for f in 'LR':
                poly(im, px(sole(f, q[f], 1.1)), FOOT[f] if mine else mix(FOOT[f], .55))
            if mine:
                line(im, px(circle(c, .86)), YELLOW, 4, True)
        pil.paste(Image.fromarray(im), (0, y0))
        d.line((0, y0, W, y0), fill=(110, 108, 122), width=3)
        for n in feet:
            u = px(s.dance.who[n].centre(t))[0] + [0, y0]
            f = font(26)
            d.text((u[0] + .95 * s.map_k + 6, u[1] - 14), n, font=f, fill=YELLOW if n == s.me.name else (190, 188, 202))
        x = (W - 220) / 2
        mid(d, x, y0 + 6, 'audience', font(24), (150, 148, 162))
        for g in (x - 66, x + 66):
            d.polygon([(g - 10, y0 + 26), (g + 10, y0 + 26), (g, y0 + 11)], fill=(150, 148, 162))
        for i, (q, c) in enumerate((('everyone', WHITE), ('from above', (150, 148, 162)), ('step sizes are', (110, 108, 122)), ('approximate', (110, 108, 122)))):
            d.text((W - 205, y0 + 40 + 40 * i), q, font=font(28), fill=c)

    def title(s):
        """first second and a half: whose video this is (the first frame is also the file's thumbnail)"""
        c = Image.new('RGB', (W, H), PANEL)
        e = ImageDraw.Draw(c)
        mid(e, W / 2, 430, s.me.name, fit(e, s.me.name, W - 120, (220, 170, 120, 80)), WHITE)
        mid(e, W / 2, 710, 'feet', font(120), (170, 168, 182))
        mid(e, W / 2, 930, s.dance.title, fit(e, s.dance.title, W - 120, (64, 50, 40)), YELLOW)
        for i, (q, *no) in enumerate(s.me.cards):
            mid(e, W / 2, 1120 + 68 * i, q, fit(e, q, W - 100, (46, 40, 34, 28)), PINK if no else WHITE)
        mid(e, W / 2, 1500, 'Hold the phone flat, like a tray, and turn it with you', font(36), (150, 148, 162))
        return c


def wait_box_y(free):
    return TOP + 185 + 270 + 330 + 70 if free else TOP + 20 + 185 + 330 + 34


def boxes(beats, done):
    """one box a bar of four, a quarter filled per beat: (x, filled 0..1, width)"""
    n, gap = int(np.ceil(beats / 4)), 12
    w = (FW - 80 - gap * (n - 1)) / n
    return [(40 + i * (w + gap), float(np.clip((done + 1) / 4 - i, 0, 1)), w) for i in range(n)]


def wrap(d, s, f, width):
    out = ['']
    for w in s.split():
        if d.textlength(f'{out[-1]} {w}', font=f) > width and out[-1]:
            out.append('')
        out[-1] = f'{out[-1]} {w}'.strip()
    return out


def turn_arrow(d, cx, cy, r, deg, col, w):
    """circular arrow, clockwise = the body turns right as seen looking down"""
    s = 1 if deg > 0 else -1
    a = np.radians(-90 + s * 35) + s * np.radians(np.linspace(0, 285, 60))
    p = np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])
    d.line([tuple(q) for q in p], fill=col, width=w, joint='curve')
    d.polygon([tuple(q) for q in arrow_head(p, 2.3 * w, .8)], fill=col)


def moment(dance, s):
    return dance.at(*map(float, s.split(':'))) if ':' in s else float(s)


def main():
    ap = argparse.ArgumentParser(description='one dancer\'s own feet, seen from above')
    ap.add_argument('dance'); ap.add_argument('who')
    ap.add_argument('--bars'); ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--still', nargs='+', metavar='T', help='moments, then OUT.png'); ap.add_argument('--fresh', action='store_true')
    a = ap.parse_args()
    dance = Dance(a.dance)
    if a.still:
        return render.stills(Scene(a.dance, a.who), [moment(dance, q) for q in a.still[:-1]], a.still[-1])
    t0, t1 = dance.span(a.bars)
    Scene(a.dance, a.who)                                                       # a wrong name fails here, not in eight workers
    render.render(Scene, (a.dance, a.who, t0), dance, f'feet {a.who}', render.name(dance, f"{a.who}'s feet", a.bars, a.speed), t0, t1, a.speed, a.fresh)


if __name__ == '__main__':
    try:
        main()
    except TableError as e:
        sys.exit(str(e))
