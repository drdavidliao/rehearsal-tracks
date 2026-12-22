"""Does the arrangement sound like its notes? Measures the pitch Paul sings under every note of Part I and II, and which keys the piano sounds.

    PYTHON_WITH_LIBROSA ciab/check_sound.py PICKS_FOLDER TAKE
"""
import json, os, sys
import numpy as np, librosa
import pick
D, take = sys.argv[1:3]; T = json.load(open(os.path.join(take, 'take.json'))); S = pick.Study(os.path.join(take, 'show.musicxml'), T['pick']); P = pick.Picks(D, S); s = json.load(open(os.path.join(D, 'sound.json'))); sec = 60 / T['bpm'] / 24; f = lambda t: os.path.join(D, 'sound', f"{s['version']}-{s['stage']} {t}.flac")
print('sound of version', s['version'], 'stage', s['stage'], '| picks at version', P.st['version'], '| still waiting', len(s['waiting'])); bad = 0
for t in ('I', 'II'):
    y, sr = librosa.load(f(t), sr=16000); notes = []
    for e in sorted(P.st['targets'][t]['ev'], key=lambda e: e['q']):
        m = pick.midi(e['n'][0])
        if e.get('ts') and notes and notes[-1][2] == m and notes[-1][1] == e['q']: notes[-1][1] += e['d']
        else: notes.append([e['q'], e['q'] + e['d'], m])
    off = []; mask = np.zeros(len(y), bool)
    for a, b, m in notes:
        i, j = (int((T['lead_in'] + q * sec) * sr) for q in (a, b)); mask[max(0, i - sr // 5):j + sr // 5] = True; k = i + (j - i) // 7; z = y[k:max(k + 1600, j - (j - i) // 10)]
        f0 = librosa.yin(z, fmin=70, fmax=700, sr=sr, frame_length=1024, hop_length=128); v = librosa.feature.rms(y=z, frame_length=1024, hop_length=128)[0][:len(f0)]; f0 = f0[v > .45 * v.max()]; c = (69 + 12 * np.log2(np.median(f0) / 440) - m); off.append(c)
        if abs(c) > .6: bad += 1; print('  ', t, 'bar', a // 96 + 1, 'beat', a % 96 / 24 + 1, 'written', m, 'sung', round(m + c, 2))
    quiet = float(np.sqrt(np.mean(y[~mask] ** 2))) if (~mask).any() else 0; loud = float(np.sqrt(np.mean(y[mask] ** 2))) if mask.any() else 0
    print(t, len(notes), 'notes, median', round(float(np.median(off)), 2) if off else '-', 'semitones off, worst', round(max(map(abs, off)), 2) if off else '-', '| level under notes', round(loud, 3), 'elsewhere', round(quiet, 4))
    if quiet > .003: bad += 1; print('   sound where nothing is written')
y, sr = librosa.load(f('P'), sr=22050); hop = 512; C = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.midi_to_hz(28), n_bins=72)); ev = [(e['q'], e['d'], pick.midi(n)) for t in 'RL' for e in P.st['targets'][t]['ev'] for n in e['n'] if not e.get('ts') and not e.get('tr')]; miss = 0; mask = np.zeros(len(y), bool)
for q, d, m in ev:
    i = int((T['lead_in'] + q * sec) * sr / hop); mask[max(0, i * hop - 2000):int(i * hop + (d * sec + 2) * sr)] = True; w = C[:, i + 2:i + 8].mean(1); k = m - 28
    if 0 <= k < 60 and max(w[k], w[k + 12] if m < 48 else 0) < .06 * w.max(): miss += 1; print('   piano bar', q // 96 + 1, 'beat', q % 96 / 24 + 1, 'key', m, 'weak') if miss < 8 else None
print('piano', len(ev), 'keys,', miss, 'not heard'); bad += miss; print('no faults' if not bad else f'{bad} TO LOOK AT')
