#!/usr/bin/env python3
"""Everyone's feet on one floor that never moves or turns, from straight above.  Life size when projected on a real floor.

    python3 dance/floor.py DANCE [--bars 5-8] [--speed 0.75] [--fresh]      -> DANCE/Everyone from above, TITLE....mp4
    python3 dance/floor.py DANCE --still 3:1 5:2.5 OUT.png                  stills (moments, or seconds)

Audience at the top, so a dancer facing the audience has their own right on the right of the picture (not mirrored).
Left = cyan, right = orange, as in the feet videos.  Solid with a white edge = has the weight; dim = on the floor without it.
Where a foot lands next: an outline that appears 1.25 s ahead and fills from the middle, full on the beat.  A tap or kick stays
hollow and dashed.  "?" = a guess in the table.
Yellow arc round a dancer: the way the body turns next; it drains while the turn happens.  A line in the dancer's colour: the
path, for a walk round somebody (turn ... path).
Scale: the picture is [room] width_ft wide (fitted to the dancers when that is missing); the first frame has a square of up to 5 ft to
measure with a tape on a projected floor.
apart.json, when apart.py has written one, moves landings a little so that nobody steps on anybody; the feet videos keep the
tables' own places.  --no-apart leaves it out."""
import argparse, json, sys
import cv2, numpy as np
from PIL import Image, ImageDraw
import render
from draw import *
from feet import SHOUT, moment
from table import Dance, TableError, ease, fwd, right

W, H, STRIP = 1920, 1080, 162
FH = H - STRIP                                           # the floor's height on screen
BG, GREY = (12, 12, 15), (150, 148, 162)
AHEAD, FILL = 1.25, .82                                  # s before a landing: the outline appears, starts to fill


def moved(dance):
    """apply apart.json to a dance's tables"""
    f = dance.dir / 'apart.json'
    if not f.exists():
        return False
    M = json.load(open(f))
    for n, d in dance.who.items():
        m = M['dancers'].get(n, {})
        if len(m.get('steps', [])) != len(d.steps) or M['sums'].get(n) != table_sum(d):
            raise TableError(f'{n}\'s steps have changed since apart.json was made: run apart.py again')
        for f_ in 'LR':
            d.first[f_] = d.first[f_] + [*m['start'][f_], 0]
        last = dict(d.first)
        for q, o in zip(d.steps, m['steps']):
            q['p'] = q['p'] + [*o, 0]
            q['from'] = last[q['foot']]
            last[q['foot']] = q['p']
        for f_ in 'LR':
            d._f[f_] = (np.array([d.first[f_]] + [q['p'] for q in d.steps if q['foot'] == f_]), *d._f[f_][1:])
        g = (d.foot('L', d._hg)[:, :2] + d.foot('R', d._hg)[:, :2]) / 2
        k = np.exp(-.5 * (np.arange(-120, 121) / 240 / .16) ** 2)
        d._c = np.stack([np.convolve(np.pad(g[:, i], 120, 'edge'), k / k.sum(), 'valid') for i in (0, 1)], 1)
    return True


def table_sum(d):
    import hashlib
    return hashlib.sha1(json.dumps([[q['t'], q['foot'], q['kind'], *map(float, (q['x'], q['y'], q['toes']))] for q in d.steps] + [[r['a'], r['b'], r['deg']] for r in d.turns]).encode()).hexdigest()[:12]


def frame_of(dance):
    """the picture's scale and place: px per foot, room point at the middle of the floor"""
    r = dance.conf.get('room', {})
    e = np.concatenate([d.foot(f, np.arange(dance.t0, dance.t1, .05))[:, :2] for d in dance.who.values() for f in 'LR'])
    lo, hi = e.min(0) - [.7, 1.5], e.max(0) + [.7, 1.1]
    k = W / r['width_ft'] if 'width_ft' in r else min(W / (hi - lo)[0], FH / (hi - lo)[1])
    return k, np.array(r.get('middle', (lo + hi) / 2), float)


class Scene:
    size = (W, H)

    def __init__(s, folder, t0=None, apart=True, tables=None, only=None, fh=FH, width=W, view=None):
        s.dance = Dance(folder, tables)
        if apart:
            moved(s.dance)
        s.names = only or s.dance.names
        s.who = {n: s.dance.who[n] for n in s.names}
        s.k, s.o = view or frame_of(s.dance)
        s.w, s.fh = width, fh
        s.t0 = s.dance.t0 if t0 is None else t0
        s.card_end = s.t0 + 2.2
        s.base = np.zeros((fh, width, 3), np.uint8)
        s.base[:] = BG
        a, b = s.room([[0, fh], [width, 0]])
        for x in range(int(np.ceil(a[0])), int(b[0]) + 1):                      # a dot every foot: travel is readable, the projector stays dark
            for y in range(int(np.ceil(a[1])), int(b[1]) + 1):
                u = s.px([[x, y]])[0]
                cv2.circle(s.base, tuple(int(round(v * 16)) for v in u), 30, (70, 60, 62), -1, cv2.LINE_AA, 4)
        s._labels()

    def px(s, p):
        return (np.atleast_2d(p) - s.o) * [s.k, -s.k] + [s.w / 2, s.fh / 2]

    def room(s, u):
        return (np.atleast_2d(u) - [s.w / 2, s.fh / 2]) / [s.k, -s.k] + s.o

    def motion(s, ts):
        return np.concatenate([np.column_stack([d.foot('L', ts), d.foot('R', ts), d.heading(ts)]) for d in s.who.values()], 1)

    def _labels(s):
        """names: just clear of the dancer's own feet, behind (upstage, -1) or before them (+1), whichever is free of everyone else.
        Decided for the whole video, so that a name stays put and fades across rather than jump."""
        g = s.g = np.arange(s.dance.t0, s.dance.t1, 1 / 30)
        C = {n: d.centre(g) for n, d in s.who.items()}
        n = len(g)
        hold = lambda v: np.convolve(np.pad(np.lib.stride_tricks.sliding_window_view(np.pad(v, 25, 'edge'), 51).max(1), 15, 'edge'), np.ones(31) / 31, 'valid')
        s.side, s.off = {}, {}
        for w, d in s.who.items():
            q = np.stack([d.foot(f, g) for f in 'LR'])
            r = np.abs(np.cos(np.radians(q[..., 2]))) * .5 + .16
            arc = np.any([(g > t['a'] - AHEAD) & (g < t['b'] + .1) for t in d.turns if t['word'] and not t['path']] or [np.zeros(n, bool)], 0)
            near = np.where(arc, 1.3, .95)
            s.off[w] = {1: hold(np.maximum((q[..., 1] + r).max(0) - C[w][:, 1], near)) + .27, -1: hold(np.maximum(C[w][:, 1] - (q[..., 1] - r).min(0), near)) + .27}
        lo, hi = s.room([[0, s.fh], [0, 0]])[:, 1]
        for w in s.who:
            cost = {}
            for i in (1, -1):
                y = C[w][:, 1] + i * s.off[w][i]
                cost[i] = sum((np.maximum(0, 1.15 - np.abs(C[k][:, 1] - y)) * np.maximum(0, 1.45 - np.abs(C[k][:, 0] - C[w][:, 0])) for k in s.who if k != w), np.zeros(n)) + 3 * ((y < lo + .25) | (y > hi - .75))
            want, o, cur = np.convolve(np.pad(cost[-1] - cost[1], 15, 'edge'), np.ones(31) / 31, 'valid'), np.zeros(n), -1
            for i in range(n):
                cur = 1 if want[i] > .12 else -1 if want[i] < -.12 or np.abs(want[i:i + 30]).max() < 1e-9 else cur
                o[i] = cur
            s.side[w] = np.convolve(np.pad(o, 2, 'edge'), np.ones(5) / 5, 'valid')

    def shoe(s, im, f, q, up):
        z, w = q[3], q[4]
        k, a = 1 + .16 * min(z, 1.2), 1.0 if w > .6 else .78 if w > .3 else .48           # a lifted foot is nearer the eye: larger, its shadow on the floor
        S = lambda m: s.px(sole(f, q, m))
        if z > .01:
            poly(im, S(1) + np.array([10, 14]) * z * s.k / 77, (0, 0, 0), .6)
        poly(im, S(k * 1.04), mix(FOOT[f], a * .5, BG)); poly(im, S(k * .88), mix(FOOT[f], a, BG))
        line(im, S(k * 1.04), WHITE if w > .6 else (14, 14, 18), 3 if w > .6 else 2, True)
        for y in (.02, .11, .20):
            line(im, s.px(on_foot(q, np.array([(-.07, y), (.07, y)]) * k, f)), mix((26, 20, 20), .9, FOOT[f]), 4)
        if up > .01:
            line(im, s.px(on_foot(q, np.array([(-.16, -.56), (.16, -.56)]) * k, f)), mix(YELLOW, up, BG), 6)          # heel in the air

    def floor(s, t):
        """the floor alone, without the strip and the title"""
        im = s.base.copy()
        C, A = {n: d.centre(t) for n, d in s.who.items()}, {n: float(d.heading(t)) for n, d in s.who.items()}
        F = {(n, f): d.foot(f, t) for n, d in s.who.items() for f in 'LR'}
        for n, d in s.who.items():                                              # whose feet: a disc in the dancer's colour with a nose the way the body faces
            c, a = C[n], A[n]
            free = any(r['a'] <= t < r['b'] for r in d.free)
            poly(im, s.px(circle(c, .82)), d.colour, .34 if free else .20); line(im, s.px(circle(c, .82)), mix(d.colour, .55, BG), 2, True)
            poly(im, s.px([c + fwd(a) * 1.10, c + fwd(a) * .84 + right(a) * .20, c + fwd(a) * .84 - right(a) * .20]), d.colour, .9)
        for n, d in s.who.items():                                              # the way the body goes
            r = next((r for r in d.turns if r['word'] and r['a'] - AHEAD < t < r['b']), None)
            if not r:
                continue
            al = 1 if t >= r['a'] else .5 + .35 * float(ease((t - r['a'] + AHEAD) / .5))
            if r['path']:
                p = d.centre(np.linspace(t, min(r['b'] + .1, max(t, r['a']) + .85), 50))
                out = np.nonzero(np.hypot(*(p - C[n]).T) > .9)[0]               # from the edge of the disc
                if not len(out) or len(p) - out[0] < 5:
                    continue
                p = s.px(p[out[0]:])
            else:
                u = float(np.clip((t - r['a']) / (r['b'] - r['a']), 0, 1))
                a = np.radians(A[n] + np.linspace(0, np.clip(r['deg'], -340, 340) * (1 - u), 60))
                p = s.px(C[n] + 1.22 * np.column_stack([np.sin(a), np.cos(a)]))
            if np.linalg.norm(np.diff(p, axis=0), axis=1).sum() < 20:
                continue
            col = mix(d.colour if r['path'] else YELLOW, al, BG)
            line(im, p, col, 7); poly(im, arrow_head(p, 24), col)
        guess = []
        for d in s.who.values():
            for q in d.steps:
                if 0 < t - q['t'] < 1 and q['kind'] != 'slide':
                    poly(im, s.px(sole(q['foot'], q['p'])), FOOT[q['foot']], .16 * (1 - (t - q['t'])))
            for f in 'RL':                                                      # where each foot lands next
                q = next((q for q in d.steps if q['foot'] == f and q['t'] > t and q['kind'] != 'slide'), None)
                if not q or q['t'] - t > AHEAD:
                    continue
                left, solid = q['t'] - t, q['kind'] not in ('tap', 'kick')
                a = .45 + .55 * float(ease((AHEAD - left) / .25))
                b = s.px(sole(f, q['p'], 1.10))
                if solid:
                    poly(im, s.px(sole(f, q['p'], 1.06 * np.clip(1 - left / FILL, .02, 1))), FOOT[f], .55 * a)
                    line(im, b, mix(FOOT[f], a, BG), 4, True)
                else:
                    dashed(im, b, mix(FOOT[f], a, BG), 4, 8)
                if q['src'] == 'guess':
                    guess.append(s.px([q['p'][:2]])[0])
        pil = Image.fromarray(im)
        d = ImageDraw.Draw(pil, 'RGBA')
        f = font(34)
        for n, w in s.who.items():                                              # names go under the shoes: never hide a foot
            k = float(np.interp(t, s.g, s.side[n]))
            for sg in (1, -1):
                a = (1 + sg * k) / 2
                if a > .05:
                    u = s.px(C[n] + [0, sg * np.interp(t, s.g, s.off[n][sg])])[0]
                    mid(d, float(np.clip(u[0], 55, s.w - 55)), float(np.clip(u[1], 60, s.fh - 18)) - 20, n, f, w.colour + (int(255 * a),))
        im = np.array(pil)
        for n, f in sorted(F, key=lambda q: F[q][3]):
            s.shoe(im, f, F[n, f], s.who[n].heel_up(f, t))
        if guess:
            pil = Image.fromarray(im)
            d = ImageDraw.Draw(pil)
            for u in guess:
                mid(d, u[0], u[1] - 26, '?', font(44), WHITE)
            im = np.array(pil)
        return im

    def frame(s, t):
        dance = s.dance
        pil = Image.new('RGB', (W, H), BG)
        pil.paste(Image.fromarray(s.floor(t)), (0, 0))
        d = ImageDraw.Draw(pil, 'RGBA')
        d.line((0, FH, W, FH), fill=(90, 88, 100), width=2)
        for x in (W / 2 - 100, W / 2 + 100):
            d.polygon([(x - 18, 36), (x + 18, 36), (x, 12)], fill=GREY)
        mid(d, W / 2, 6, 'AUDIENCE', font(30), GREY)
        bar, beat = dance.where(t)
        d.text((22, 8), f'bar {bar}', font=font(38), fill=WHITE)
        for j in range(len(dance.B[bar])):
            d.rectangle((150 + 34 * j, 18, 176 + 34 * j, 44), fill=YELLOW if j + 1 == beat else None, outline=GREY, width=2)
        q = 'step sizes approximate'
        d.text((W - 22 - d.textlength(q, font=font(26)), 8), q, font=font(26), fill=(100, 98, 112))
        cw = W / len(s.who)                                                     # what each is doing, in the order of the folder's list
        for j, (n, w) in enumerate(s.who.items()):
            x = cw * (j + .5)
            g = next((r for r in w.do if r['a'] <= t < r['b']), None)
            nx = next((r for r in w.do if r['a'] > t), None)
            r = next((r for r in (*w.free, *w.wait, *w.ask) if r['a'] <= t < r['b']), None)
            if j:
                d.line((cw * j, FH + 14, cw * j, H - 14), fill=(60, 58, 68), width=2)
            mid(d, x, FH + 8, n, font(34), w.colour)
            now = r['text'][0] if r else g['text'][0] if g else ''
            mid(d, x, FH + 50, now, fit(d, now, cw - 16, (42, 36, 30, 24)), YELLOW if now and SHOUT(now) else WHITE)
            if r:
                k = int(((dance.beat_t > t) & (dance.beat_t < r['b'] - 1e-6)).sum()) + 1
                mid(d, x, FH + 108, f'{k} beat{"s" * (k > 1)} left', font(32), GREEN if r['kind'] == 'free' else GREY)
            elif nx:
                q = 'next: ' + nx['text'][0]
                mid(d, x, FH + 108, q, fit(d, q, cw - 16, (32, 26, 22)), GREY)
        if t < s.card_end + .3:
            pil = Image.blend(pil, s.title(), 1 - float(ease((t - s.card_end) / .3)))
        return np.asarray(pil)

    def title(s):
        im = np.zeros((H, W, 3), np.uint8)
        im[:] = BG
        at = lambda x, y: np.array([*s.room([[x, y]])[0], 0.0])
        k = min(1.0, 110 / s.k)                                                 # the key's shoes are not to scale
        S = lambda f, x, y, m=1.0: (s.px(sole(f, at(x, y), m)) - [x, y]) * k + [x, y]
        poly(im, S('L', 220, 370), LEFT); poly(im, S('R', 420, 370), RIGHT)
        poly(im, S('L', 660, 370, .6), LEFT, .55); line(im, S('L', 660, 370, 1.1), LEFT, 4, True)
        dashed(im, S('R', 660, 530, 1.1), RIGHT, 4, 8)
        o = Image.fromarray(im)
        d = ImageDraw.Draw(o)
        mid(d, 700, 60, 'Everyone’s feet, from above', font(66), WHITE)
        mid(d, 700, 150, s.dance.title, font(48), YELLOW)
        mid(d, 220, 450, 'left', font(38), LEFT); mid(d, 420, 450, 'right', font(38), RIGHT)
        d.text((740, 345), 'a step: land when it is full', font=font(38), fill=WHITE)
        d.text((740, 505), 'a tap or kick: no weight', font=font(38), fill=WHITE)
        for i, q in enumerate(('The floor stays still. Top of the picture = the audience.', 'Yellow arrow: the way that dancer turns. Other arrows: the path.',
                               '"?" = a guess. Step sizes are approximate.')):
            d.text((150, 660 + 62 * i), q, font=font(38), fill=(215, 215, 222))
        q = 5 * s.k                                                             # true to the floor's own scale
        ft = 5
        while q > 440:
            ft, q = ft - 1, q * (ft - 1) / ft
        x, y = W - 60 - max(q, 400) / 2 - q / 2, 250
        d.rectangle((x, y, x + q, y + q), outline=YELLOW, width=5)
        mid(d, x + q / 2, y + q / 2 - 60, f'{ft} feet', font(60), YELLOW); mid(d, x + q / 2, y + q / 2 + 10, 'each way', font(38), YELLOW)
        mid(d, x + q / 2, y + q + 24, 'On a floor projector: pause here,', font(30), GREY)
        mid(d, x + q / 2, y + q + 62, f'make this square {ft} ft', font(30), GREY)
        return o


def main():
    ap = argparse.ArgumentParser(description='everyone\'s feet from above, on a floor that does not move')
    ap.add_argument('dance')
    ap.add_argument('--bars'); ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--still', nargs='+', metavar='T', help='moments, then OUT.png')
    ap.add_argument('--fresh', action='store_true'); ap.add_argument('--no-apart', action='store_true')
    a = ap.parse_args()
    dance = Dance(a.dance)
    if a.still:
        return render.stills(Scene(a.dance, apart=not a.no_apart), [moment(dance, q) for q in a.still[:-1]], a.still[-1])
    t0, t1 = dance.span(a.bars)
    Scene(a.dance, t0, not a.no_apart)
    render.render(Scene, (a.dance, t0, not a.no_apart), dance, 'floor', render.name(dance, 'Everyone from above', a.bars, a.speed), t0, t1, a.speed, a.fresh)


if __name__ == '__main__':
    try:
        main()
    except TableError as e:
        sys.exit(str(e))
