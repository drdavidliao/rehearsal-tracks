#!/usr/bin/env python3
"""Adds each head's time (`t`) to the tied notes of a player map made before make_map.py and make_map_scan.py wrote it,
so the app can fix one note of a tie. Nothing is refitted: the times come from the map's own bar clock.

    python3 player/tie_times.py "song folder" [--xml X.musicxml] [--swing 0.62] [--write]

The MusicXML is the folder's, or whichever of its .musicxml files matches the map's tied notes best (it says which). Each
tied note of the MusicXML is found in the map by part, pitch, bar number and time (every pass of a repeated bar is tried).
A head's time is where it falls in its bar's beats, `beat_t` and `end_t`, straight in between (an offbeat eighth swung:
at two thirds of the beat where the MusicXML has <swing>, at --swing where the map was made with make_map_scan's --swing);
a continuation goes in the first pass of its bar from the head before. The first head keeps the note's start, as the
map builders do.A tied note no MusicXML here has stays one note. (Timing those from where
their heads sit between the beats on the page was tried and measured against the MusicXML's times: off by a median 65 ms
and up to 0.23 s, so it isn't done.) A voice with no part of its name is read from the part without its number (two altos
copied from one Alto part).

It prints, per map, how many tied notes got times, how far the computed first head lay from the map's start (the snap
to the stem moves starts by up to 0.15 s, so a median under 0.05 s says the matching is right), and any note whose times
don't rise from start to end, which stays one note (a map whose end was cut short). --write saves the map, keeping a copy of the old one in the folder's _build/tie-heads.
"""
import argparse, glob, json, os, shutil, statistics, sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map as mm


def bar_quarters(path):
    """each bar's length in quarters, from the first part"""
    out = []
    div = 1
    for m in ET.parse(path).getroot().find('part').findall('measure'):
        pos = top = F(0)
        for e in m:
            if e.tag == 'attributes' and e.find('divisions') is not None: div = int(e.findtext('divisions'))
            elif e.tag == 'backup': pos -= F(int(e.findtext('duration')), div)
            elif e.tag == 'forward': pos += F(int(e.findtext('duration')), div)
            elif e.tag == 'note' and e.find('chord') is None and e.find('grace') is None:
                pos += F(int(e.findtext('duration') or 0), div)
            top = max(top, pos)
        out.append(top)
    return out


def swung(q, swing, ratio):
    whole = q.numerator // q.denominator
    if q - whole != F(1, 2): return q
    if ratio is not None: return whole + F(ratio).limit_denominator(1000)
    return mm.swung(q, swing)


def at_time(bar, q, length, swing, ratio):
    """seconds of a head q quarters into this map bar"""
    bt = bar['beat_t']
    qpb = length / len(bt) if length > 0 else F(1)
    qs = swung(q, swing, ratio)
    k = min(int(qs / qpb), len(bt) - 1)
    t0 = bt[k]; t1 = bt[k + 1] if k + 1 < len(bt) else bar['end_t']
    return t0 + float((qs - k * qpb) / qpb) * (t1 - t0)


def bar_at(m, h):
    """the number of the map bar a head sits in on the page"""
    sy = [y for y in m['systems'] if y['page'] == h['page'] and y['top'] - 20 <= h['y'] <= y['bottom'] + 20]
    for b in m['bars']:
        if b['page'] == h['page'] and any(y['sys'] == b['sys'] for y in sy) and b['xa'] - 2 <= h['x'] <= b['xb'] + 2:
            return b['num']
    return None


def match(m, xml, ratio):
    """{map note index: [head times]} for the tied notes of this MusicXML found in the map, and the first heads' offsets"""
    # a voice is its part of the same name, or, with none (two altos a script copied from one Alto part), its name
    # without the number
    have = {sp.findtext('part-name') for sp in ET.parse(xml).getroot().iter('score-part')}
    voices = []
    for v in m['voices']:
        base = v['name'].rsplit(' ', 1)[0] if v['name'].rsplit(' ', 1)[-1].isdigit() else v['name']
        if v['name'] in have: voices.append((v['name'], v['key']))
        elif base in have: voices.append((base, v['key']))
    vn, swing = mm.read_voice_notes(xml, list({p_ for p_, _ in voices}))
    numbers = mm.xml_numbers(xml)
    lengths = bar_quarters(xml)
    by_num = {}
    for b in m['bars']: by_num.setdefault(b['num'], []).append(b)
    tied = {}
    for i, n in enumerate(m['notes']):
        if len(n['heads']) > 1: tied.setdefault((n['part'], n['bar'], n['midi']), []).append(i)
    out, offs = {}, []
    for name, key in voices:
        for n in vn.get(name, []):
            if len(n['heads']) < 2: continue
            mi, q = n['heads'][0]
            for bar in by_num.get(numbers[mi], []):
                t = at_time(bar, q, lengths[mi], mi in swing, ratio)
                cands = [i for i in tied.get((key, numbers[mi], n['midi']), []) if i not in out]
                if not cands: continue
                i = min(cands, key=lambda i: abs(m['notes'][i]['start'] - t))
                if abs(m['notes'][i]['start'] - t) > 0.3: continue
                # every head's time, then the ones the map has: where the map lost a head, its heads are matched to the
                # MusicXML's by the bar each sits in on the page
                times = [m['notes'][i]['start']]; prev = t
                for hb, hq in n['heads'][1:]:
                    ts = [at_time(b, hq, lengths[hb], hb in swing, ratio) for b in by_num.get(numbers[hb], [])]
                    ts = [x for x in ts if x > prev - 0.01]
                    if not ts: break
                    prev = min(ts); times.append(round(prev, 4))
                if len(times) != len(n['heads']): continue
                mh = m['notes'][i]['heads']
                if len(mh) != len(times):
                    where = [bar_at(m, h) for h in mh]
                    pick, k = [], 0
                    for j, (hb, _) in enumerate(n['heads']):
                        if k < len(mh) and where[k] == numbers[hb]: pick.append(j); k += 1
                    if k < len(mh): continue
                    times = [times[j] for j in pick]
                out[i] = times; offs.append(abs(m['notes'][i]['start'] - t))
    return out, offs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--xml')
    ap.add_argument('--swing', type=float, help="make_map_scan's --swing, for a map made with it")
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    path = os.path.join(a.folder, 'player map.json')
    m = json.load(open(path))
    ntied = sum(len(n['heads']) > 1 for n in m['notes'])
    xmls = [a.xml] if a.xml else sorted(glob.glob(os.path.join(a.folder, '*.musicxml')) + glob.glob(os.path.join(a.folder, '_build', '*.musicxml')))
    best = None
    # make_map.py swings offbeats where the MusicXML has <swing>; make_map_scan.py only at its --swing. Without --swing
    # here, both are tried and the one closer to the map's starts is kept
    for x in xmls:
        for ratio in ([a.swing] if a.swing else [None, 0.5]):
            try: got, offs = match(m, x, ratio)
            except Exception as e:
                print(f'  {os.path.basename(x)}: unreadable here ({type(e).__name__}: {e})'); break
            if got and (best is None or (len(got), -statistics.median(offs)) > (len(best[1]), -statistics.median(best[2]))):
                best = (x, got, offs)
    name = os.path.basename(os.path.normpath(a.folder))
    if best is None or not best[1]:
        print(f'{name}: no MusicXML matches the map\'s {ntied} tied notes'); return 1
    x, got, offs = best
    bad = []
    for i, ts in got.items():
        n = m['notes'][i]
        if any(b <= a_ for a_, b in zip(ts, ts[1:])) or ts[-1] >= n['end']: bad.append(n['id'])
    print(f'{name}: {len(got)} of {ntied} tied notes timed from {os.path.basename(x)}; first head vs map start: '
          f'median {statistics.median(offs):.3f} s, max {max(offs):.3f} s; times not rising: {len(bad)} {bad[:6]}')
    missing = [m['notes'][i]['id'] for i, n in enumerate(m['notes']) if len(n['heads']) > 1 and i not in got]
    if missing: print(f'  left as one note (no head times): {missing[:12]}{" ..." if len(missing) > 12 else ""}')
    if bad: print(f'  {bad} stay one note: the map\'s own times leave no room for their heads')
    if a.write:
        for i, ts in got.items():
            if m['notes'][i]['id'] in bad: continue
            for h, t in zip(m['notes'][i]['heads'], ts): h['t'] = t
        keep = os.path.join(a.folder, '_build', 'tie-heads')
        os.makedirs(keep, exist_ok=True)
        shutil.copy2(path, os.path.join(keep, 'player map (before head times).json'))
        with open(path + '.tmp', 'w') as f: json.dump(m, f, indent=0)
        os.replace(path + '.tmp', path)
        print('  written; the old map is in _build/tie-heads')
    return 0


if __name__ == '__main__':
    sys.exit(main())
