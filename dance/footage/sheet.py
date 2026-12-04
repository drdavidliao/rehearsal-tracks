#!/usr/bin/env python3
"""Contact sheets for reading steps off a film, every picture with its bar and beat.

    python3 dance/footage/sheet.py DANCE 3:1 5:1 OUT.jpg [--step .5]               whole frames at song moments, every half beat
    ... --who A                one dancer, whole body (needs pose.pkl, people.json)      ... --who A --shoes   only the shoes: which way toes point
    python3 dance/footage/sheet.py DANCE 12.0 15.5 OUT.jpg --other talk.mp4 [--step .25]     another film without the song (somebody talks a
                                                                                              passage through): film seconds, every .25 s

Not mirrored: the dancer's true left and right.  With --who: cyan = the model's left knee and ankle, orange = right, hollow where it is
not sure; under the picture which way the shoulders face (front, back, side).  Reading rules that held:
the landing is where the foot stops, not where it is highest; half-beat steps need --step .25; compare two people on the same step before
believing one; a foot hidden behind somebody is a guess (@guess), also when the beat before and after leave only one possibility."""
import argparse
import cv2, numpy as np
from film import SURE, Film, Reader, run, sheet

CYAN, ORANGE = (255, 200, 60), (40, 150, 255)            # BGR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dance'); ap.add_argument('a'); ap.add_argument('b'); ap.add_argument('out')
    ap.add_argument('--step', type=float, default=.5, help='beats; seconds with --other'); ap.add_argument('--who'); ap.add_argument('--shoes', action='store_true')
    ap.add_argument('--other'); ap.add_argument('--cols', type=int, default=8)
    a = ap.parse_args()
    F = Film(a.dance)
    if a.other:
        F.path, F.work = F.dance.dir / a.other, F.work / 'other'
        F.work.mkdir(exist_ok=True)
        (F.work / 'pts.npy').unlink(missing_ok=True)
        ts = np.arange(float(a.a), float(a.b), a.step)
        want = [(f'{t:.2f} s', t, True) for t in ts]
    else:
        d = F.dance
        t0, t1 = (d.at(*map(float, q.split(':'))) for q in (a.a, a.b))
        want = []
        for t, b, i in d.beats:
            end = d.at(b, i + 1) if i < len(d.B[b]) else d.bar_end[b]
            for u in np.arange(0, 1 - 1e-6, a.step):
                q = t + u * (end - t)
                if t0 - 1e-6 <= q < t1 - 1e-6:
                    want.append((f'{b}:{i + u:g}', float(F.to_film(q)), u == 0))
    if a.who:
        P, N = F.pose(), F.people()[a.who]
    rd, cells = Reader(F.path), []
    for name, t, beat in want:
        m = int(F.nearest(t))
        im, face = rd(m), ''
        if a.who:
            w, h = (300, 170) if a.shoes else (180, 306)
            z = np.zeros((h, w, 3), np.uint8)
            if N[m] is not None:
                b, kp = P[m]['xyxy'][N[m]], P[m]['kp'][N[m]]
                high = b[3] - b[1]
                f, mid = (w / (.52 * high), kp[[15, 16], :2].mean(0) + [0, .03 * high]) if a.shoes else (h / (1.1 * high), np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]))
                o = mid - np.array([w, h]) / 2 / f
                z = cv2.warpAffine(im, np.array([[f, 0, -f * o[0]], [0, f, -f * o[1]]]), (w, h), flags=cv2.INTER_CUBIC)
                for knee, ankle, col in ((13, 15, CYAN), (14, 16, ORANGE)):
                    p = [tuple(int(v) for v in f * (kp[j, :2] - o)) for j in (knee, ankle)]
                    if not a.shoes:
                        cv2.line(z, *p, col, 2, cv2.LINE_AA)
                    for j, u in zip((knee, ankle), p):
                        cv2.circle(z, u, 5, col, -1 if kp[j, 2] > SURE else 1, cv2.LINE_AA)
                s = (kp[5, 0] - kp[6, 0]) / high                                # the left shoulder is on the right of the picture when they face the camera
                face = '  front' if s > .08 else '  back' if s < -.08 else '  side'
        else:
            z = cv2.resize(im, (300, round(300 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
        z = np.vstack([z, np.zeros((28, z.shape[1], 3), np.uint8)])
        cv2.putText(z, name + face, (5, z.shape[0] - 8), 0, .6, (80, 240, 255) if beat else (170, 170, 170), 1, cv2.LINE_AA)
        cells.append(z)
    if not cells:
        print('nothing between those moments')
        return 1
    sheet(cells, a.cols, a.out)
    return 0


if __name__ == '__main__':
    run(main)
