"""Is a take right? Its newest take (or the one named), measured from the sound:

    ~/Cowork/choir-in-a-box/engine/soulx/.venv/bin/python ciab/check_take.py HEARD_FOLDER [TAKE] [--stems]

- cursor: the player puts beat q at lead_in + q * 60 / bpm. Slides the score's note onsets along the MP3's attacks from -400 to
  +400 ms and prints where they fit best (0 = the cursor is on the sound), over the whole take and over each half (drift).
- --stems: the last render's voice stems, still in ciab's folder, must be this take's: the pitch sung in the middle of every
  note against the written one, and the notes that miss by more than 60 cents. A miss is ciab's, or the tracker's: listen.
"""
import json, os, sys
import numpy as np, librosa
from music21 import converter, chord, note
NAMES = lambda m: librosa.midi_to_note(m, unicode=False)
root = sys.argv[1]; named = [a for a in sys.argv[2:] if not a.startswith('--')]
take = named[0] if named else sorted(d for d in os.listdir(root) if os.path.exists(os.path.join(root, d, 'take.json')))[-1]
d = os.path.join(root, take); t = json.load(open(os.path.join(d, 'take.json'))); h, x = t.get('hold') or (0, 0); at = lambda q: t['lead_in'] + q * 60 / t['bpm'] + (x * min(1, q / h) if h else 0)
s = converter.parse(os.path.join(d, 'score.musicxml')); print(take)
notes = {}
for p in s.parts:
    f = p.flatten().stripTies()
    notes[p.partName] = notes.get(p.partName, []) + [(float(n.offset), float(n.quarterLength), max(x.midi for x in n.pitches)) for n in f.notes if isinstance(n, (note.Note, chord.Chord)) and 'ChordSymbol' not in n.classes and n.quarterLength > 0]
y, sr = librosa.load(os.path.join(d, 'audio.mp3'), sr=22050); hop = 110
env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, n_fft=1024); env = env / env.max(); tt = librosa.times_like(env, sr=sr, hop_length=hop, n_fft=None)
lead = 'Piano' if t['piano'] and 'Piano' in notes else next(iter(notes)); on = np.array(sorted({at(q) for q, _, _ in notes[lead]}))
lags = np.arange(-.4, .4001, .005)
def fit(o): sc = [np.interp(o + l, tt, env).mean() for l in lags]; k = int(np.argmax(sc)); return lags[k] * 1000, sc[k] / np.median(sc)
for name, o in (('whole', on), ('first half', on[:len(on) // 2]), ('second half', on[len(on) // 2:])):
    ms, sharp = fit(o); print(f'  cursor, {name}: {len(o)} {lead} onsets fit best {ms:+.0f} ms from the cursor (peak {sharp:.1f} x typical)')
if '--stems' in sys.argv:
    work = os.path.expanduser('~/Cowork/choir-in-a-box/engine/renders/arranging' + ('-shift' if t['kind'] == 'shifted' else ''))
    if open(os.path.join(work, 'excerpt.musicxml')).read() != open(os.path.join(d, 'score.musicxml')).read(): sys.exit('ciab has since sung something else: no stems for this take')
    for name in json.load(open(os.path.join(work, 'render.json')))['voices']:
        w, r = librosa.load(os.path.join(work, name.lower() + '.wav'), sr=None); f0, v, _ = librosa.pyin(w, fmin=60, fmax=1000, sr=r, frame_length=2048, hop_length=240); ft = np.arange(len(f0)) * 240 / r
        bad = []; ok = 0; cents = []
        for q, dur, m in notes[name]:
            a, b = at(q), at(q + dur); k = (ft > a + .35 * (b - a)) & (ft < b - .15 * (b - a)) & ~np.isnan(f0); bar = t['bars'][0] + int(q // 4)
            if k.sum() < 3: bad.append(f'bar {bar} beat {q % 4 + 1:g}: {NAMES(m)} not heard'); continue
            c = 1200 * np.log2(np.median(f0[k]) / librosa.midi_to_hz(m)); cents.append(c)
            if abs(c) <= 60: ok += 1
            else: bad.append(f'bar {bar} beat {q % 4 + 1:g}: {NAMES(m)} sung {c:+.0f} cents')
        print(f'  {name}: {ok} of {len(notes[name])} notes in tune (median {np.median(cents):+.0f} cents)'); print('\n'.join('    ' + b for b in bad))
