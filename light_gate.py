#!/usr/bin/env python3
"""The gate before a follow-along video is called finished: every bar's lights, rests and held notes included, against the recording.

    light_gate.py SCORE.musicxml TIMES.json MIX.mp3 [--acc ACCOMPANIMENT.mp3] [--sung "Tenor 1,Tenor 2,..."] [--ok BAR=REASON ...] [--self-test]

TIMES.json is what score_video.py saves with every run (steps/10-video-timing.md, "Timings are saved"). For each written attack the rise
of its own pitches (an unpitched part: of the whole spectrum) is read from the recording around the time its light moves. With --acc the
parts not in --sung are looked for in the accompaniment, all others in the mix; a pitch struck twice running counts once. No smoothing over time and no fitted path, so a fault
cannot be carried along as a tempo change. Three tests, each bar:
  order   no moment at or before the one before it (lights that go back);
  attack  an attack with nothing at its light (within 0.1 s) and a clear one elsewhere within 0.6 s;
  shift   the bar's attacks together fit the recording clearly better moved by more than 0.1 s.
A bar fails, passes, or is UNCHECKED (no attack that can be heard); unchecked bars are listed with the bars measured on each side, and a
run of them over 4 s long fails. Exit 1 on any failure that --ok does not name with a reason. --self-test moves one stretch at a time by
0.25 s and says how many the gate catches: the number to believe it by."""
import argparse, json, subprocess, sys, xml.etree.ElementTree as ET, zipfile
import numpy as np
SR, H, N = 22050, 220, 4096
STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def attacks(path, sung):
    """measure index -> {quarters into it: (set of pitches, unpitched?)}, for the accompaniment parts and for the sung ones"""
    z = zipfile.ZipFile(path) if path.endswith('.mxl') else None
    r = ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith('.xml') and 'META' not in n))) if z else ET.parse(path).getroot()
    names = {p.get('id'): (p.findtext('part-name') or '').strip() for p in r.iter('score-part')}; out = ({}, {})
    for p in r.findall('part'):
        o = out[names[p.get('id')] in sung]; div = 1
        for mi, m in enumerate(p.findall('measure')):
            pos = at = 0
            for e in m:
                if e.tag == 'attributes' and e.find('divisions') is not None: div = float(e.findtext('divisions'))
                elif e.tag == 'backup': pos -= float(e.findtext('duration'))
                elif e.tag == 'forward': pos += float(e.findtext('duration'))
                elif e.tag == 'note' and e.find('grace') is None and e.find('cue') is None:
                    if e.find('chord') is None: at = pos; pos += float(e.findtext('duration') or 0)
                    if e.find('rest') is not None or any(t.get('type') == 'stop' for t in e.findall('tie')): continue
                    s = o.setdefault(mi, {}).setdefault(round(at / div, 4), set())
                    if e.find('unpitched') is not None: s.add(None)
                    elif e.find('pitch') is not None:
                        s.add(12 * int(e.findtext('pitch/octave')) + 12 + STEP[e.findtext('pitch/step')] + int(float(e.findtext('pitch/alter') or 0)))
    return out


class Sound:
    """log spectrum every 10 ms; rise(pitches) = how much they grow at each moment, 0 to 1 of a clear attack"""
    def __init__(self, path):
        y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4')
        y = np.concatenate([np.zeros(SR, 'f4'), y, np.zeros(SR, 'f4')]); F = np.lib.stride_tricks.sliding_window_view(y, N)[::H]; w = np.hanning(N).astype('f4')
        self.S = np.concatenate([np.log1p(100 * abs(np.fft.rfft(F[i:i + 2000] * w, axis=1))[:, :800]).astype('f4') for i in range(0, len(F), 2000)]); self.t0 = -1 + N / 2 / SR; self.memo = {}
        self.flux = self.norm(np.maximum(0, self.grow(self.S)).mean(1))
    def grow(self, x): d = np.zeros_like(x); d[4:-4] = x[8:] - x[:-8]; return d
    def norm(self, x): return np.clip(x / max(np.percentile(x, 99), 1e-9), 0, 1)
    def rise(self, pitches):
        k = frozenset(pitches)
        if k not in self.memo:
            r = [self.flux] if None in k else []
            for m in k - {None}:
                f = 440 * 2 ** ((m - 69) / 12); g = [self.grow(self.S[:, max(1, round(f * j * N / SR) - 1):round(f * j * N / SR) + 2].max(1)) for j in (1, 2, 3) if f * j * N / SR < 790]
                r.append(np.clip(np.mean(g, 0) / 1.5, 0, 1))
            self.memo[k] = np.mean(r, 0)
        return self.memo[k]


SH = np.arange(-60, 61)                     # shifts looked at, in 10 ms
def curves(bars, sounds, att):
    """per bar: the attacks' curves (rise against shift) in the accompaniment, or else in the mix; each with its moment"""
    out, last = [], [set(), set()]          # a pitch struck again straight away rises little and fits its neighbours as well: only new ones count
    for b in bars:
        got = []
        for k, (snd, a) in enumerate(zip(sounds, att)):
            if snd is None: continue
            c = []
            for q, p in sorted(a.get(b['mi'], {}).items()):
                p, last[k] = {x for x in p if x is None or x not in last[k]}, p
                if not p or q >= b['q']: continue
                t = float(np.interp(q * 12, range(len(b['t'])), b['t'])); i = int(round((t - snd.t0) * SR / H)); r = snd.rise(p); j = i + SH
                if j[0] < 0 or j[-1] >= len(r): continue
                c.append((q, r[j]))
            if not got and c and max(v.max() for _, v in c) > .25: got = c
        out.append(got)
    return out


def judge(bars, sounds, att, lat):
    z = lambda v, s, w: v[max(0, s + 60 - w):s + 61 + w].max()
    C = curves(bars, sounds, att); res = []; flat = [(b['num'], t) for b in bars for t in b['t'][:-1]]; back = {m for (n, s), (m, t) in zip(flat, flat[1:]) if t <= s + 1e-4}
    for i, b in enumerate(bars):
        why = []
        if b['num'] in back or any(y <= x for x, y in zip(b['t'], b['t'][1:])): why.append('order: the lights go back')
        c = C[i]
        if c:
            far = []
            for q, v in c:
                near = z(v, lat, 10); s = int(np.argmax(v)) - 60
                if near < .2 and v.max() > .5 and abs(s - lat) > 10: far.append((q, s - lat))
            if far and len(far) >= max(1, len(c) / 3): why.append('attack: ' + ', '.join(f'beat {q + 1:g} {s * 10:+d} ms' for q, s in far[:4]))
            # the bar with its neighbours' nearest attacks: one shift for all, each curve widened by 30 ms
            W = [np.array([z(v, s, 3) for s in range(-40, 41)]) for _, v in c]
            if len(W) >= 3:
                T = np.mean(W, 0); s = int(np.argmax(T)) - 40
                if abs(s - lat) > 10 and T.max() > .3 and T.max() > 1.2 * T[40 + lat - 6:40 + lat + 7].max(): why.append(f'shift: {(s - lat) * 10:+d} ms')
        res.append((b, why, bool(c)))
    return res


def latency(bars, sounds, att):
    T = [v for c in curves(bars, sounds, att) for _, v in c if v.max() > .4]
    m = np.mean(T, 0)[45:76]; return int(np.argmax(m)) - 15


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('score'); ap.add_argument('times'); ap.add_argument('mix'); ap.add_argument('--acc'); ap.add_argument('--sung', default='')
    ap.add_argument('--ok', action='append', default=[]); ap.add_argument('--self-test', action='store_true'); a = ap.parse_args()
    bars = json.load(open(a.times))['bars']; inst, voc = attacks(a.score, [s.strip() for s in a.sung.split(',')])
    both = {m: {q: inst.get(m, {}).get(q, set()) | voc.get(m, {}).get(q, set()) for q in {*inst.get(m, {}), *voc.get(m, {})}} for m in {*inst, *voc}}
    sounds, att = (Sound(a.acc) if a.acc else None, Sound(a.mix)), (inst, both); lat = latency(bars, sounds, att); res = judge(bars, sounds, att, lat); ok = dict(x.split('=', 1) for x in a.ok)
    bad = 0; print(f'{len(bars)} bars; the recording reads {10 * lat:+d} ms after the lights in the middle, taken as zero')
    for b, why, seen in res:
        if why: e = ok.get(str(b['num'])); bad += not e; print(f"  {'accepted' if e else 'FAIL'} bar {b['num']} at {b['t'][0]:.2f} s: {'; '.join(why)}" + (f' ({e})' if e else ''))
    i = 0
    while i < len(res):
        if res[i][2]: i += 1; continue
        j = i
        while j < len(res) and not res[j][2]: j += 1
        x, y = res[i][0], res[j - 1][0]; s = y['t'][-1] - x['t'][0]; e = ok.get(str(x['num'])); f = s > 4 and not e; bad += f
        print(f"  {'FAIL' if f else 'unchecked'} bars {x['num']}-{y['num']} ({s:.1f} s): no attack to measure" + (f' ({e})' if e else '')); i = j
    if a.self_test:
        base = {b['num'] for b, w, _ in res if w}; hit = []
        for k, i in enumerate(range(2, len(bars) - 3, max(1, len(bars) // 24))):
            B = json.loads(json.dumps(bars)); d = .25 if k % 2 else -.25; X = [bars[i - 1]['t'][0], bars[i]['t'][0], bars[i]['t'][-1], bars[i + 1]['t'][-1]]
            for b in B: b['t'] = [t + float(np.interp(t, X, [0, d, d, 0])) if X[0] < t < X[-1] else t for t in b['t']]
            new = {b['num'] for b, w, _ in judge(B, sounds, att, lat) if w} - base; hit.append((bars[i]['num'], bool(new & {bars[j]['num'] for j in (i - 1, i, i + 1)}) or bars[i]['num'] in base))
        print(f'self-test: {sum(h for _, h in hit)} of {len(hit)} planted 0.25 s faults caught; missed at bars', [n for n, h in hit if not h])
    print('PASS' if not bad else f'NOT FINISHED: {bad} to settle'); sys.exit(bool(bad))


if __name__ == '__main__': main()
