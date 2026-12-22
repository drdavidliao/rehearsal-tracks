"""Singing along with a take, for serve.py: what is played (compose) and what is kept (finish).

A try is described by the page: take, hear ('all', 'piano' or a part's name, which plays with the piano), speed, clicks (how many beats of
click come first), beat (seconds a beat, in the take), a, s, z (seconds in the take: where its sound starts, where the first bar to be sung
starts, where it ends), bars. The sound played is clicks, then the take from a to z, all at the speed. The try saved beside it starts
at the same moment, so second t of one is second t of the other."""
import json, os, subprocess
import xml.etree.ElementTree as ET
import numpy as np
SR = 48000; QUIET = .0015


def lead(p): return p['clicks'] * p['beat'] / p['speed']
def sung_from(p): return lead(p) + (p['s'] - p['a']) / p['speed']


def sound(path, a, z, speed, ch):
    f = f'atrim=start={a:.6f}:end={z:.6f},asetpts=PTS-STARTPTS' + (f',atempo={speed}' if speed != 1 else '')
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-af', f, '-ar', str(SR), '-ac', str(ch), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode: raise RuntimeError(r.stderr.decode()[-200:])
    return np.frombuffer(r.stdout, np.float32).reshape(-1, ch).astype(float)


def first_note(score, part, bar):
    """MIDI pitch of the part's first note from that bar on (tied from before does not count)"""
    r = ET.parse(score).getroot(); names = {x.get('id'): x.findtext('part-name') for x in r.iter('score-part')}
    for p in r.findall('part'):
        if names[p.get('id')] != part: continue
        for m in p.findall('measure'):
            if int(m.get('number')) < bar: continue
            for n in m.findall('note'):
                if n.find('pitch') is not None and not any(t.get('type') == 'stop' for t in n.findall('tie')):
                    return 12 * int(n.findtext('pitch/octave')) + 12 + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[n.findtext('pitch/step')] + int(float(n.findtext('pitch/alter') or 0))


def compose(take, p):
    """what he hears, stereo at 48 kHz"""
    t = json.load(open(os.path.join(take, 'take.json'))); stems = t.get('stems') or []; voices = [s for s in stems if s != 'piano']
    if p['hear'] == 'all' or not stems: y = sound(os.path.join(take, 'audio.mp3'), p['a'], p['z'], p['speed'], 2)
    else:
        want = [s for s in stems if s in ('piano', p['hear'])]; parts = [sound(os.path.join(take, f'stem {stems.index(s)}.flac'), p['a'], p['z'], p['speed'], 1) for s in want]
        n = min(map(len, parts)); y = np.repeat(sum(x[:n] for x in parts), 2, axis=1); y *= min(4, .6 / max(1e-3, np.abs(y).max()))
    n = round((p['z'] - p['a']) / p['speed'] * SR); y = np.pad(y[:n], ((0, max(0, n - len(y))), (0, 0)))
    if not p['clicks']: return y
    c = np.zeros(round(lead(p) * SR)); k = np.arange(int(.05 * SR)) / SR; per = max(1, int(p.get('per') or 4))
    mine = next((v for v in voices if v != p['hear']), None) if p['hear'] in voices else (voices or [None])[0]                                       # singing along with one part: probably the other one
    m = first_note(os.path.join(take, 'score.musicxml'), mine, p['bars'][0]) if mine else None
    if m is not None:
        u = np.arange(len(c)) / SR; f = 440 * 2 ** ((m - 69) / 12); c += .07 * np.minimum(1, np.minimum(u / .03, (u[-1] - u) / .08)) * sum(np.sin(2 * np.pi * f * h * u) / h for h in (1, 2, 3))
    for b in range(p['clicks']):
        i = round(b * p['beat'] / p['speed'] * SR); w = .3 * np.sin(2 * np.pi * (1600 if b % per == 0 else 1000) * k) * np.exp(-k * 90); c[i:i + len(w)] += w[:len(c) - i]
    return np.concatenate([np.repeat(c[:, None], 2, axis=1), y])


def save(path, y): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(y.shape[1] if y.ndim > 1 else 1), '-i', '-', '-c:a', 'pcm_s16le' if path.endswith('.wav') else 'flac', '-sample_fmt', 's16', path], input=np.clip(y, -1, 1).astype(np.float32).tobytes(), check=True)


def finish(stem, p, info):
    """(facts about the try, '') when it is kept, else (None, why not). Writes STEM.flac, its first sample the first sample he heard."""
    x = np.fromfile(stem + '.pcm', np.int16).astype(float) / 32768; rate = float(info['rate'])
    if rate != SR:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(int(rate)), '-ac', '1', '-i', stem + '.pcm', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True); x = np.frombuffer(r.stdout, np.float32).astype(float)
    k = round(info['skew'] * SR); x = x[k:] if k >= 0 else np.pad(x, (-k, 0)); x = x[:round(info['seconds'] * SR)]; go = sung_from(p)
    if len(x) / SR < go + .3: return None, 'Stopped before the first bar to sing, so nothing was kept.'
    h = SR // 20; r = np.sqrt(np.mean(x[:len(x) // h * h].reshape(-1, h) ** 2, axis=1)); before = r[:max(4, int(go * 20))]; floor = np.percentile(before, 20)
    loud = r > max(QUIET, min(.01, 4 * floor))                       # singing through the lead-in raises the floor: when in doubt, keep
    if loud[max(0, int((go - 4 * p['beat'] / p['speed']) * 20)):].sum() < 4: return None, 'No singing was heard, so nothing was kept. Is the microphone up?'
    save(stem + '.flac', x); gain = min(.12 / np.percentile(r[loud], 80), .95 / np.abs(x).max(), 30)
    return {'kind': 'try', **p, 'seconds': round(len(x) / SR, 2), 'gain': round(float(gain), 3), 'device': info.get('device', ''), 'output': info.get('output', ''), 'skew': round(info['skew'], 5), 'latency': info.get('latency')}, ''
