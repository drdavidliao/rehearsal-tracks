#!/usr/bin/env python3
"""The player map of an engraved PDF, made aside and compared with the scan's map before anything live is touched.

    python3 engrave/map.py engrave.json            -> "player map (engraved).json" beside the config, and a comparison with the live map
    python3 engrave/map.py engrave.json --swap     once the comparison is clean: the live map kept as "player map (scan).json"
                                                   beside the config, the engraved one put in its place

player/make_map.py runs on the engraved PDF in a folder of links to the song's, so it writes nothing there. Config keys, under
"map": staff {part: label}, layout ["6=T1,T2,..."], names ["pattern=label"], times (the song's timing JSON), xml (if not the config's).
Sound (stems, voices, trims, times of bars) stays the live map's; what the new map brings is where things are on the page."""
import argparse, json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); RT = os.path.dirname(HERE)


def beats(n, layout, xml):
    """beats no voice starts a note on: at the print's own column (layout.json) or between its neighbours, where make_map can only
    spread them evenly. A beat a voice sings on stays at its heads."""
    sys.path.insert(0, RT + '/player'); import make_map
    from fractions import Fraction as F
    cols = [b['at'] for p in layout['pages'] for s in p['systems'] for b in s['bars']]; meters = make_map.xml_meters(xml); seen = {}
    sung = {(h['page'], round(h['x'], 1)) for x in n['notes'] for h in x['heads']}
    for b in n['bars']:
        i = b['index'] if 'index' in b else b['num'] - n['bars'][0]['num']
        if i >= len(cols) or not cols[i]: continue
        L = float(make_map.beat_len(meters[i])); at = {float(F(q)): x for q, x, *_ in cols[i]}; own = [any(p == b['page'] and abs(x - hx) < .2 for p, hx in sung) for x in b['beat_x']]
        off = [x - at[k * L] for k, x in enumerate(b['beat_x']) if own[k] and k * L in at]; o = sum(off) / len(off) if off else n.get('_off', 2.5); ks = sorted(at)
        for k in range(len(b['beat_x'])):
            if own[k]: continue
            q = k * L; lo = [v for v in ks if v <= q]; hi = [v for v in ks if v >= q]
            if not lo: continue
            x = at[lo[-1]] if q in at else at[lo[-1]] + ((at[hi[0]] if hi else b['xb']) - at[lo[-1]]) * (q - lo[-1]) / ((hi[0] if hi else max(len(b['beat_x']) * L, q + .01)) - lo[-1])
            b['beat_x'][k] = round(x + o, 2)


def moved(old, cfg, pdf, m):
    """the live map with every head, bar and beat where the engraved PDF has it (config "map": {"move": true}): a head goes to the notehead
    the PDF draws nearest to its old place, and must lie where its part's note in the MusicXML says. Sound and times stay as they are."""
    sys.path[:0] = [HERE, RT + '/player']; import engrave as E, musicxml as M, pdfplumber
    song = E.Song(cfg); dx, dy = m.get('shift', (0, 0)); n = json.loads(json.dumps(old)); lost = []; heads = {}; p0 = song.systems[0]['page'] - len(song.c.get('front', [])); names = {E.GLYPHS[k] for k in E.GLYPHS if k.startswith('notehead')}
    with pdfplumber.open(pdf) as d:
        n['page_height'] = float(d.pages[0].height); n['pages'] = len(d.pages)
        for i, p in enumerate(d.pages): heads[i] = [((c['x0'] + c['x1']) / 2, float(p.height) - c['matrix'][5]) for c in p.chars if 'Maestro' in c['fontname'] and ord(c['text'][0]) in names]
    old0 = old['bars'][0]['page'] - p0; byp = {}                                                   # the map's pages against the layout's
    for s in song.systems: byp.setdefault(s['page'], []).append(s)
    import make_map; meters = make_map.xml_meters(os.path.join(song.dir, song.c['musicxml'])); drawn = {}
    for s in song.systems:                                                                       # {(page, part, midi): [(x, y, bar, pos, like the file's note)]}
        for sid, (top, bot) in zip(s['show'], s['staves']):
            for v in (lambda t: t.get('src') or t['voices'])(next(t for t in song.staves if t['id'] == sid)):
                for b in s['bars']:
                    mi = song.index[str(b['num'])]; at = {E.F(q): x for q, x, *_ in b.get('at', [])}
                    for e in song.bars_of(v)[mi]:
                        for q in e.pitches if not e.hidden else ():
                            y = (top + bot) / 2 - (E.note_height(q) - M.MIDLINE[song.clef_at(v, mi, e.pos)]) * song.ss / 2; x = at.get(e.pos, 0) + .64 * song.ss
                            near = [g for g in heads[s['page'] - p0] if abs(g[1] - y) < .4 and abs(g[0] - x) < 2.2 * song.ss]
                            if near: c = min(near, key=lambda g: abs(g[0] - x)); drawn.setdefault((s['page'], v[0], E.midi_of(q)), []).append((*c, mi, e.pos, v[0], song.start[mi] + e.pos, song.start[mi] + e.end))
    for x in n['notes']:
        parts = m['staff'][x['part']]; parts = parts if isinstance(parts, list) else [parts]; mi = song.index.get(str(x['bar'])); last = who = till = None; note = x['midi']
        for j, h in enumerate(x['heads']):
            g = [c for p in parts for c in drawn.get((h['page'], p, note), [])]
            if not j: pos = E.F(round((x['beat'] - 1) * float(make_map.beat_len(meters[mi])) * 48), 48); own = [c for c in g if c[2] == mi and abs(c[3] - pos) < E.F(1, 12)]
            else: own = [c for c in g if (c[2], c[3]) > last and c[4] == who]; own = [c for c in own if c[5] == till] or sorted(own, key=lambda c: (c[2], c[3]))[:1]      # the tie goes on to the next note of its pitch
            if not own and not j:                                                        # the print has another note here than the file the map was made from (print_has): its head
                other = [(abs(midi - note), midi, c) for (pg, p, midi), cs in drawn.items() for c in cs if pg == h['page'] and p in parts and abs(midi - note) <= 2 and c[2] == mi and abs(c[3] - pos) < E.F(1, 12)]
                if other: note = min(other)[1]; own = [c for _, midi, c in other if midi == note]
            if not own: lost.append(f"{x['part']} bar {x['bar']} beat {x['beat']} {x.get('word')}: head {j + 1} on page {h['page']} at {h['x']:.1f},{h['y']:.1f} is not drawn"); last = (mi, E.F(0)); continue
            c = min(own, key=lambda c: abs(c[0] - h['x'] - dx) + 3 * abs(c[1] - h['y'] - dy)); last, who, till = (c[2], c[3]), c[4], max(o[6] for o in own if (o[0], o[1], o[5]) == (c[0], c[1], c[5]))
            if abs(c[0] - h['x'] - dx) > 15 or abs(c[1] - h['y'] - dy) > 4: lost.append(f"{x['part']} bar {x['bar']} beat {x['beat']} {x.get('word')}: head {j + 1} moved far, page {h['page']} {h['x']:.1f},{h['y']:.1f} to {c[0]:.1f},{c[1]:.1f}")
            h['x'], h['y'] = round(c[0], 2), round(c[1], 2)
    where = {str(b['num']): (s, b) for s in song.systems for b in s['bars']}; F = E.F
    for b in n['bars']:
        s, l = where[str(b['num'])]; i = song.index[str(b['num'])]; L = float(make_map.beat_len(meters[i])); at = {float(F(q)): x for q, x, *_ in l.get('at', [])}; ks = sorted(at); b['xa'], b['xb'] = round(l['xa'], 2), round(l['xb'], 2); out = []
        for k in range(len(b['beat_x'])):
            q = k * L; lo = [v for v in ks if v <= q]; hi = [v for v in ks if v >= q]
            if not lo: out.append(round(b['beat_x'][k] + dx, 2)); continue
            end = float(song.lengths[i]); out.append(round(.65 * song.ss + (at[q] if q in at else at[lo[-1]] + ((at[hi[0]] if hi else l['xb']) - at[lo[-1]]) * (q - lo[-1]) / ((hi[0] if hi else max(end, q + .01)) - lo[-1])), 2))
        b['beat_x'] = out
    for a in n['systems']:
        s = byp[a['page']][a['sys']]; a['top'], a['bottom'] = round(s['staves'][0][0], 2), round(s['staves'][-1][1], 2)
    return n, lost


def stage(song, new, pdf):
    """the dark copy, the word-free copies and lit_check, as the player will find them once the map is live"""
    run = lambda *x: print((lambda r: (r.stdout + r.stderr).strip()[-2500:])(subprocess.run([sys.executable, *x], capture_output=True, text=True)))
    run(RT + '/player/dark_score.py', os.path.join(song, pdf), os.path.join(song, pdf[:-4] + ' (dark).pdf'))
    with tempfile.TemporaryDirectory() as t:
        t = os.path.join(t, os.path.basename(song)); os.mkdir(t)
        for f in os.listdir(song):
            if f != 'player map.json': os.symlink(os.path.join(song, f), os.path.join(t, f))
        shutil.copy2(new, os.path.join(t, 'player map.json'))
        run(RT + '/player/no_words.py', t, '--show'); run(RT + '/player/lit_check.py', t)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--swap', action='store_true'); a = ap.parse_args()
    d = os.path.dirname(os.path.realpath(a.config)); c = json.load(open(a.config)); m = c['map']; song = os.path.realpath(os.path.join(d, c.get('song', '../..'))); new = os.path.join(d, 'player map (engraved).json'); live = os.path.join(song, 'player map.json')
    pdf = os.path.basename(os.path.join(d, c['out'])); old = json.load(open(live)); kept = os.path.join(d, 'player map (scan).json')
    if old['score'] == pdf: old = json.load(open(kept))
    sound = old
    if m.get('from'): old = json.load(open(os.path.join(d, m['from'])))            # the scan laid flat (flat.py): its places, which must be the live map's notes and times
    strip = lambda o: [{k: v for k, v in x.items() if k != 'heads'} for x in o['notes']]
    if m.get('from') and (strip(old) != strip(sound) or any(old[k] != sound[k] for k in ('stems', 'voices', 'offset', 'music_end') if k in sound) or [b['beat_t'] for b in old['bars']] != [b['beat_t'] for b in sound['bars']]): sys.exit(f"{m['from']} is of another state of the live map: run flat.py again")
    if m.get('move') and not a.swap:
        n, lost = moved(old, a.config, os.path.join(song, pdf), m); n['score'] = pdf; n['score_dark'] = pdf[:-4] + ' (dark).pdf'; json.dump(n, open(new, 'w'), indent=0); print(f'{len(lost)} heads without a sure place' + ''.join('\n  ' + x for x in sorted(lost, key=lambda t: "not drawn" not in t)[:40]))
    elif not a.swap:
        with tempfile.TemporaryDirectory() as t:
            for f in os.listdir(song):
                if f != 'player map.json': os.symlink(os.path.join(song, f), os.path.join(t, f))
            xml = m.get('xml') or os.path.relpath(os.path.join(d, c['musicxml']), song); stems = [f'{k}={v}' for k, v in old['stems'].items()]
            r = subprocess.run([sys.executable, RT + '/player/make_map.py', t, '--reader-pdf', pdf, '--score', pdf, '--xml', xml, '--stems', *stems, '--staff', *[f'{k}={v}' for k, v in m['staff'].items()], '--layout', *m['layout'],
                                *(['--names', *m['names']] if m.get('names') else []), '--times', os.path.join(d, m['times'])], capture_output=True, text=True)
            print((r.stdout + r.stderr)[-3500:])
            if r.returncode: sys.exit(1)
            n = json.load(open(os.path.join(t, 'player map.json')))
        for k in old:
            if k not in n or k in ('stems', 'voices', 'offset', 'tempo', 'music_end'): n[k] = old[k]
        beats(n, json.load(open(os.path.join(d, 'layout.json'))), os.path.join(d, c['musicxml']))
        n['score'] = pdf; n['score_dark'] = pdf[:-4] + ' (dark).pdf'; json.dump(n, open(new, 'w'), indent=0)
    n = json.load(open(new)); bad = []; key = lambda x: (x['part'], x['bar'], round(x['beat'], 3), x['midi'])
    A, B = {}, {}
    sh = m.get('shift', (0, 0)); old = json.loads(json.dumps(old))
    for x in old['notes']:
        for h in x['heads']: h['x'] += sh[0]; h['y'] += sh[1]
    for b in old['bars']: b['xa'] += sh[0]; b['xb'] += sh[0]; b['beat_x'] = [v + sh[0] for v in b['beat_x']]
    for s, t in ((old, A), (n, B)):
        for x in s['notes']: t.setdefault(key(x) + (round(x['start'], 2),), []).append(x)
    for k in sorted(set(A) ^ set(B), key=str): bad.append(('only in the live map: ' if k in A else 'only in the new map: ') + str(k))
    off = 0; far = 0
    for k in set(A) & set(B):
        for x, y in zip(A[k], B[k]):
            if x.get('word') != y.get('word'): bad.append(f'{k}: word {x.get("word")!r} / {y.get("word")!r}')
            if abs(x['end'] - y['end']) > .03: bad.append(f'{k}: ends {x["end"]} / {y["end"]}')
            if len(x['heads']) != len(y['heads']): bad.append(f"{k}: {len(x['heads'])} heads / {len(y['heads'])}"); continue
            for p, q in zip(x['heads'], y['heads']):
                e = max(abs(p['x'] - q['x']), abs(p['y'] - q['y'])); far = max(far, e)
                if p['page'] != q['page'] or e > 4: bad.append(f"{k}: head at {p['page'], p['x'], p['y']} / {q['page'], q['x'], q['y']}")
    for x, y in zip(old['bars'], n['bars']):
        if (x['num'], x['page'], x['letter']) != (y['num'], y['page'], y['letter']) or abs(x['xa'] - y['xa']) > 4 or abs(x['xb'] - y['xb']) > 4 or any(abs(u - v) > .02 for u, v in zip(x['beat_t'], y['beat_t'])): bad.append(f"bar {x['num']}: {[x[k] for k in ('page', 'xa', 'xb', 'letter')]} / {[y[k] for k in ('page', 'xa', 'xb', 'letter')]}")
        if len(x['beat_x']) != len(y['beat_x']) or any(abs(u - v) > 8 for u, v in zip(x['beat_x'], y['beat_x'])): bad.append(f"bar {x['num']}: beats at {x['beat_x']} / {y['beat_x']}")
    if len(old['bars']) != len(n['bars']) or len(old['systems']) != len(n['systems']): bad.append('bars or systems: another number')
    print(f"{len(n['notes'])} notes, {len(n['bars'])} bars; heads within {far:.1f} pt of the scan's; {len(bad)} differences"); print('\n'.join('  ' + b for b in bad[:40]))
    if not a.swap: stage(song, new, pdf)
    if a.swap:
        if not os.path.exists(kept): shutil.copy2(live, kept)
        shutil.copy2(new, live); print('live map now shows', pdf)


if __name__ == '__main__': main()
