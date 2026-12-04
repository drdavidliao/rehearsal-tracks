#!/usr/bin/env python3
"""The example's sound: a click on every beat, high on beat 1, over a made-up line of soft tones that never repeats a bar
(lining a film up with a song needs bars that sound different).   python3 dance/example/make_click.py   -> click.wav"""
import pathlib, sys, wave
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import table

SR = 48000


def track(dance, speed=1.0, seed=7):
    """the sound at a speed, pitches unchanged -> mono float, starting at the sound file's 0"""
    rng = np.random.default_rng(seed)
    y = np.zeros(int((dance.t1 + .5) / speed * SR))

    def add(t, f, d, a):
        n = np.arange(int(min(5 * d, 1.5) * SR)) / SR
        i = int(round(t / speed * SR))
        w = a * np.sin(2 * np.pi * f * n) * np.exp(-n / d) * np.minimum(n / .002, 1)
        y[i:i + len(w)] += w[:len(y) - i]
    for t, bar, beat in dance.beats:
        add(t, 1760 if beat == 1 else 1175, .02, .5)
        for k in (0, .5):
            add(t + k * dance.beat_len, 220 * 2 ** (rng.choice([0, 2, 4, 5, 7, 9, 11, 12, 14, 16]) / 12), .12, .22)
    return y


def save(path, y):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32000).astype('<i2').tobytes())


if __name__ == '__main__':
    d = table.Dance(HERE)
    save(d.sound, track(d))
    print('wrote', d.sound)
