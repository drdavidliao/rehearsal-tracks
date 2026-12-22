"""Hear changed pitches quickly: shift the notes ciab has already sung instead of having it sing them again.

    python3 ciab/shift.py score.musicxml 2-9 [--note="what changed"] [--take=TAKE] [--max=4]

Same bars, words and rhythm as a sung take of that score, other pitches, none moved more than a major third (--max, in
semitones). It takes the newest sung take that fits (or --take), moves the changed notes in its voice stems with WORLD, which
keeps the vowel's colour, replays the piano from the new score (so the piano may change freely), and mixes as ciab does.
Unchanged notes are the sung recording, untouched. It always starts from what was sung, never from a shifted take, so edits
do not wear the sound down. Otherwise it says which notes do not fit: use sing.py. It ends by measuring each shifted note.
"""
import json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sing import BOX, PY, cut
if os.path.realpath(sys.prefix) != os.path.realpath(os.path.join(BOX, 'engine/soulx/.venv')): os.execv(PY, [PY, '-W', 'ignore', *sys.argv])
import glob
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import numpy as np, pyworld as pw, soundfile as sf
sys.path.insert(0, BOX)
WORK = os.path.join(BOX, 'engine/renders/arranging-shift'); FRAME = 5.0; NAMES = 'C C# D Eb E F F# G Ab A Bb B'.split()
name = lambda m: f'{NAMES[m % 12]}{m // 12 - 1}'


def misfit(old, new, most, bar):
    """what keeps a take from being shifted into the new score, or []"""
    if list(old['parts']) != list(new['parts']): return ['the parts are not the same']
    out = []
    for p in new['parts']:
        a, b = old['parts'][p], new['parts'][p]
        if [(round(x[1], 4), *x[2:]) for x in a] != [(round(x[1], 4), *x[2:]) for x in b]: out.append(f'{p}: other words or rhythm'); continue
        out += [f'{p} {bar(n[0])}: {name(o[2])} to {name(n[2])}' for o, n in zip(old['events'][p], new['events'][p]) if abs(n[2] - o[2]) > most]
    return out


def pitch(f):
    y, sr = sf.read(f); return pw.harvest(y, sr, f0_floor=60, f0_ceil=1000, frame_period=FRAME)


def analysed(f):
    y, sr = sf.read(f); f0, t = pitch(f); return y, sr, f0, t, pw.cheaptrick(y, f0, t, sr), pw.d4c(y, f0, t, sr)


def shifted(voice, moves):
    """a voice (as analysed) with each (start s, end s, semitones) moved; outside them, the voice itself"""
    y, sr, f0, t, colour, breath = voice
    st = np.zeros(len(t))
    for a, b, d in moves: st[(t >= a) & (t < b)] = d
    k = np.hanning(9); st = np.convolve(np.pad(st, 4, 'edge'), k / k.sum(), 'valid')      # about 20 ms from one pitch to the next
    z = pw.synthesize(f0 * 2 ** (st / 12), colour, breath, sr, FRAME)[:len(y)]
    z = np.pad(z, (0, len(y) - len(z))); s = np.arange(len(y)) / sr; w = np.zeros(len(y))
    for a, b, _ in moves: w = np.maximum(w, np.interp(s, [a - .045, a - .025, b + .025, b + .045], [0, 1, 1, 0]))
    return y * (1 - w) + z * w


def main():
    began = time.time(); args = [x for x in sys.argv[1:] if not x.startswith('--')]; opt = dict((x[2:].split('=', 1) + [''])[:2] for x in sys.argv[1:] if x.startswith('--'))
    src = os.path.abspath(args[0]); a, b = map(int, (args[1] + '-' + args[1]).split('-')[:2]); most = int(opt.get('max', 4))
    os.chdir(BOX); heard = os.path.join(os.path.dirname(src), '_build', 'heard'); shutil.rmtree(WORK, ignore_errors=True); os.makedirs(WORK)
    piece = os.path.join(WORK, 'excerpt.musicxml'); bpm = cut(src, a, b, piece)
    from chorale import pipeline, room
    from pathlib import Path
    bases = []
    for d in sorted(os.listdir(heard), reverse=True):
        f = os.path.join(heard, d, 'take.json')
        if d.startswith('.') or not os.path.exists(f) or not os.path.isdir(os.path.join(heard, d, 'render')): continue
        t = json.load(open(f))
        if opt.get('take') == d or (not opt.get('take') and t['score'] == os.path.basename(src) and t['bars'] == [a, b] and t['kind'] == 'sung'): bases.append((d, t))
    if not bases: sys.exit('no sung take of these bars to start from: use sing.py')
    pool = ProcessPoolExecutor(4); stems = {}                                        # the voices are analysed while ciab reads the score
    def analyse(d):
        if d not in stems:
            r = os.path.join(heard, d, 'render'); stems[d] = {p: pool.submit(analysed, os.path.join(r, p.lower() + '.wav')) for p in json.load(open(os.path.join(r, 'render.json')))['voices']}
        return stems[d]
    analyse(bases[0][0])
    new = pipeline.build_parts(Path(piece), Path(WORK, 'parts.json'), bpm=bpm or bases[0][1]['bpm'], lang='en', literal=True)
    bar = lambda q: f'bar {a + int(q // new["timing"]["bar_q"])} beat {q % new["timing"]["bar_q"] + 1:g}'
    why = None
    for base, t in bases:
        old = json.load(open(os.path.join(heard, base, 'render', 'parts.json'))); no = misfit(old, new, most, bar) if t['bpm'] == new['bpm'] else ['another tempo']
        if not no: break
        why = why or no
    else: sys.exit('cannot be shifted, use sing.py: ' + '; '.join(why))
    was = os.path.join(heard, base, 'render')
    for f in os.listdir(was):
        if f not in ('parts.json', 'excerpt.musicxml', 'mix.wav') and not f.endswith(('.mp3', '.pkl')): shutil.copy(os.path.join(was, f), WORK)
    lead = old['lead_in']; new['lead_in'] = lead; json.dump(new, open(os.path.join(WORK, 'parts.json'), 'w'), ensure_ascii=False)
    r = json.load(open(os.path.join(WORK, 'render.json'))); r['score'] = piece; json.dump(r, open(os.path.join(WORK, 'render.json'), 'w'))
    sec = 60 / new['bpm']; count = 0; bad = []; voices = analyse(base); sung = {}
    for p in new['parts']:
        ev = [(lead + n[0] * sec, lead + (n[0] + n[1]) * sec, n[2] - o[2], n) for o, n in zip(old['events'][p], new['events'][p])]
        moves = [e[:3] for e in ev if e[2]]; count += len(moves)
        if not moves: continue
        voice = voices[p].result(); f = os.path.join(WORK, p.lower() + '.wav'); sf.write(f, shifted(voice, moves), voice[1])
        sung[p] = ([e for e in ev if e[2]], voice[2], voice[3], pool.submit(pitch, f))         # measured while ciab mixes
    choir = {p: v for p, v in r['voices'].items()}; json.dump(choir, open(os.path.join(BOX, 'choirs/arranging-shift.json'), 'w'))
    room.ROOMS['small_church'] = replace(room.ROOMS['small_church'], wet_db=-26)
    from chorale.__main__ import main as ciab
    ciab([piece, '--choir=arranging-shift', '--venue=small_church', '--literal', f'--out={WORK}', '--lang=en', f'--bpm={new["bpm"]:g}', '--mix-only']
         + (['--accompaniment=piano', '--accompaniment-style=written'] if t['piano'] else []))
    took = time.time() - began; new_take = time.strftime('%Y-%m-%d %H%M%S') + f' bars {a}-{b} shifted'; tmp = os.path.join(heard, '.' + new_take); os.makedirs(tmp)
    shutil.copy(max(glob.glob(WORK + '/*.mp3'), key=os.path.getmtime), os.path.join(tmp, 'audio.mp3')); shutil.copy(piece, os.path.join(tmp, 'score.musicxml'))
    json.dump({**t, 'score': os.path.basename(src), 'kind': 'shifted', 'from': base, 'note': opt.get('note', ''), 'took': round(took, 1)}, open(os.path.join(tmp, 'take.json'), 'w'), indent=1)
    os.rename(tmp, os.path.join(heard, new_take))
    for p, (ev, was_f, tt, now) in sung.items():
        now_f = now.result()[0]
        for s, e, d, n in ev:
            k = (tt > s + .35 * (e - s)) & (tt < e - .15 * (e - s)); x, w = now_f[k & (now_f > 0)], was_f[k & (was_f > 0)]
            if len(x) < 3 or len(w) < 3: bad.append(f'{p} {bar(n[0])}: {name(n[2])} not heard'); continue
            moved = 12 * np.log2(np.median(x) / np.median(w)); off = 12 * np.log2(np.median(x) / 440) + 69 - n[2]
            if abs(moved - d) > .3 or abs(off) > .6: bad.append(f'{p} {bar(n[0])}: {name(n[2])} is {off * 100:+.0f} cents off (moved {moved:.2f} of {d})')
    print(f'{count} notes shifted from "{base}", {count - len(bad)} land where written, {took:.0f} s'); print('\n'.join('  ' + x for x in bad))


if __name__ == '__main__': main()
