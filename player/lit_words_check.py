#!/usr/bin/env python3
"""Do the sung words stay with their staff when the lit score shows one part? Finds the printed words as the ink that no_words.py's copy lacks,
groups them into lines between each two staves, and reports a line that a cut puts in the next staff's strip, or cuts through.

    python3 player/lit_words_check.py SONG_FOLDER... [--bin PLAYER] [--list]

Words between two staves count as the upper one's, unless a line above them there is already with it (then they may be either's).
Songs with no word-free copy (scans) are skipped and named."""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); R = 144; K = R / 72
def pages(pdf, t, n): subprocess.run(['pdftoppm', '-r', str(R), '-gray', pdf, f'{t}/{n}'], check=True); return [np.array(Image.open(f'{t}/{f}')) < 170 for f in sorted(os.listdir(t)) if f.startswith(n + '-')]
def check(song, binary):
    m = json.load(open(song + '/player map.json')); w = f'{song}/_build/no words/{m["score"]}'
    if not os.path.exists(w): return None
    s = json.loads(subprocess.run([binary, '--lit-json', song], capture_output=True, check=True).stdout); bad = []; lines = 0
    with tempfile.TemporaryDirectory() as t: A, B = pages(f'{song}/{m["score"]}', t, 'a'), pages(w, t, 'b')
    for y in s['systems']:
        d = A[y['p']] & ~B[y['p']]; x0, x1 = int(y['x0'] * K), int(y['x1'] * K)
        for j, (top, bot) in enumerate(y['staves']):
            if not y['singers'][j]: continue
            lo = int(bot * K) + 2; hi = int((y['staves'][j + 1][0] if j + 1 < len(y['staves']) else y['cuts'][-1]) * K) - 2
            ink = d[lo:hi, x0:x1].sum(1) > 2; runs = []; k = 0
            while k < len(ink):
                if ink[k]:
                    e = k
                    while e + 1 < len(ink) and ink[e + 1:e + 4].any(): e += 1
                    if e - k > 3 * K: runs.append((lo + k, lo + e))
                    k = e
                k += 1
            cut = y['cuts'][j + 1] * K; lines += len(runs)
            for q, (a, b) in enumerate(runs):
                state = 'cut through' if a + 1.5 < cut < b - 1.5 else 'in the strip below' if cut <= a + 1.5 and q == 0 else ''
                if state: bars = [z['n'] for z in s['bars'] if z['p'] == y['p'] and z['s'] == y['s']]; bad.append(([s['voices'][v]['name'] for v in y['singers'][j]], y['p'] + 1, min(bars), max(bars), state, round(cut / K, 1), round(a / K, 1), round(b / K, 1)))
    return lines, bad
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('songs', nargs='+'); ap.add_argument('--bin', default=HERE + '/build/Rehearsal Player.app/Contents/MacOS/Rehearsal Player'); ap.add_argument('--list', action='store_true'); a = ap.parse_args(); n = 0
    for p in a.songs:
        try: r = check(p.rstrip('/'), a.bin)
        except Exception as e: print('ERROR', os.path.basename(p), repr(e)[:150]); n += 1; continue
        if r is None: print('no word-free copy:', os.path.basename(p)); continue
        n += len(r[1]); print(f'{len(r[1]):4} of {r[0]:4} lines of words lost or cut  {os.path.basename(p)}', flush=True)
        if a.list:
            for b in r[1]: print('      ', *b)
    print('FAULTS', n); sys.exit(n > 0)
