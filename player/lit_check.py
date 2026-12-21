#!/usr/bin/env python3
"""Checks what the lit score would show, for songs, against their maps and scores (LIT_SCORES.md). No window, no sound.

    python3 player/lit_check.py "song folder" ...

For each song: every sung note of the map is lit, on its own heads, within 0.23 s of its own start and no other light is on; every
part's heads lie inside the strip of print its staff is cut to; and every pass of a repeat is lit. It prints what fails. The
lights are compared with the map, so a map that's wrong in itself passes: pitch_guide.py and listening are for that.
"""
import collections, json, os, subprocess, sys
APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.build/release/RehearsalPlayer')


def check(folder, j=None):
    m = json.load(open(os.path.join(folder, 'player map.json')))
    j = j or json.loads(subprocess.run([APP, '--lit-json', folder], capture_output=True, check=True).stdout)
    keys = [v['key'] for v in m['voices']] if m.get('voices') else None
    bad = []
    at = collections.defaultdict(list)
    for v, p, x, y, a, b in j['lights']: at[(int(v), int(p), x, y)].append((a, b))
    if keys:
        for n in m['notes']:
            v = keys.index(n['part'])
            for i, h in enumerate(n['heads']):
                t = h['t'] if i and h.get('t') is not None else n['start']
                till = n['heads'][i + 1]['t'] if i + 1 < len(n['heads']) and n['heads'][i + 1].get('t') is not None else n['end'] if n['heads'][0].get('t') is not None or len(n['heads']) == 1 else None
                got = [(a, b) for a, b in at[(v, h['page'], h['x'], h['y'])] if abs(a - t) < .23]
                if not got: bad.append(('not lit', n['id'], i, round(t, 2)))
                elif till and not any(abs(b - till) < .3 for a, b in got): bad.append(('goes out at the wrong time', n['id'], i, round(till, 2), [round(b, 2) for a, b in got]))
        heads = collections.defaultdict(list)
        for n in m['notes']:
            v = keys.index(n['part'])
            for i, h in enumerate(n['heads']): heads[(v, h['page'], h['x'], h['y'])].append(n)
        for k, spans in at.items():
            for a, b in spans:
                # each light belongs to a note with that head; on a later pass its bar must be one being played then
                if not any(n['start'] - .25 < a and b < n['end'] + .3 for n in heads[k]):
                    bars = [q for q in m['bars'] if q['beat_t'][0] - .3 <= a < q['end_t'] + .05]
                    if not any(q['num'] == n['bar'] for q in bars for n in heads[k]) and not any(len(n['heads']) > 1 for n in heads[k]): bad.append(('stray light', k, a))
    # the strips
    staves, two, holes = 0, [], []
    def home(p, y): return min((s for s in j['systems'] if s['p'] == p), key=lambda s: max(s['staves'][0][0] - y, y - s['staves'][-1][1], 0))
    for s in j['systems']:
        staves = max(staves, len(s['staves']))
        strips = collections.defaultdict(list)
        for i, vs in enumerate(s['singers']):
            for v in vs: strips[v].append((s['cuts'][i], s['cuts'][i + 1]))
        for (w, p, x, y), _ in at.items():
            if p == s['p'] and s is home(p, y) and not any(lo - 1 <= y <= hi + 1 for lo, hi in strips[w]):
                bad.append(('outside its strip', keys[w] if keys else w, 'page', p + 1, 'system', s['s'], round(y)))
        # a strip must hold the whole of its own staff
        for i, (lo, hi) in enumerate(s['staves']):
            if s['cuts'][i] > lo + .5 or s['cuts'][i + 1] < hi - .5: bad.append(('cut through a staff', 'page', s['p'] + 1, 'system', s['s'], 'staff', i + 1))
        # a part on a staff that isn't its usual one, to look at
        for v, st in strips.items():
            if len(st) > 1: two.append((keys[v] if keys else v, s['p'] + 1, s['s']))
    # a staff that wasn't found leaves a hole, or two voice parts of an open score on one staff
    usual = collections.Counter(tuple(tuple(v) for v in s['singers'] if v) for s in j['systems']).most_common(1)[0][0]
    for s in j['systems']:
        gaps = [b[0] - a[1] for a, b in zip(s['staves'], s['staves'][1:])]
        sure = sorted(gaps)[len(gaps) // 2] if gaps else 0
        if any(g > 1.9 * sure + 16 for g in gaps) or len(gaps) < 1: holes.append((s['p'] + 1, s['s'], len(s['staves'])))
        elif all(len(v) == 1 for v in usual) and len(usual) > 2 and any(len(v) > 1 for v in s['singers']): holes.append((s['p'] + 1, s['s'], len(s['staves']), 'parts share a staff'))
    none = [(s['p'] + 1, s['s']) for s in j['systems'] if sum(b - a > 8 for a, b in s['staves']) < 2]
    short = [(s['p'] + 1, s['s'], len(s['staves'])) for s in j['systems'] if not any(s['singers'])]
    # repeats
    seen, dark = {}, []
    for b in j['bars']:
        lit = any(b['t'][0] - .05 <= l[4] < b['e'] - .05 for l in j['lights'])
        if b['n'] in seen and seen[b['n']] and not lit: dark.append((b['n'], b['pass'] + 1))
        seen.setdefault(b['n'], lit)
    return bad, none, short, dark, staves, len(j['lights']), two, holes


if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    fs = sys.argv[1:]
    with ThreadPoolExecutor(6) as ex:
        for f, r in zip(fs, ex.map(check, fs)):
            bad, none, short, dark, staves, n, two, holes = r
            kinds = collections.Counter(b[0] for b in bad)
            print(f'{os.path.basename(os.path.normpath(f))[:34]:34} {n:5} lights, up to {staves} staves;', 'ok' if not (bad or dark or holes) else '', dict(kinds) or '', bad[:3] or '', f'piano only: {short[:4]}' if short else '', f'later passes dark {dark[:8]}' if dark else '', f'one staff found {len(none)}' if none else '', f'on two staves {len(two)}: {two[:3]}' if two else '', f'a staff missed? {len(holes)}: {holes[:5]}' if holes else '')
