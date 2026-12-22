"""What was sung in a try, by bar and beat: python3 hear_try.py HEARD_FOLDER ["2026-12-22 030000 try"]   (none named: the one showing in the player, else the newest)
Each sung note: bar and beat where it starts, its pitch (median, cents), length in beats, and the parts' written notes at that moment. Two
pitch trackers must agree. Scoops, slides and vibrato are in the medians; a very short note may be missing. The try is already in line
with the take, so beats are what the singer did, early or late included."""
import json, os, sys
PY = os.path.expanduser('~/Cowork/choir-in-a-box/engine/soulx/.venv/bin/python')
if os.path.realpath(sys.prefix) != os.path.realpath(os.path.dirname(os.path.dirname(PY))): os.execv(PY, [PY, '-W', 'ignore'] + sys.argv)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, librosa, pyworld as pw, paul
from along import lead
heard = sys.argv[1]; demos = os.path.join(os.path.dirname(os.path.abspath(heard)), 'demos')
point = json.load(open(os.path.join(heard, 'pointing.json'))).get('try') if os.path.exists(os.path.join(heard, 'pointing.json')) else None
name = sys.argv[2] if len(sys.argv) > 2 else point or sorted(f[:-5] for f in os.listdir(demos) if f.endswith(' try.json'))[-1]
p = json.load(open(os.path.join(demos, name + '.json'))); take = json.load(open(os.path.join(heard, p['take'], 'take.json'))); parts = paul.read(os.path.join(heard, p['take'], 'score.musicxml')); b0 = take['bars'][0]; h, x = take.get('hold') or (0, 0); spb = 60 / take['bpm']
def beat(w):
    t = p['a'] + (w - lead(p)) * p['speed'] - take['lead_in']; e = h * spb + x; return (t / e * h if h and t < e else (t - x) / spb)
y, sr = librosa.load(os.path.join(demos, name + '.flac'), sr=22050); y = y.astype(float); f, t = pw.dio(y, sr, f0_floor=60, f0_ceil=900, frame_period=5.); f = pw.stonemask(y, f, t, sr); g = pw.harvest(y, sr, f0_floor=60, f0_ceil=900, frame_period=5.)[0]
n = min(len(f), len(g)); r = librosa.feature.rms(y=y.astype(np.float32), frame_length=1024, hop_length=110)[0][:n]; n = len(r); m = np.where((f[:n] > 0) & (g[:n] > 0), 69 + 12 * np.log2(np.maximum(f[:n], 1) / 440), np.nan); m[np.abs(m - 69 - 12 * np.log2(np.maximum(g[:n], 1) / 440)) > .5] = np.nan; m[r < max(.001, .03 * np.percentile(r, 95))] = np.nan
med = np.array([np.nanmedian(m[max(0, i - 6):i + 7]) if np.isfinite(m[i]) else np.nan for i in range(n)]); runs = []; s = None
for i in range(n + 1):
    ok = i < n and np.isfinite(med[i])
    if s is not None and (not ok or abs(med[i] - np.median(med[s:i])) > .6):
        if i - s >= 14: runs.append((s, i))
        s = None
    if s is None and ok: s = i
print(f"{name}: {take['note']}, {p['speed']:.0%}, hearing {p['hear']}")
for s, e in runs:
    q, z = beat(t[s]), beat(t[e - 1]); v = float(np.median(med[s:e])); mid = (q + z) / 2; at = {k: paul.name(u[2]) for k, ns in parts.items() for u in ns if u[3:] and u[0] <= mid < u[0] + u[1]} if q > -9 else {}
    print(f'bar {b0 + int(q // 4)} beat {q % 4 + 1:.2f}  {paul.name(round(v)):4s}{100 * (v - round(v)):+4.0f}  {z - q:.2f} beats   written: ' + ', '.join(f'{k} {a}' for k, a in at.items()))
