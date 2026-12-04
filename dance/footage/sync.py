#!/usr/bin/env python3
"""Where the song is in a film of people dancing to it, and how fast it was played.

    python3 dance/footage/sync.py DANCE        -> work/film/sync.json, and the evidence, printed

For a recording played in the room, at any constant speed, pitch kept or not (a live band has its own tempo: that is another problem, see
SKILL.md 10.3b).  Every 10 s piece of the song is looked for in the whole film, by how the spectrum changes every 10 ms in 32 bands, which
survives a phone's microphone.  Pieces that agree lie on one line: film = song / speed + offset.  A song repeats itself, so single pieces
also land on other choruses; the line is the one most pieces are on.
Check, by evidence the fit did not use: the notes (12 pitch classes) of every piece against the film within two beats either way.  Changes in
the spectrum cannot tell one beat of a steady groove from the next, notes can.  Look at the pieces it flags, and listen to a passage."""
import json, subprocess, sys
import numpy as np
from film import Film, run

SR, HOP = 16000, 160                                     # 10 ms
PIECE, STEP = 10.0, 5.0


def pcm(p):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout, np.int16).astype(float)


def spectrum(x, n):
    w = np.hanning(n)
    i = np.arange(0, len(x) - n, HOP)
    return np.concatenate([np.abs(np.fft.rfft(x[i[k:k + 2000, None] + np.arange(n)] * w, axis=1)).astype(np.float32) for k in range(0, len(i), 2000)]).T


def flux(x):
    P, f = np.log(spectrum(x, 1024) + 1), np.fft.rfftfreq(1024, 1 / SR)
    e = np.geomspace(150, 6000, 33)
    B = np.array([P[(f >= a) & (f < max(b, a + 16))].mean(0) for a, b in zip(e, e[1:])])
    d = np.maximum(np.diff(B, axis=1), 0)
    return (d - d.mean(1, keepdims=True)) / (d.std(1, keepdims=True) + 1e-9)


def notes(x):
    P, f = spectrum(x, 4096), np.fft.rfftfreq(4096, 1 / SR)
    ok = (f > 130) & (f < 2000)
    pc = np.round(12 * np.log2(f[ok] / 440)).astype(int) % 12
    C = np.array([np.sqrt(P[ok][pc == k]).sum(0) for k in range(12)])
    C = C - np.array([np.convolve(c, np.ones(400) / 400, 'same') for c in C])          # what sounds all the time says nothing about when
    return C / (np.linalg.norm(C, axis=0) + 1e-9)


def stretch(F, speed, t0, n):
    """n frames of film-rate features from song time t0 on, the song played at this speed"""
    i = t0 * 100 + np.arange(n) * speed
    j = np.clip(i.astype(int), 0, F.shape[1] - 2)
    return F[:, j] * (1 - (i - j)) + F[:, j + 1] * (i - j)


def find(song, film, speed, t0):
    """the piece of the song from t0 on, looked for in the whole film -> film time, match, next best elsewhere"""
    q = stretch(song, speed, t0, int(PIECE / speed * 100))
    N = 1 << int(np.ceil(np.log2(film.shape[1] + q.shape[1])))
    c = np.fft.irfft((np.fft.rfft(film, N, axis=1) * np.conj(np.fft.rfft(q, N, axis=1))).sum(0), N)[:max(film.shape[1] - q.shape[1], 1)] / q.size
    i = int(c.argmax())
    m = c.copy()
    m[max(0, i - 30):i + 30] = -1
    return i / 100, float(c[i]), float(m.max())


def main():
    F = Film(sys.argv[1])
    d = F.dance
    a, b = pcm(d.sound), pcm(F.path)
    A, B = flux(a), flux(b)
    t1 = len(a) / SR
    starts = np.arange(max(d.beats[0][0], 0), max(t1 - PIECE, 1), STEP)
    some = starts[np.linspace(0, len(starts) - 1, min(8, len(starts))).astype(int)]
    score = lambda sp: np.median([find(A, B, sp, t)[1] for t in some])
    speed = max(np.arange(.5, 1.205, .01), key=score)
    for st in (.002, .0004):
        speed = max(speed + st * np.arange(-5, 6), key=score)
    got = [(t, *find(A, B, speed, t)) for t in starts]
    T, X, M, N = np.array(got).T
    best = max((( np.abs(X - T / speed - o) < .25).sum(), o) for o in X - T / speed)
    on = np.abs(X - T / speed - best[1]) < .25
    for _ in range(3):
        k, offset = np.polyfit(T[on], X[on], 1) if on.sum() > 2 else (1 / speed, float(np.median((X - T / speed)[on])))
        on = np.abs(X - k * T - offset) < .06
    speed, good = float(1 / k), on.sum()
    late = .9 * 1024 / SR                                                       # an attack shows as soon as it enters the window's far end, that much before it is 'there'
    offset += late * (1 - k)
    # the notes, within two beats
    Ca, Cb = notes(a), notes(b)
    L = np.arange(-int(200 * d.beat_len / speed), int(200 * d.beat_len / speed) + 1)
    flagged = 0
    print(f'film = song / {speed:.4f} + {offset:.3f} s;  {good} of {len(T)} pieces of {PIECE:g} s are on this line')
    for t, x, m, n, o in zip(T, X, M, N, on):
        q = stretch(Ca, speed, t, int(PIECE / speed * 100))
        i = np.round((t / speed + offset) * 100).astype(int) + np.arange(q.shape[1])
        s = np.array([(q * Cb[:, np.clip(i + l, 0, Cb.shape[1] - 1)]).sum(0).mean() for l in L])
        j = int(s.argmax())
        margin = s[j] - s[np.abs(L - L[j]) > 30].max()
        w = ('' if o else '   changes: elsewhere') + ('' if abs(L[j]) <= 12 else '   notes: elsewhere')
        flagged += bool(w)
        print(f'   song {t:6.1f}: changes at film {x:6.2f} ({1000 * (x - t / speed - offset + late * (1 - k)):+6.0f} ms, match {m:.2f}, next best {n:.2f});  notes {L[j] * 10:+5d} ms, margin {margin:.2f}{w}')
    ok = good >= max(3, .5 * len(T))
    print(f'{flagged} pieces flagged' + ('' if ok else ';  TOO FEW pieces agree: not saved'))
    if ok:
        json.dump(dict(speed=speed, offset=float(offset)), open(F.work / 'sync.json', 'w'))
    return not ok


if __name__ == '__main__':
    run(main)
