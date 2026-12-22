"""Is every staff that is switched on plainly heard? On a running player, for each preset: how far each part is under all the others together, bar by bar, while it has notes.

    python3 ciab/check_audible.py http://localhost:8806 TAKE_FOLDER [LIMIT_DB=12]

A half-bar is faint when the part sounds more than LIMIT_DB under the rest there, and also 6 dB under an equal share (ten equal parts are each 9.5 dB
under the other nine, and nothing can better that); a part with over 5 % faint bars is a fault. Loudness is A-weighted, so that low notes are not counted as louder than they are.
"""
import io, json, os, sys, urllib.parse, urllib.request, numpy as np
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET

url, take = sys.argv[1:3]; limit = float(sys.argv[3]) if len(sys.argv) > 3 else 12; t = json.load(open(os.path.join(take, 'take.json'))); R = 44100
def get(part):
    b = urllib.request.urlopen(f'{url}/audio?take={urllib.parse.quote(os.path.basename(take.rstrip("/")))}&part={urllib.parse.quote(part)}').read(); f = b.index(b'fmt ') + 8; ch, r = int(np.frombuffer(b[f + 2:f + 4], '<u2')[0]), int(np.frombuffer(b[f + 4:f + 8], '<u4')[0])
    x = np.frombuffer(b[b.index(b'data') + 8:][: (len(b) - b.index(b'data') - 8) // (2 * ch) * 2 * ch], '<i2').astype(np.float32).reshape(-1, ch) / 32768; return part, x, r
names = t['stems'] + (['I', 'II', 'P'] if t.get('pick') else [])
with ThreadPoolExecutor(4) as ex: got = {p: (x, r) for p, x, r in ex.map(get, names)}
r = next(iter(got.values()))[1]; bar = 4 * 60 / float(t.get('bpm') or 132); size = int(bar * r / 2); f = np.fft.rfftfreq(size, 1 / r); f2 = f ** 2
A = 12194 ** 2 * f2 ** 2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2)) * 1.2589
def level(x): return [sum(float(((np.abs(np.fft.rfft(x[i:i + size, c])) * A) ** 2).sum()) for c in range(x.shape[1])) / x.shape[1] / size ** 2 * 2 for i in range(0, len(x) - size, size)]
with ThreadPoolExecutor(4) as ex: L = dict(zip(names, ex.map(lambda n: level(got[n][0]), names)))
n = min(map(len, L.values())); L = {k: np.array(v[:n]) for k, v in L.items()}; bad = 0
ON = {k: v > max(1e-7, np.percentile(v, 90) / 10 ** 2.5) for k, v in L.items()}                       # sounding: not the last ring of a note that has ended
sets = {'everything': names, 'sources': [s for s in t['stems'] if s not in t.get('off', [])], 'arrangement': [s for s in names if s in ('I', 'II', 'P')]}
print('half-bars', n, '| level alone, dB(A), median where it sounds')
for k, v in L.items(): on = ON[k]; print(f'   {k:26}', f'{10 * np.log10(np.median(v[on])):6.1f}' if on.any() else '  silent', f'  sounds in {on.sum()}')
for name, s in sets.items():
    print(name)
    for k in s:
        rest = sum(L[j] for j in s if j != k); on = ON[k] & (rest > 1e-7)
        if not on.any(): continue
        gap = 10 * np.log10(rest[on] / L[k][on]); share = 10 * np.log10(np.maximum(1, sum(ON[j][on].astype(int) for j in s) - 1)); faint = ((gap > limit) & (gap > share + 6)).mean(); flag = faint > .05; bad += flag; print(f'   {k:26} under the rest by {np.median(gap):5.1f} dB, worst tenth {np.percentile(gap, 90):5.1f}   faint {faint:4.0%}{"   FAINT" if flag else ""}')
print('FAULTS' if bad else 'no faults')
