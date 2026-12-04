#!/usr/bin/env python3
"""A phone film of the example dance, drawn by code: three jointed figures who dance their step tables at 75 % speed in front of a wall,
somebody in teal busy behind them, a hand-held camera, and the click track as a phone would hear it.

    python3 dance/example/make_film.py      -> film.mp4; work/film/pose.pkl (what footage/pose.py would find: joints with noise, gaps and
                                               people hidden behind people); work/film/truth.pkl (what is really so, for check_film.py)"""
import pathlib, pickle, subprocess, sys
import cv2, numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import make_click, table
from table import fwd, right

SPEED, OFFSET, FPS = .75, 2.3, 30                        # film time = song time / SPEED + OFFSET
W, H, M = 1280, 720, 120                                 # the film; the still camera's picture is M wider on every side
EYE, FOCAL = np.array([0, 21.0, 5.0]), 1750.0
SHIRT = dict(A=(222, 190, 60), B=(205, 70, 60), C=(70, 150, 90), X=(25, 135, 165))
LEGS = dict(A=(50, 60, 110), B=(40, 40, 45), C=(125, 120, 115), X=(70, 90, 140))
SKIN = (215, 170, 140)


def project(p):
    """room x, y, height -> px of the still camera's picture.  The camera looks upstage, so +x is on its left."""
    p = np.atleast_2d(p)
    d = EYE[1] - p[:, 1]
    return np.column_stack([W / 2 + M - FOCAL * (p[:, 0] - EYE[0]) / d, H * .46 + M - FOCAL * (p[:, 2] - EYE[2] + 1.35) / d])


def skeleton(feet, h, t, swing):
    """17 joints (COCO order) in the room"""
    c = (feet[0][:2] + feet[1][:2]) / 2
    r, f = right(h), fwd(h)
    J = np.zeros((17, 3))
    at = lambda side, ahead, up: np.array([*(c + side * r + ahead * f), up])
    for i, v in enumerate([(0, .34, 5.35), (-.10, .28, 5.45), (.10, .28, 5.45), (-.25, .02, 5.4), (.25, .02, 5.4)]):
        J[i] = at(*v)
    for k, s in ((0, -1), (1, 1)):                                              # 0 = left, 1 = right
        a = swing * s
        J[5 + k], J[7 + k], J[9 + k] = at(.62 * s, 0, 4.65), at(.78 * s, .5 * a, 3.75), at(.80 * s, 1.0 * a + .25, 3.0)
        J[11 + k] = at(.36 * s, 0, 2.95)
        q = feet[k]
        J[15 + k] = [*(q[:2] - .25 * fwd(q[2])), .3 + q[3]]
        J[13 + k] = (J[11 + k] + J[15 + k]) / 2 + [*(.22 * f), .05]
    return J


def person(im, J, shirt, legs, k):
    p = project(J)
    L = lambda a, b, col, w: cv2.line(im, *(tuple(np.round(q * 16).astype(int)) for q in (p[a], p[b])), col[::-1], max(2, int(w * k)), cv2.LINE_AA, 4)
    for a, b in ((11, 13), (13, 15), (12, 14), (14, 16)):
        L(a, b, legs, .36)
    for j in (15, 16):
        cv2.circle(im, tuple(np.round(p[j] * 16).astype(int)), int(.17 * k * 16), (25, 25, 25), -1, cv2.LINE_AA, 4)
    q = p[[5, 6, 12, 11]]
    cv2.fillPoly(im, [np.round((q.mean(0) + 1.15 * (q - q.mean(0))) * 16).astype(np.int32)], shirt[::-1], cv2.LINE_AA, 4)
    L(5, 6, shirt, .34); L(11, 12, legs, .34)
    for a, b, c in ((5, 7, shirt), (7, 9, SKIN), (6, 8, shirt), (8, 10, SKIN)):
        L(a, b, c, .24)
    c = p[[3, 4]].mean(0)
    cv2.circle(im, tuple(np.round(c * 16).astype(int)), int(.40 * k * 16), SKIN[::-1], -1, cv2.LINE_AA, 4)
    return p


def wall():
    rng = np.random.default_rng(3)
    im = np.full((H + 2 * M, W + 2 * M, 3), (150, 165, 172), np.uint8)
    y = int(project([[0, -9, 0]])[0, 1])
    im[y:] = (70, 92, 118)
    for _ in range(70):                                                         # notices and pictures
        x, v = rng.integers(0, W + 2 * M), rng.integers(0, int(y * .72))
        w, h = rng.integers(14, 90), rng.integers(12, 60)
        cv2.rectangle(im, (x, v), (x + w, v + h), tuple(int(c) for c in rng.integers(40, 250, 3)), -1)
        cv2.rectangle(im, (x + 4, v + 4), (x + w // 2, v + h // 2), tuple(int(c) for c in rng.integers(40, 250, 3)), -1)
    cv2.rectangle(im, (960, 0), (980, int(y * .78)), (45, 45, 50), -1)          # an upright pipe
    cv2.rectangle(im, (944, 0), (959, int(y * .78)), (150, 165, 172), -1)
    cv2.rectangle(im, (981, 0), (996, int(y * .78)), (150, 165, 172), -1)
    return im


def main():
    d = table.Dance(HERE)
    out = d.work / 'film'
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5)
    back = wall()
    n = int(((d.t1 + .3) / SPEED + OFFSET) * FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'fast',
                          '-crf', '18', '-pix_fmt', 'yuv420p', str(out / 'picture.mp4')], stdin=subprocess.PIPE)
    F, truth = [], dict(M=[], who=[])
    away = {w: set() for w in SHIRT}                                            # frames a detector misses for no visible reason
    for w in 'ABC':
        for a in rng.integers(0, n, 6):
            away[w] |= set(range(a, a + int(rng.integers(2, 14))))
    for k in range(n):
        tf = k / FPS
        t = (tf - OFFSET) * SPEED                                               # the song
        u = float(np.clip(t, d.t0, d.t1 - .01))
        ppl = {}
        for w, q in d.who.items():
            c = np.array([q.foot(f, u) for f in 'LR'])
            sw = .5 * np.sin(np.pi * u / d.beat_len)
            ppl[w] = skeleton(c, float(q.heading(u)), u, sw)
        x = 4.5 * np.sin(tf / 5.0)                                              # the one in teal walks to and fro behind the line, and bends
        hx = 90 if np.cos(tf / 5.0) > 0 else -90
        c = np.array([x, -5.6])
        s = np.sin(tf * 5) * .5
        ft = [np.array([*(c + .25 * e * right(hx) + e * s * fwd(hx)), hx, 0.0]) for e in (-1, 1)]
        J = skeleton(ft, hx, tf, -s)
        bend = np.clip(np.sin(tf / 2.1) * 1.6 - .5, 0, 1)
        J[:11, 2] -= 1.3 * bend * (J[:11, 2] - 2.9) / 2.5
        J[:11, :2] += .9 * bend * fwd(hx) * ((J[:11, 2:3] - 2) / 3)
        ppl['X'] = J
        im = back.copy()
        order = sorted(ppl, key=lambda w: ppl[w][[11, 12], 1].mean())           # far ones first
        P, masks = {}, {}
        for w in order:
            before = im.copy()
            P[w] = person(im, ppl[w], SHIRT[w], LEGS[w], FOCAL / (EYE[1] - ppl[w][[11, 12], 1].mean()))
            masks[w] = (before != im).any(2)
        # the hand that holds the phone
        a, z = np.radians(1.2 * np.sin(tf * .7) + .25 * np.sin(tf * 5.1)), 1 + .025 * np.sin(tf * .43)
        R = z * np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        o = np.array([W / 2 + M, H / 2 + M])
        sh = np.array([45 * np.sin(tf * .31) + 2.5 * np.sin(tf * 7.3), 22 * np.sin(tf * .53 + 1) + 2 * np.sin(tf * 6.1)])
        A = np.column_stack([R, np.array([W / 2, H / 2]) + sh - R @ o])
        fr = cv2.warpAffine(im, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        fr = np.clip(fr + rng.normal(0, 3, fr.shape), 0, 255).astype(np.uint8)
        p.stdin.write(fr.tobytes())
        det = []
        for i, w in enumerate(order):
            q = P[w]
            hid = np.array([any(masks[v][int(np.clip(y, 0, im.shape[0] - 1)), int(np.clip(x, 0, im.shape[1] - 1))] for v in order[i + 1:]) for x, y in q])
            if hid.mean() > .6 or k in away[w]:
                continue
            g = q @ A[:, :2].T + A[:, 2] + rng.normal(0, 1.2, q.shape) * (1 + 4 * hid[:, None])
            e = .07 * np.ptp(g[:, 1])
            lo, hi = g.min(0) - [e, 1.4 * e], g.max(0) + [e, .8 * e]
            det.append((w, np.array([*np.clip(lo, 0, [W, H]), *np.clip(hi, 0, [W, H])]), np.column_stack([g, np.where(hid, .15, .92)])))
        det = [det[i] for i in rng.permutation(len(det))]
        F.append(dict(pts=k / FPS, xyxy=np.array([q[1] for q in det]).reshape(-1, 4), conf=np.full(len(det), .9), kp=np.array([q[2] for q in det]).reshape(-1, 17, 3)))
        truth['M'].append(A)
        truth['who'].append([q[0] for q in det])
    p.stdin.close()
    assert p.wait() == 0
    y = make_click.track(d, SPEED)                                              # slowed with the pitch kept, as a player app does it
    y = np.r_[np.zeros(int(OFFSET * make_click.SR)), y][:int(n / FPS * make_click.SR)]
    y = np.convolve(y, np.exp(-np.arange(60) / 12) * .08, 'same') + .15 * np.roll(y, 1900) + rng.normal(0, .03, len(y))          # a phone in a room
    make_click.save(out / 'sound.wav', .6 * y)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out / 'picture.mp4'), '-i', str(out / 'sound.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-shortest', str(HERE / 'film.mp4')], check=True)
    pickle.dump(F, open(out / 'pose.pkl', 'wb'))
    pickle.dump(dict(truth, speed=SPEED, offset=OFFSET), open(out / 'truth.pkl', 'wb'))
    print(f'wrote film.mp4 ({n} frames) and work/film/pose.pkl')


if __name__ == '__main__':
    main()
