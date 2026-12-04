#!/usr/bin/env python3
"""The input of every script here: a dance folder with dance.toml and one step table per dancer, read into moving feet.

    python3 dance/table.py DANCE          what was read: bars, dancers, steps per bar, every guess

The format is in README.md ("The input").  Everything drawn and checked comes from this file's two classes:
Dance (beats, sound, dancers) and Dancer (steps, turns, cards, and foot(), heading(), centre() at any time).

Room frame: feet, seen from above with the audience at the top.  x = to the right of someone facing the audience,
y = towards the audience.  Angles in degrees turned to the RIGHT (clockwise from above): 0 faces the audience, 90 faces
+x, 180 has the back to the audience.  Time is seconds of the sound file; a moment is written BAR:BEAT (3:1, 3:2.5)."""
import json, pathlib, re, shlex, sys, tomllib
import numpy as np

WEIGHT = ('step', 'hop', 'swivel')                      # kinds that put weight on the foot
STEPS = (*WEIGHT, 'tap', 'kick', 'slide')               # slide = the foot is put somewhere, nothing to dance
SPANS = ('turn', 'do', 'wait', 'free', 'ask', 'heel', 'near')
MOMENTS = ('cue', 'count', 'partner')
ANKLE = 55                                              # a planted foot pivots rather than twist further than this


def ease(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def fwd(a):
    """unit vector the angle points along"""
    a = np.radians(a)
    return np.stack([np.sin(a), np.cos(a)], -1)


def right(a):
    a = np.radians(a)
    return np.stack([np.cos(a), -np.sin(a)], -1)


class TableError(Exception):
    pass


def _moment(s):
    m = re.fullmatch(r'(-?\d+):(\d+(?:\.\d+)?)', s)
    if not m:
        raise TableError(f'"{s}" is not a moment (BAR:BEAT, such as 3:2 or 3:2.5)')
    return int(m[1]), float(m[2])


def _swap(s):
    """left <-> right in a text, for a mirrored copy"""
    w = {'left': 'right', 'Left': 'Right', 'LEFT': 'RIGHT', 'L': 'R', '<': '>'}
    w |= {v: k for k, v in w.items()}
    return re.sub(r'\b(left|right|Left|Right|LEFT|RIGHT|L|R)\b|[<>]', lambda m: w[m[0]], s)


def parse(path):
    """a step table -> list of records (dicts), copies not yet filled in"""
    out = []
    for n, raw in enumerate(pathlib.Path(path).read_text().splitlines(), 1):
        try:
            q = shlex.split(raw, comments=True)
            if not q:
                continue
            src = ''
            if q[-1].startswith('@'):
                src = q.pop()[1:]
            k, a = q[0], q[1:]
            r = dict(kind=k, src=src, line=n, file=str(path))
            if k == 'start':
                r.update(x=float(a[0]), y=float(a[1]), facing=float(a[2]) if len(a) > 2 else 0.0)
            elif k in STEPS:
                r.update(at=_moment(a[0]), foot=a[1], x=float(a[2]), y=float(a[3]), toes=0.0, word='')
                if r['foot'] not in ('L', 'R'):
                    raise TableError('the foot is L or R')
                for v in a[4:]:
                    if re.fullmatch(r'[-+]?\d+(\.\d+)?', v):
                        r['toes'] = float(v)
                    else:
                        r['word'] = v
            elif k == 'turn':
                r.update(at=_moment(a[0]), to=_moment(a[1]), deg=float(a[2]), path='path' in a[3:], word=next((v for v in a[3:] if v != 'path'), ''))
            elif k == 'heel':
                r.update(foot=a[0], at=_moment(a[1]), to=_moment(a[2]))
            elif k in SPANS:
                r.update(at=_moment(a[0]), to=_moment(a[1]), text=a[2:])
            elif k in MOMENTS:
                r.update(at=_moment(a[0]), text=a[1:])
            elif k == 'card':
                r.update(text=a)
            elif k == 'replace':
                r.update(b0=int(a[0].split('-')[0]), b1=int(a[0].split('-')[-1]))
            elif k == 'copy':
                r.update(who=a.pop(0) if not re.fullmatch(r'\d+(-\d+)?', a[0]) else None)
                b = [int(v) for v in a.pop(0).split('-')]
                r.update(b0=b[0], b1=b[-1], mirror=False, rotate=0.0, move=(0.0, 0.0))
                if a.pop(0) != 'to':
                    raise TableError('copy [DANCER] BARS to BAR ...')
                r['dst'] = int(a.pop(0))
                while a:
                    w = a.pop(0)
                    if w == 'mirror':
                        r['mirror'] = True
                    elif w == 'rotate':
                        r['rotate'] = float(a.pop(0))
                    elif w == 'move':
                        r['move'] = (float(a.pop(0)), float(a.pop(0)))
                    else:
                        raise TableError(f'copy does not know "{w}"')
            else:
                raise TableError(f'no such line: "{k}"')
            if k == 'heel' and r['foot'] not in ('L', 'R'):
                raise TableError('the foot is L or R')
            out.append(r)
        except (TableError, IndexError, ValueError) as e:
            raise TableError(f'{path}, line {n}: {e}   [{raw.strip()}]') from None
    return out


def fill(name, raw, seen=()):
    """records with every copy line replaced by what it copies.  raw: {dancer: parsed records}"""
    out = []
    if name in seen:
        raise TableError('tables copy each other in a ring: ' + ' -> '.join([*seen, name]))
    for r in raw[name]:
        if r['kind'] != 'copy':
            out.append(r)
            continue
        if r['who'] and r['who'] not in raw:
            raise TableError(f"{r['file']}, line {r['line']}: no dancer {r['who']}")
        src = fill(r['who'], raw, (*seen, name)) if r['who'] and r['who'] != name else list(out)
        s = -1 if r['mirror'] else 1
        d = np.radians(r['rotate'])
        n = r['dst'] - r['b0']
        got = [q for q in src if 'at' in q and r['b0'] <= q['at'][0] <= r['b1'] and q['kind'] not in ('partner', 'near')]
        if not got:
            raise TableError(f"{r['file']}, line {r['line']}: nothing to copy in bars {r['b0']}-{r['b1']}")
        for q in got:
            q = dict(q, at=(q['at'][0] + n, q['at'][1]), copied=r)
            if 'to' in q:
                q['to'] = (q['to'][0] + n, q['to'][1])
            if 'x' in q:
                x, y = s * q['x'], q['y']
                q['x'] = float(x * np.cos(d) + y * np.sin(d)) + r['move'][0]
                q['y'] = float(-x * np.sin(d) + y * np.cos(d)) + r['move'][1]
            if r['mirror']:
                if 'foot' in q:
                    q['foot'] = 'LR'[q['foot'] == 'L']
                if 'toes' in q:
                    q['toes'] = -q['toes']
                if 'deg' in q:
                    q['deg'] = -q['deg']
                if 'word' in q:
                    q['word'] = _swap(q['word'])
                if 'text' in q:
                    q['text'] = [_swap(v) for v in q['text']]
            if r['who'] and r['who'] != name and 'x' in q and q['src'] != 'guess':
                q['src'] = 'copy'                        # danced by somebody else: known, but not from this dancer
            out.append(q)
    return out


class Dancer:
    """one dancer's table as motion.  Times in seconds of the sound."""

    def __init__(s, dance, name, colour, recs):
        s.dance, s.name, s.colour = dance, name, colour
        at = lambda q: dance.at(*q)
        st = [r for r in recs if r['kind'] == 'start']
        if len(st) != 1:
            raise TableError(f'{name}: one start line, there are {len(st)}')
        s.start = st[0]
        pick = lambda *k: sorted((r for r in recs if r['kind'] in k), key=lambda r: r['at'])
        s.turns = [dict(r, a=at(r['at']), b=at(r['to'])) for r in pick('turn')]
        if any(r['b'] <= r['a'] for r in s.turns):
            raise TableError(f'{name}: a turn ends before it starts')
        s.steps = [dict(r, t=at(r['at']), n=i) for i, r in enumerate(pick(*STEPS))]
        s.do, s.wait, s.free, s.ask, s.near, s.heels = ([dict(r, a=at(r['at']), b=at(r['to'])) for r in pick(k)] for k in ('do', 'wait', 'free', 'ask', 'near', 'heel'))
        s.partners = [(at(r['at']), r['text'][0]) for r in pick('partner')]
        s.cards = [r['text'] for r in recs if r['kind'] == 'card']
        s.counts = [(at(r['at']), r['text'][0]) for r in pick('count')]
        s.cues = sorted([(at(r['at']), r['text'][0]) for r in pick('cue')] +
                        [(q['t'], '<' if q['toes'] < 0 else '>') for q in s.steps if q['kind'] == 'swivel' and q['foot'] == 'L' and abs(q['toes']) > 5])
        s._motion()

    # ---- headings: the start, plus every turn, its corners rounded
    def facing(s, t):
        """where the body faces by the table alone, corners not rounded (the checks use this)"""
        t = np.asarray(t, float)
        return s.start['facing'] + sum((r['deg'] * np.clip((t - r['a']) / (r['b'] - r['a']), 0, 1) for r in s.turns), np.zeros_like(t))

    def _motion(s):
        t0, t1 = s.dance.t0 - 1, s.dance.t1 + 1
        g = np.arange(t0, t1, 1 / 240)
        k = np.exp(-.5 * (np.arange(-48, 49) / 240 / .045) ** 2)
        s._hg, s._hv = g, np.convolve(np.pad(s.facing(g), 48, 'edge'), k / k.sum(), 'valid')
        f0 = s.start['facing']
        c = np.array([s.start['x'], s.start['y']])
        s.first = {f: np.array([*(c + (.35 if f == 'R' else -.35) * right(f0)), f0]) for f in 'LR'}
        s._f = {}
        for q in s.steps:
            q['p'] = np.array([q['x'], q['y'], float(s.heading(q['t'])) + q['toes']])
            q['z'] = (.5 if q['foot'] == 'R' else .95) if q['kind'] == 'kick' else 0.0          # the far foot higher, so that both show
        for f in 'LR':
            own = [q for q in s.steps if q['foot'] == f]
            P, Z, T, L, A = [s.first[f]], [0.0], [], [], []
            for q in own:
                # when the foot leaves the floor: .36 s before it lands, not before the other foot's last landing.  Only an
                # EARLIER beat counts: a slide of the other foot on the same beat must not cancel the swing.
                other = max((o['t'] for o in s.steps if o['foot'] != f and o['t'] < q['t'] - .01), default=-99)
                lift = q['t'] - .30 if q['kind'] == 'hop' else q['t'] - .20 if q['kind'] in ('swivel', 'slide') else max(q['t'] - .36, other + .02)
                q['lift'] = min(max(lift, T[-1] if T else -99), q['t'] - .03)
                q['from'] = P[-1]
                A.append(.5 if q['kind'] == 'hop' else 0 if q['kind'] in ('swivel', 'slide') else .30 if not Z[-1] + q['z'] else .12)
                P.append(q['p']); Z.append(q['z']); T.append(q['t']); L.append(q['lift'])
            if any(b <= a for a, b in zip(T, T[1:])):
                i = next(i for i in range(len(T) - 1) if T[i + 1] <= T[i])
                raise TableError(f"{s.name}: {f} lands twice at {own[i]['at']}")
            s._f[f] = tuple(map(np.array, (P, Z, T + [1e9], L + [1e9 - 1], A + [0])))
        w = [q for q in s.steps if q['kind'] in WEIGHT]
        s._wt = np.array([q['t'] for q in w])
        s._w = {f: np.array([.5] + [.8 if q['kind'] in ('hop', 'swivel') else float(q['foot'] == f) for q in w]) for f in 'LR'}
        c = (s.foot('L', g)[:, :2] + s.foot('R', g)[:, :2]) / 2
        k = np.exp(-.5 * (np.arange(-120, 121) / 240 / .16) ** 2)
        s._c = np.stack([np.convolve(np.pad(c[:, i], 120, 'edge'), k / k.sum(), 'valid') for i in (0, 1)], 1)

    def heading(s, t):
        return np.interp(t, s._hg, s._hv)

    def centre(s, t):
        """between the feet, smoothed: where the body is"""
        return np.stack([np.interp(t, s._hg, s._c[:, i]) for i in (0, 1)], -1)

    def foot(s, f, t):
        """x, y, angle, height, weight (0..1) at the times t -> (n, 5); a single time -> (5,)"""
        one = np.ndim(t) == 0
        t = np.atleast_1d(np.asarray(t, float))
        P, Z, T, L, A = s._f[f]
        i = np.searchsorted(T, t + 1e-9, 'right')
        j = np.minimum(i + 1, len(P) - 1)
        u = ease((t - L[i]) / (T[i] - L[i]))[:, None]
        q = P[i] + (P[j] - P[i]) * u
        u = u[:, 0]
        z = Z[i] + (Z[j] - Z[i]) * u + A[i] * np.sin(np.pi * u)
        h = s.heading(t)
        a = h + np.clip(q[:, 2] - h, -ANKLE, ANKLE)
        w = s._w[f][np.searchsorted(s._wt, t + 1e-9, 'right')]
        for r in (*s.free, *s.wait):
            w = np.where((t >= r['a']) & (t < r['b']), .5, w)
        o = np.column_stack([q[:, 0], q[:, 1], a, z, w])
        return o[0] if one else o

    def heel_up(s, f, t):
        """0..1: how far the heel is off the floor, weight on the ball (heel lines)"""
        return max([float(ease((t - r['a']) / .15) * (1 - ease((t - r['b'] + .15) / .15))) for r in s.heels if r['foot'] == f] + [0.0])

    def partner(s, t):
        got = [n for a, n in s.partners if a <= t + 1e-6] or [n for _, n in s.partners[:1]]
        return got[-1] if got else None

    def may_touch(s, other, t):
        """is this a moment when the two stand foot against foot on purpose (near lines)?"""
        t = np.asarray(t, float)
        return sum(((t >= r['a']) & (t < r['b']) for r in s.near if other in r['text']), np.zeros(t.shape, bool)).astype(bool)

    def feet_in(s, bar):
        """the bar's feet as one word: capital = takes weight, small = tap or kick; both feet at once (hop, swivel) = small pair"""
        return ''.join(q['foot'] if q['kind'] == 'step' else q['foot'].lower() for q in s.steps if q['at'][0] == bar and q['kind'] != 'slide')


class Dance:
    def __init__(s, folder, tables=None):
        """tables: {dancer: variant file}, to try another way (options.py): a whole step table, or one that starts with a line
        `replace 5-6` and gives those bars only"""
        s.dir = pathlib.Path(folder).resolve()
        c = s.conf = tomllib.load(open(s.dir / 'dance.toml', 'rb'))
        s.title = c['title']
        b = c['beats']
        if 'map' in b:
            s.B = {q['num']: list(q['beat_t']) for q in json.load(open(s.dir / b['map']))['bars']}
            ends = {q['num']: q.get('end_t') for q in json.load(open(s.dir / b['map']))['bars']}
        else:
            n, d = b.get('beats_per_bar', 4), 60 / b['bpm']
            s.B = {i + 1: [b.get('first', 0.0) + (i * n + k) * d for k in range(n)] for i in range(b['bars'])}
            ends = {}
        last = max(s.B)
        g = np.diff(s.B[last])
        s.bar_end = {i: s.B[i + 1][0] if i + 1 in s.B else ends.get(i) or s.B[i][-1] + float(g.mean() if len(g) else 1) for i in s.B}
        s.sound = s.dir / c['sound']
        s.beats = sorted((t, i, k + 1) for i, q in s.B.items() for k, t in enumerate(q))
        s.beat_t = np.array([q[0] for q in s.beats])
        s.beat_len = float(np.median(np.diff(s.beat_t)))
        s.t0 = s.B[min(s.B)][0] - c.get('lead_in', 2.0)          # may be negative: silence under the title card
        s.t1 = s.bar_end[last] + c.get('tail', 1.0)
        raw = {q['name']: parse(s.dir / q['steps']) for q in c['dancers']}
        s.names = list(raw)
        recs = {n: fill(n, raw) for n in raw}
        for n, f in (tables or {}).items():
            v = parse(s.dir / f)
            swap = next((q for q in v if q['kind'] == 'replace'), None)
            v = fill(n, {**raw, n: [q for q in v if q is not swap]})
            recs[n] = v + [q for q in recs[n] if 'at' not in q or not swap['b0'] <= q['at'][0] <= swap['b1']] if swap else v
        s.who = {q['name']: Dancer(s, q['name'], tuple(int(q['colour'].lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)), recs[q['name']]) for q in c['dancers']}
        for d in s.who.values():
            for n in [n for _, n in d.partners] + [n for r in d.near for n in r['text']]:
                if n not in s.who:
                    raise TableError(f'{d.name}: no dancer {n}')
        s.work = s.dir / 'work'

    def at(s, bar, beat=1.0):
        if bar not in s.B:
            if bar - 1 in s.B and beat == 1:
                return s.bar_end[bar - 1]
            raise TableError(f'there is no bar {bar} (beat map: {min(s.B)}-{max(s.B)})')
        t = [*s.B[bar], s.bar_end[bar]]
        if not 1 <= beat < len(t):
            raise TableError(f'bar {bar} has {len(t) - 1} beats, not {beat:g}')
        i = int(beat) - 1
        return t[i] + (beat - 1 - i) * (t[i + 1] - t[i])

    def where(s, t):
        """(bar, beat) sounding at t"""
        i = int(np.searchsorted(s.beat_t, t + 1e-6)) - 1
        return s.beats[i][1:] if i >= 0 else (min(s.B), 0)

    def label(s, t):
        return '%d:%d' % s.where(t)

    def span(s, bars=None):
        """'5-8' -> the clip's first and last moment: a bar of run-up, a beat after"""
        if not bars:
            return s.t0, s.t1
        a, b = (int(v) for v in (bars.split('-') * 2)[:2])
        return max(s.t0, s.at(a) - (s.bar_end[a] - s.at(a))), min(s.t1, s.bar_end[b] + s.beat_len)


def main():
    d = Dance(sys.argv[1])
    print(f'{d.title}: bars {min(d.B)}-{max(d.B)}, {60 / d.beat_len:.0f} bpm, {d.t0:.2f} to {d.t1:.2f} s; sound {d.sound.name}{"" if d.sound.exists() else " (MISSING)"}')
    for n, w in d.who.items():
        print(f'\n{n}: ' + '  '.join(f'{b}:{w.feet_in(b) or "-"}' for b in d.B))
        g = [f"{q['at'][0]}:{q['at'][1]:g} {q['foot']}" for q in w.steps if q['src'] == 'guess']
        print('   guesses: ' + (', '.join(g) or 'none') + ''.join(f"\n   unknown: bars {r['at'][0]}:{r['at'][1]:g} to {r['to'][0]}:{r['to'][1]:g}, {' / '.join(r['text'])}" for r in w.ask))


if __name__ == '__main__':
    try:
        main()
    except TableError as e:
        sys.exit(str(e))
