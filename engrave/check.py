#!/usr/bin/env python3
"""Is everything that the MusicXML has in the engraving, and nothing else? Are the page texts and page numbers on the pages?

    python3 engrave/check.py engrave.json [--self-test]

LilyPond's read-back (ly/score-readback.tsv, written by readback.ily from the objects it drew) against the MusicXML with the config's
corrections applied (print_has, no_extender, skip_words, move): notes (pitch, length, voice, place), rests, accidentals, ties, slurs and
beams from where to where, articulations, arpeggios, tuplets, words with their hyphens and held lines, dynamics, hairpins, other
words, pedal marks, clefs, keys, times, barlines. Then the PDF: page count, the page number and every page text on its page, names, bar
numbers and rehearsal letters, no warnings in the log; the fitted marks: none on top of another, none barely matched.
--self-test plants a fault of each kind and counts the ones found. What it can't see: whether the MusicXML has what the print has
(against_scan.py, residue.py and the overlays are for that), and where things sit on the page (overlay.py)."""
import argparse, json, os, re, sys, unicodedata
from collections import Counter
from fractions import Fraction as F
from urllib.parse import unquote
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engrave as E, musicxml as M                                             # noqa: E402
SCRIPT = {'strong-accent': 'marcato', 'detached-legato': 'portato'}
BAR = {'light-light': '||', 'light-heavy': '|.', 'dashed': '!'}


def pitch(p):
    a = F(p['alter'], 2); return f"{p['octave'] + p.get('ott', 0) - 4}:{'cdefgab'.index(p['step'])}:{a}"


def wanted(song):
    """Counter of (kind, staff or voice, moment, data...) that the file asks for"""
    out = Counter(); fr = lambda x: str(F(x)); warn = []
    for st in song.staves:
        sid = st['id']; songs = not st['group'] == 'piano'
        for k, v in enumerate(st['voices']):
            vid = f'{sid}.{k}'; bars = song.bars_of(v); slurs, _ = E.pair_slurs(bars); at = lambda e: fr((song.start[e.bar] + e.pos) / 4)
            for a, b, dashed, _ in slurs: out[('slur', vid, at(a), 'dashed' if dashed else '-', at(b))] += 1
            for mi, evs in enumerate(bars):
                bs = None
                for e in evs:
                    t = at(e) + ('g' if e.grace else '')
                    if getattr(e, 'ghost', None):
                        for p in e.pitches:
                            if p['tie']: out[('tie', vid, t, pitch(p))] += 1
                        continue
                    if e.mrest:
                        if not e.hidden and not song.unseen(st, mi): out[('mmrest', vid, t)] += 1
                        continue
                    if e.rest:
                        if not e.hidden: out[('rest', vid, t, E.dur_ly(e))] += 1
                    for p in e.pitches:
                        out[('note', vid, t, pitch(p), E.dur_ly(e))] += 1
                        if p['tie']: out[('tie', vid, t, pitch(p))] += 1
                        if p['acc']: out[('acc', vid, t, pitch(p))] += 1
                    if e.beam == 'begin': bs = t
                    elif e.beam == 'end' and bs is not None: out[('beam', vid, bs, '-', t)] += 1; bs = None
                    if e.arp: out[('arpeggio', vid, t)] += 1
                    if e.trem: out[('tremolo', vid, t)] += 1
                    for a in e.arts:
                        if a == 'breath-mark' and E.breath_above(song, st, k, e): continue
                        if a == 'breath-mark': out[('breath', vid, fr((song.start[mi] + e.end) / 4))] += 1
                        elif a == 'falloff': out[('fall', vid, t)] += 1
                        elif a in E.ARTS: out[('script', vid, t, SCRIPT.get(a, a))] += 1
                        elif f'{sid}|{song.numbers[mi]}|{a}' in song.c.get('by_hand', []): pass          # drawn with "lines"
                        else: warn.append(f'{sid} bar {song.numbers[mi]}: articulation {a} is not drawn')
                    for ty, _, num, _ in e.tuplet:
                        if ty == 'start' and num != 'none': out[('tuplet', vid, t, str(e.tmod[0]))] += 1
                    if e.gliss and f'{sid}|{song.numbers[mi]}|glissando' not in song.c.get('by_hand', []): warn.append(f'{sid} bar {song.numbers[mi]}: glissando is not drawn')
        for j, (verse, k) in enumerate(E.lyric_lines(song, st)):
            for evs in song.bars_of(E.sung_by(st)[k]):
                for e in evs:
                    if verse in e.lyrics and not e.rest and not e.grace:
                        tx, syl, ext = e.lyrics[verse]; ext = ext or any(E.held(song, st, o, e)[2] for o in st['with'].get((verse, k), [])); t = fr((song.start[e.bar] + e.pos) / 4); w = f'{sid}.words{j}'; out[('lyric', w, t, E.sung_text(tx))] += 1
                        if syl in ('begin', 'middle'): out[('hyphen', w, t)] += 1
                        if (ext or len(song.c.get('hold_to', {}).get(f"{sid}|{song.numbers[e.bar]}|{E.frac(e.pos)}", [])) > 2) and syl not in ('begin', 'middle') and f"{sid}|{song.numbers[e.bar]}|{E.frac(e.pos)}" not in song.c.get('no_extender', []): out[('extender', w, t)] += 1
    for o in song.c.get('octaves', []):
        out[('ottava', next(s['id'] for s in song.staves if tuple(s['voices'][0][:2]) == (o['part'], o['staff'])), *(fr((song.start[song.index[b]] + F(str(p))) / 4) for b, p in (o['from'],)), o['text'], fr((song.start[song.index[o['to'][0]]] + F(str(o['to'][1]))) / 4))] += 1
    done = set()
    for st in song.staves:
        pid = st['voices'][0][0]; piano = st['group'] == 'piano'; home = next(s['id'] for s in song.staves if s['voices'][0][0] == pid) if piano else st['id']; seen = set(); op = {}
        for mi, at, kind, pay, pl in E.directions(song, st):
            t = fr((song.start[mi] + at) / 4); w = home + '.marks'
            if kind == 'dyn': key = ('dyn', w, t, pay)
            elif kind == 'wedge':
                if pay[0] == 'stop':
                    if op.get(pay[1]): a, k = op.pop(pay[1]); out[('hairpin', w, a, k, t)] += 1
                    continue
                op[pay[1]] = (t, pay[0]); continue
            elif kind == 'chord': key = ('text', home + '.top', t, pay[0])
            elif kind == 'words': key = ('text', home + ('.pedal' if piano and any(re.search(r, pay[0]) for r in song.c['below']) else '.top' if piano and pl == 'above' else '.marks'), t, E.typeset(pay[0]))
            else: key = ('text', home + '.pedal', t, {'start': 'keyboardPedalPed', 'stop': 'keyboardPedalUp', 'change': 'keyboardPedalPed' if song.c.get('pedal_change') == 'ped' else 'keyboardPedalUpkeyboardPedalPed'}[pay[0]])
            if (key, piano) in done and piano: continue
            done.add((key, piano)); out[key] += 1
        ends = song.parts[pid]['ends']; n = len(song.lengths)
        for mi in range(n):
            b = [e for e in ends.get(mi, []) if e['loc'] == 'right']; nx = [e for e in ends.get(mi + 1, []) if e['loc'] == 'left']; back = any(e['repeat'] == 'backward' for e in b); fwd = any(e['repeat'] == 'forward' for e in nx)
            g = ':..:' if back and fwd else ':|.' if back else '.|:' if fwd else BAR.get(next((e['style'] for e in b if e['style']), None))
            if g: out[('bar', st['id'], fr(song.start[mi + 1] / 4), g)] += 1
        for m, p, k, stn, val in song.parts[pid]['attrs']:
            t = fr((song.start[m] + p) / 4)
            if k == 'key' and stn in (None, st['voices'][0][1]): out[('key', st['id'], t, str(val))] += 1
            elif k == 'time': out[('time', st['id'], t, f'({val[0]} . {val[1]})')] += 1
            elif k == 'clef' and stn == st['voices'][0][1]: out[('clef', st['id'], t, 'clefs.F' if 'bass' in val else 'clefs.G')] += 1
    return out, warn


def drawn(song, rows):
    out = Counter(); starts = {str(F(song.start[s['first']]) / 4) for s in song.systems}; ks = {s['id']: None for s in song.staves}; seen = {}
    for r in rows:
        kind, staff, voice, t, *d = r
        if '.align' in voice: continue
        if kind == 'note': out[(kind, voice, t, d[0], d[1].split('*')[0])] += 1
        elif kind in ('rest', 'tie', 'acc', 'script', 'lyric', 'dyn', 'text'): out[(kind, voice, t, re.sub(r'\*.*', '', d[0]) if kind == 'rest' else d[0])] += 1
        elif kind in ('slur', 'beam', 'hairpin'): out[(kind, voice, t, d[0], d[1])] += 1
        elif kind == 'ottava': out[(kind, staff, t, d[0], d[1])] += 1
        elif kind == 'tuplet': out[(kind, voice, t, d[0].split('/')[0])] += 1
        elif kind == 'arpeggio':
            if '.' in voice: out[(kind, voice, t)] = 1                     # the wave over both staves is drawn besides each staff's own
        elif kind == 'bar' and staff not in ks: continue
        elif kind == 'bar': out[(kind, staff, t, d[0].replace('|:-|', '|:'))] = 1
        elif kind in ('key', 'time', 'clef'):                               # drawn again at each line's start: only changes count
            if seen.get((kind, staff)) != d[0]: out[(kind, staff, t, d[0])] += 1
            seen[(kind, staff)] = d[0]
        else: out[(kind, voice, t)] += 1
    return out


def parts_there(song, rows):
    """a staff that two parts share, read straight against the parts: every note of each is on the staff with its length, and no other note"""
    out = []
    for st in song.staves:
        if not st.get('src'): continue
        got = {(r[3], r[4], r[5].split('*')[0]) for r in rows if r[0] == 'note' and r[1] == st['id'] and 'g' not in r[3]}; want = {}
        for v in st['src']:
            for b in song.bars_of(v):
                for e in b:
                    if not e.grace and (st.get('on') is None or e.bar in st['on']):
                        for p in e.pitches: want.setdefault((str(F((song.start[e.bar] + e.pos) / 4)), pitch(p), E.dur_ly(e)), []).append(v[0])
        out += [f"{st['id']} {place(song, k[0])}: {k[1]} {k[2]} of {want[k]} is not on the staff" for k in want if k not in got] + [f"{st['id']} {place(song, k[0])}: {k[1]} {k[2]} is in no part" for k in got if k not in want]
        for j, (verse, _) in enumerate(E.lyric_lines(song, st)): pass
        words = {(r[3], r[4]) for r in rows if r[0] == 'lyric' and r[1].startswith(st['id']) or r[0] == 'lyric' and r[2].startswith(st['id'] + '.words')}; up = {(r[3], r[4]) for r in rows if r[0] == 'lyric' and r[2].startswith(str(st.get('words_of')) + '.words')}
        for v in st['src']:
            for b in song.bars_of(v):
                for e in b:
                    for t in e.lyrics.values():
                        if not e.rest and (st.get('on') is None or e.bar in st['on']) and (str(F((song.start[e.bar] + e.pos) / 4)), E.sung_text(t[0])) not in words | up: out.append(f"{st['id']} bar {song.numbers[e.bar]} at {e.pos}: {v[0]}'s \"{t[0]}\" is not printed")
    return out


def changes(c):
    """a key, time or clef given again without a change isn't asked for"""
    last, out = {}, Counter()
    for k in sorted((k for k in c if k[0] in ('key', 'time', 'clef')), key=lambda k: F(k[2])):
        if last.get(k[:2]) != k[3]: out[k] += 1
        last[k[:2]] = k[3]
    return out + Counter({k: v for k, v in c.items() if k[0] not in ('key', 'time', 'clef')})


def place(song, t):
    if t.rstrip('g') == '?': return '?'
    x = F(t.rstrip('g')) * 4; mi = max(i for i in range(len(song.lengths)) if song.start[i] <= x); return f'bar {song.numbers[mi]} at {x - song.start[mi]}'


def compare(song, want, rows):
    got = drawn(song, rows); w = changes(want); out = []
    for k in sorted((w - got) + (got - w), key=lambda k: (F(k[2].rstrip('g')) if '?' not in k[2] else 0, k)):
        out.append(f"{'missing' if w[k] > got[k] else 'extra'}: {k[0]} {k[1]} {place(song, k[2])} {' '.join(k[3:])}")
    return out


def page_words(pdf):
    import pdfplumber
    with pdfplumber.open(pdf) as d: return [(p.extract_words(use_text_flow=False, keep_blank_chars=False, x_tolerance=1.5), p.chars) for p in d.pages]


def pages_ok(song, pages):
    out = []; first = song.systems[0]['page']; n = song.systems[-1]['page'] - first + 1; squash = lambda s: re.sub(r'\s', '', unicodedata.normalize('NFKC', s.replace('±', '–').replace('®', 'fi').replace('¯', 'fl').translate(str.maketrans('’‘ªº“”', '\'\'""""'))))      # the text layer spells curly quotes oddly; the shapes are right
    if len(pages) != n: return [f'{len(pages)} pages, {n} wanted']
    for i, (words, chars) in enumerate(pages):
        pg = first + i + 1; whole = squash(''.join(c['text'] for c in chars)); num = [t for t in song.c['texts'] if t.get('text') == '#']; shown = False
        for tn, t in enumerate(song.c['texts']):
            if not (t.get('page') == pg or (t.get('from', 999) <= pg and t.get('side') in (None, 'odd' if pg % 2 else 'even'))) or t.get('markup') or t.get('shear'): continue
            s = E.plain(t['text']).replace('#', str(pg + song.c.get('page_offset', 0)))
            if '#' in t['text']: f = next((v for k, v in song.fit.items() if k.startswith((f'text|{pg}|{tn}|', f'far|{pg}|{tn}|'))), [0, 0]); t = dict(t, x=t['x'] + f[0], y=t['y'] + f[1]); shown = any(w['text'].strip('-– ') == s.strip('-– ') and abs(w['bottom'] - t['y']) < 6 and min(abs(w['x0'] - t['x']), abs(w['x1'] - t['x']), abs((w['x0'] + w['x1']) / 2 - t['x'])) < 14 for w in words); continue
            if squash(s) not in whole: out.append(f'page {pg}: "{s}" is not on it')
        if not shown and not (pg == first + 1 and song.c.get('first_page_unnumbered')): out.append(f'page {pg}: no page number')
        for k, s in enumerate(song.systems):
            if s['page'] != pg - 1: continue
            for mi in E.number_at(song, s):
                yn = s['staves'][-1][1] + song.c['barnum_below'] if song.c.get('barnum_below') else s['staves'][0][0] - song.c.get('barnum_dy', 11); xn = E.number_x(song, s, mi); near = [c for c in chars if abs(c['bottom'] - yn) < 25 and (xn - 12 < c['x0'] < xn + 22 if song.c.get('barnum_every') else s['x0'] - 5 < c['x0'] < s['x0'] + 40)]
                if song.numbers[mi] not in re.sub(r'[^0-9]+', ' ', ''.join((' ' if a is None or abs(c['bottom'] - a['bottom']) > 2 or c['x0'] - a['x1'] > 3 else '') + (c['text'] if 'Maestro' not in c['fontname'] else '') for a, c in zip([None] + near, near))).split(): out.append(f"page {pg}: no bar number {song.numbers[mi]}")
            for nm in song.c['names'].get(str(k), {}).values():
                if squash(nm) not in whole: out.append(f'page {pg}: no name {nm}')
    return out


def fits_ok(song):
    """marks on top of one another: each mark's box from the trace, moved by its fit"""
    import pdfplumber
    pdf = os.path.join(song.dir, 'ly', 'trace.pdf'); out = []; by = song.c.get('fit_by_hand', {})
    if not os.path.exists(pdf): return ['no trace.pdf: run fit.py']
    moved = {unquote(m) for m in re.findall(r'details\.id "([^"]+)" -?\\tweak extra-offset', open(os.path.join(song.dir, 'ly', 'trace.ly')).read())}      # already moved by hand in the trace
    with pdfplumber.open(pdf) as d:
        for i, p in enumerate(d.pages):
            bx = []
            for a in p.annots:
                if not a.get('uri'): continue
                u = unquote(a['uri']); k = u.split('|')[0]; f = song.fit.get(u)
                if k in ('wedge', 'box', 'chord'): continue
                dx, dy = (f[0], f[1]) if f and u not in moved else (0, 0); bx.append((u, a['x0'] + dx, a['top'] + dy, a['x1'] + dx, a['bottom'] + dy))
            for m in range(len(bx)):
                for n in range(m):
                    (u, a, b, c, e), (v, q, r, s, t) = bx[m], bx[n]; w, h = min(c, s) - max(a, q), min(e, t) - max(b, r)
                    if w > 0 and h > 0 and w * h > .3 * min((c - a) * (e - b), (s - q) * (t - r)): out.append(f'page {i + 1}: {u} lies on {v}')
    for u, f in song.fit.items():
        if u.startswith('art') and len(f) > 2 and f[2] < min(song.c.get('like', {}).get('art', 1), .45 if 'fermata' in u else .58) and u not in by: out.append(f'{u} is barely matched ({f[2]})')
    return out


def self_test(song, want, rows, pages):
    """one planted fault per kind: a row dropped, a row doubled, a value changed; a page number and a text taken off"""
    kinds = sorted({r[0] for r in rows if '.align' not in r[2]}); bad = []; n = 0
    for k in kinds:
        ix = [i for i, r in enumerate(rows) if r[0] == k and '.align' not in r[2] and not (k == 'arpeggio' and '.' not in r[2]) and not (k == 'bar' and '.' in r[1])]
        if k in ('key', 'time', 'clef'): ix = ix[:1]
        i = ix[len(ix) // 2]; r = rows[i]; tries = {'dropped': rows[:i] + rows[i + 1:]}
        if k in ('key', 'time', 'clef'): same = [j for j in range(len(rows)) if rows[j][0] == k and rows[j][1] == r[1]]; tries = {'changed': [x if j not in same else x[:4] + ['9'] + x[5:] for j, x in enumerate(rows)]}
        elif k == 'bar': tries = {'changed': [x if j != i else x[:4] + ['zz'] for j, x in enumerate(rows)]}
        else:
            tries['moved'] = rows[:i] + [r[:3] + [str(F(r[3].rstrip('g')) + F(1, 64))] + r[4:]] + rows[i + 1:]
            if k != 'arpeggio': tries['doubled'] = rows + [r]
            if len(r) > 4 and k != 'mmrest': tries['changed'] = rows[:i] + [r[:4] + ['2:1:-1/2' if k in ('note', 'tie', 'acc') else 'x/7' if k == 'tuplet' else 'zz'] + r[5:]] + rows[i + 1:]
            if k in ('beam', 'slur', 'hairpin', 'ottava'): tries['ended elsewhere'] = rows[:i] + [r[:5] + ['1/64']] + rows[i + 1:]
        for what, rr in tries.items():
            n += 1
            if not compare(song, want, rr): bad.append(f'{k} {what}')
    num = [t for t in song.c['texts'] if t.get('text') == '#'][-1:]; mid = len(pages) // 2
    if num:
        n += 1; pg = song.systems[0]['page'] + mid + 1; s = str(pg + song.c.get('page_offset', 0)); p2 = list(pages); p2[mid] = ([w for w in pages[mid][0] if w['text'] != s], pages[mid][1])
        if not pages_ok(song, p2): bad.append('page number off')
    n += 1; p2 = list(pages); p2[0] = (pages[0][0], [])
    if not pages_ok(song, p2): bad.append('page texts off')
    n += 1
    if not pages_ok(song, pages[:-1]): bad.append('page lost')
    return n, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--self-test', action='store_true'); a = ap.parse_args(); song = E.Song(a.config); base = os.path.join(song.dir, 'ly', 'score')
    rows = [re.sub('[\u2009\u200a]', '', l).rstrip('\n').split('\t') for l in open(base + '-readback.tsv')]; want, undrawn = wanted(song); wrong = compare(song, want, rows) + parts_there(song, rows) + undrawn; pages = page_words(base + '.pdf'); pg = pages_ok(song, pages); ft = fits_ok(song)
    log = [l for l in open(base + '.log').read().splitlines() if re.search('warning|rror:', l)]; stale = [f for f in ('score.ly', 'score-readback.tsv') if os.path.getmtime(os.path.join(song.dir, 'ly', f)) < os.path.getmtime(os.path.abspath(a.config)) - 1]
    c = Counter(k[0] for k in want.elements()); print('in the file: ' + ', '.join(f'{v} {k}' for k, v in sorted(c.items())))
    for name, l in (('against the file', wrong), ('pages', pg), ('marks', ft), ('log', log), ('older than the config', stale)): print(f'{name}: {"OK" if not l else f"{len(l)} faults"}'); print('\n'.join('  ' + x for x in l[:60]), end='\n' if l else '')
    if a.self_test: n, bad = self_test(song, want, rows, pages); print(f'self-test: {n - len(bad)} of {n} planted faults found' + ('; MISSED ' + ', '.join(bad) if bad else ''))
    sys.exit(bool(wrong or pg or ft or log or stale))


if __name__ == '__main__': main()
