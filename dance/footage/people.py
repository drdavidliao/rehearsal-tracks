#!/usr/bin/env python3
"""Who is who in the film, one name per continuous track.

    python3 dance/footage/people.py DANCE tracks        -> work/film/tracks_*.jpg: every track's first, middle and last picture, numbered
    (give each person a few of their track numbers in film.toml, [seeds])
    python3 dance/footage/people.py DANCE name          -> work/film/people.json, names_*.jpg to look at, and a list of jumps and gaps

1. Detections are chained from frame to frame where each is clearly the other's best overlap; a chain ends wherever that is in doubt, so one
   chain is one person (a tracker's own numbers are not: they change person when two people cross).
2. Every frame is also named on its own: shirt and trouser colour against the seeds', plus how far the person would have had to move, best
   assignment of all people at once.  That swaps names for moments where dancers cross or turn their backs.
3. So a chain takes the name most of its frames got.  Chains under 8 frames count only where they fit the person's place.
Then look: at the tracks sheet again (are a chain's three pictures one person?) and at the names sheets.  A chain that does change person
partway goes into film.toml as [[switch]] who = "A", film = 12.3, becomes = "B"."""
import collections, json, pickle, sys
import cv2, numpy as np
from scipy.optimize import linear_sum_assignment
from film import Film, Reader, run, sheet, warp

MIN_TRACK, GLIDE = 8, 30                                 # frames
WEIGHT = np.array([1, 2, 2])                             # Lab: stage light changes brightness more than hue
MOVE, MOST, BLANK = 80.0, 75.0, 45.0                     # cost of a body height moved; a worse match is no match; cost when no colour could be read


def colours(F, P):
    """torso and thigh colour (CIELab) of every detection, or None where the joints are not seen"""
    f = F.work / 'colours.pkl'
    if f.exists() and f.stat().st_mtime > (F.work / 'pose.pkl').stat().st_mtime:
        return pickle.load(open(f, 'rb'))

    def mean(lab, q):
        m = np.zeros(lab.shape[:2], np.uint8)
        cv2.fillPoly(m, [np.round(q).astype(np.int32)], 1)
        return lab[m > 0].mean(0) if m.sum() >= 40 else None
    rd, out = Reader(F.path), []
    for k, p in enumerate(P):
        lab = cv2.cvtColor(rd(k), cv2.COLOR_BGR2LAB).astype(np.float32)
        row = []
        for kp in p['kp']:
            ok, torso, legs = kp[:, 2] > .4, None, None
            if ok[[5, 6, 11, 12]].all():
                q = kp[[5, 6, 12, 11], :2]
                torso = mean(lab, q.mean(0) + .75 * (q - q.mean(0)))
            if ok[[11, 12, 13, 14]].all():
                v = []
                for a, b in ((11, 13), (12, 14)):
                    d = kp[b, :2] - kp[a, :2]
                    n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6) * max(4, .12 * np.hypot(*d))
                    a_, b_ = kp[a, :2] + .15 * d, kp[a, :2] + .85 * d
                    v.append(mean(lab, np.array([a_ - n, a_ + n, b_ + n, b_ - n])))
                v = [q for q in v if q is not None]
                legs = np.mean(v, 0) if v else None
            row.append((torso, legs))
        out.append(row)
    pickle.dump(out, open(f, 'wb'))
    return out


def chains(P):
    """lists of (frame, detection): each the other's best overlap (over a half), and clearly better than the next"""
    out, live, A = [], {}, None
    for m, p in enumerate(P):
        B, new = p['xyxy'], {}
        if A is not None and len(A) and len(B):
            lo, hi = np.maximum(A[:, None, :2], B[None, :, :2]), np.minimum(A[:, None, 2:], B[None, :, 2:])
            i = np.clip(hi - lo, 0, None).prod(2)
            a = lambda q: (q[:, 2:] - q[:, :2]).prod(1)
            I = i / (a(A)[:, None] + a(B)[None] - i + 1e-9)
            for j in range(len(A)):
                k = int(I[j].argmax())
                second = max(np.r_[np.delete(I[j], k), np.delete(I[:, k], j), 0])
                if I[j, k] > .5 and I[:, k].argmax() == j and second < I[j, k] - .2:
                    new[k] = live[j]
        for k in range(len(B)):
            if k not in new:
                out.append([]); new[k] = len(out) - 1
            out[new[k]].append((m, k))
        live, A = new, B
    return out


def crop(im, b, w, h):
    x0, y0, x1, y1 = np.clip(b, 0, None).astype(int)
    q, z = im[y0:y1, x0:x1], np.zeros((h, w, 3), np.uint8)
    if q.size:
        f = min(w / q.shape[1], h / q.shape[0])
        q = cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)[:h, :w]
        z[:q.shape[0], :q.shape[1]] = q
    return z


def tracks(F, P, C):
    show = sorted((i for i, c in enumerate(C) if len(c) >= MIN_TRACK), key=lambda i: -len(C[i]))
    want = collections.defaultdict(list)
    for i in show:
        for s, q in enumerate((1, len(C[i]) // 2, len(C[i]) - 2)):
            want[C[i][q][0]].append((i, s, C[i][q][1]))
    rd, got = Reader(F.path), {}
    for m in sorted(want):
        for i, s, j in want[m]:
            got[i, s] = crop(rd(m), P[m]['xyxy'][j], 86, 150)
    cells = []
    for i in show:
        z = np.zeros((176, 268, 3), np.uint8)
        z[:150, :258] = np.hstack([got[i, s] for s in range(3)])
        cv2.putText(z, f"#{i}  {P[C[i][0][0]]['pts']:.1f}-{P[C[i][-1][0]]['pts']:.1f} s", (2, 168), 0, .5, (0, 255, 255), 1)
        cells.append(z)
    for n in range(0, len(cells), 42):
        sheet(cells[n:n + 42], 7, F.work / f'tracks_{n // 42}.jpg')
    print(f'{len(C)} tracks, {len(show)} of {MIN_TRACK} frames or more, longest first')


def name(F, P, C):
    G, stab = colours(F, P), F.stab()
    seeds, crew = F.conf['seeds'], F.conf.get('crew', {})
    who = list(seeds)
    proto = []
    for w in who:
        v = [np.r_[G[m][j]] for i in seeds[w] for m, j in C[i] if all(q is not None for q in G[m][j])]
        if not v:
            print(f'{w}: no colour can be read from tracks {seeds[w]}; choose others')
            return 1
        proto.append(np.median(v, 0))
    proto, W = np.array(proto), np.r_[WEIGHT, WEIGHT]
    dist = lambda x, n: np.sqrt((((proto[:, :n] - x) * W[:n]) ** 2).sum(1))
    own, last = {}, {}
    for m, p in enumerate(P):                                                   # every frame on its own
        if not len(p['xyxy']):
            continue
        cost = np.full((len(who), len(p['xyxy'])), 1e3)
        feet = warp(stab[m], np.column_stack([p['xyxy'][:, [0, 2]].mean(1), p['xyxy'][:, 3]]))
        high = p['xyxy'][:, 3] - p['xyxy'][:, 1]
        for j, (to, le) in enumerate(G[m]):
            c = dist(np.r_[to, le], 6) if to is not None and le is not None else 1.4 * dist(to, 3) if to is not None else np.full(len(who), BLANK)
            for i, w in enumerate(who):
                if w in crew.get('who', []) and feet[j, 1] > crew.get('max_foot', 1e9) or w not in crew.get('who', []) and feet[j, 1] < crew.get('min_dancer_foot', -1e9):
                    continue
                mv = 0.0
                if w in last:
                    q, h, k = last[w]
                    mv = max(0.0, np.hypot(*(feet[j] - q)) / max(h, 1) - .15 - 1.5 * (m - k) / 30)
                cost[i, j] = c[i] + MOVE * mv
        for i, j in zip(*linear_sum_assignment(cost)):
            if cost[i, j] < MOST:
                own[m, int(j)] = who[i]
                last[who[i]] = (feet[j], high[j], m)
    N, size, short = {w: {} for w in who}, {}, []
    sw = F.conf.get('switch', [])
    for c in C:                                                                 # then one name per chain
        if len(c) < MIN_TRACK:
            short += c
            continue
        n = collections.Counter(own.get(q, '-') for q in c).most_common(1)[0][0]
        for m, j in c:
            w = n
            for q in sw:
                if q['who'] == n and c[0][0] < (k := int(F.nearest(q['film']))) <= c[-1][0] and m >= k:
                    w = q['becomes']
            if w in N and (m not in N[w] or size[w, m] < len(c)):
                N[w][m], size[w, m] = j, len(c)
    taken = {(m, j) for w in N for m, j in N[w].items()}
    for m, j in short:
        w = own.get((m, j))
        if w is None or m in N[w] or (m, j) in taken:
            continue
        k = next((q for d in range(1, GLIDE + 1) for q in (m - d, m + d) if (w, q) in size), None)
        if k is not None:
            a, b = P[m]['xyxy'][j], P[k]['xyxy'][N[w][k]]
            if np.hypot((a[0] + a[2] - b[0] - b[2]) / 2, a[1] - b[1]) < .4 * (b[3] - b[1]):
                N[w][m] = j
    json.dump({w: [N[w].get(m) for m in range(len(P))] for w in who}, open(F.work / 'people.json', 'w'))
    for w in who:
        out, prev = [], None
        for m in sorted(N[w]):
            b, kp = P[m]['xyxy'][N[w][m]], P[m]['kp'][N[w][m]]
            c, h = warp(stab[m], kp[[5, 6]].mean(0)), b[3] - b[1]
            if prev:
                g, d = m - prev[0], np.hypot(*(c - prev[1]))
                if d > .12 * h * min(g, 4) + .10 * h:
                    out.append(f"jump of {d / h:.1f} body heights at {P[m]['pts']:.2f}")
                elif g > GLIDE:
                    out.append(f"not seen {P[prev[0]]['pts']:.2f}-{P[m]['pts']:.2f}")
            prev = (m, c)
        print(f'{w}: named in {100 * len(N[w]) / len(P):.0f} % of the frames' + ('' if not out else '; film s: ' + '; '.join(out)))
    names_sheet(F, P, N)
    return 0


def names_sheet(F, P, N, every=4.0):
    """whole frames every few seconds with every detection boxed and named, unnamed ones red: whole, so that somebody the labels lost is seen too"""
    rd, cells, t = Reader(F.path), [], P[0]['pts'] + every / 2
    for m, p in enumerate(P):
        if p['pts'] < t:
            continue
        t += every
        im = rd(m).copy()
        for j, b in enumerate(p['xyxy'].astype(int)):
            w = [w for w in N if N[w].get(m) == j]
            col = (80, 230, 80) if w else (0, 0, 255)
            cv2.rectangle(im, tuple(map(int, b[:2])), tuple(map(int, b[2:])), col, 4)
            cv2.putText(im, w[0] if w else '-', (int(b[0]) + 6, int(b[1]) + 40), 0, 1.4, col, 4)
        im = cv2.resize(im, (640, round(640 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.putText(im, f"{p['pts']:.1f}", (8, 28), 0, .9, (0, 0, 255), 2)
        cells.append(im)
    for n in range(0, len(cells), 12):
        sheet(cells[n:n + 12], 3, F.work / f'names_{n // 12}.jpg')


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in ('tracks', 'name'):
        print('people.py DANCE tracks | name')
        return 1
    F = Film(sys.argv[1])
    P = F.pose()
    return (tracks if sys.argv[2] == 'tracks' else name)(F, P, chains(P))


if __name__ == '__main__':
    run(main)
