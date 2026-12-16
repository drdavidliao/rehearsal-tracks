"""Chord symbols for a carol, worked out from its four-part harmony, for someone accompanying from them.

One symbol per beat at most (the dotted quarter in 6/8, 9/8 and 12/8, else the meter's beat note), and one wherever the
harmony changes; a beat that names the same chord as the one before adds nothing. On each beat every sounding pitch
counts for how long it sounds there, the ones struck on the beat twice over. The chord is the triad or seventh that
accounts for the most of that weight, with a seventh named only where it sounds for an eighth of the beat's weight or more and a preference for the bass as the
root. The bass on the beat, if it isn't the root, goes after a slash.

`review(carol, chords)` lists every beat where a note struck on the beat isn't in its chord (a suspension, an
appoggiatura, or a wrong chord), for a person to look at. Nothing here knows any carol.
"""
from fractions import Fraction as F

PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
KINDS = [  # (suffix, intervals, complexity cost)
    ('', (0, 4, 7), 0.0), ('m', (0, 3, 7), 0.05), ('7', (0, 4, 7, 10), 0.08), ('m7', (0, 3, 7, 10), 0.12),
    ('dim', (0, 3, 6), 0.3), ('dim7', (0, 3, 6, 9), 0.15), ('maj7', (0, 4, 7, 11), 0.45), ('sus4', (0, 5, 7), 0.4),
]
ACC = {-2: 'bb', -1: 'b', 0: '', 1: '#', 2: '##'}
KEY_ORDER = {-1: 'BEADGCF', 1: 'FCGDAEB'}


def pc(p):
    return (PC[p['step']] + p['alter']) % 12


def beat_len(meter):
    num, den = meter
    if den == 8 and num % 3 == 0:
        return F(3, 2)
    return F(4, den)


def spans(carol, bar):
    """-> [(start, end, pitch)] for every note of every voice in the bar, in quarters"""
    out = []
    for v in carol.voices:
        t = F(0)
        for e in carol.notes[v][bar]:
            for p in e['pitches']:
                out.append((t, t + e['dur'], p))
            t += e['dur']
    return out


SHARP_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
FLAT_NAMES = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']


def spell(pcn, sounding, fifths):
    """a pitch class spelled as one of the pitches that sound it, else as the key would, else plainly (sharps in a sharp
    key, flats in a flat one): a root no voice sounds must still have a name"""
    for p in sounding:
        if pc(p) == pcn:
            return p['step'] + ACC[p['alter']]
    sign = -1 if fifths < 0 else 1
    for step in 'CDEFGAB':
        for alt in (0, sign, -sign):
            if (PC[step] + alt) % 12 == pcn:
                in_key = step in KEY_ORDER.get(sign, '')[:abs(fifths)]
                if (alt == sign) == in_key or alt == 0 and not in_key:
                    return step + ACC[alt]
    return (FLAT_NAMES if fifths < 0 else SHARP_NAMES)[pcn]


def best(weights, bass_pc):
    total = sum(weights.values()) or 1
    top = None
    for root in range(12):
        for suf, ivs, cost in KINDS:
            tones = {(root + i) % 12 for i in ivs}
            inside = sum(w for k, w in weights.items() if k in tones) / total
            missing = sum(1 for i in ivs[:3] if (root + i) % 12 not in weights) * 0.12
            if len(ivs) == 4 and weights.get((root + ivs[3]) % 12, 0) < 0.12 * total:
                continue                                  # a seventh only when it sounds for a good share of the beat
            score = inside - missing - cost + (0.08 if root == bass_pc else 0)
            if top is None or score > top[0]:
                top = (score, root, suf, tones)
    return top


def work_out(carol):
    """-> [{'bar', 'at' (quarters into the bar), 'symbol', 'tones', 'bass'}] in order, one per change"""
    out, last = [], None
    for bar in carol.bars:
        bl = beat_len(carol.meter_at(bar))
        notes = spans(carol, bar)
        length = sum(e['dur'] for e in carol.notes[carol.voices[0]][bar])
        t = F(0)
        while t < length:
            end = t + bl
            w, sounding = {}, []
            for a, b, p in notes:
                lap = min(b, end) - max(a, t)
                if lap > 0:
                    w[pc(p)] = w.get(pc(p), 0) + float(lap) * (2 if a == t else 1)
                    sounding.append(p)
            if w:
                struck = [p for a, b, p in notes if a <= t < b]
                low = min(struck or sounding, key=lambda p: p['oct'] * 12 + pc(p))
                score, root, suf, tones = best(w, pc(low))
                sym = spell(root, sounding, carol.fifths) + suf
                if pc(low) != root:
                    sym += '/' + spell(pc(low), sounding, carol.fifths)
                if sym != last:
                    out.append({'bar': bar, 'at': t, 'symbol': sym, 'tones': sorted(tones)})
                    last = sym
                else:
                    out[-1].setdefault('beats', []).append((bar, t))
            t = end
    return out


def review(carol, chords):
    """-> [(bar, at, symbol, [notes struck on a beat that aren't chord tones])]"""
    from chorale.events import pname
    flat = []
    for c in chords:
        flat.append((c['bar'], c['at'], c))
        for b, t in c.get('beats', []):
            flat.append((b, t, c))
    flat.sort(key=lambda x: (carol.bars.index(x[0]), x[1]))
    out = []
    for bar, t, c in flat:
        odd = [pname(p) for a, b, p in spans(carol, bar) if a == t and pc(p) not in c['tones']]
        if odd:
            out.append((bar, t, c['symbol'], odd))
    return out
