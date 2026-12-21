#!/usr/bin/env python3
"""Writes copies of a song's vector score with the sung words taken out, for the player's Words switch (LIT_SCORES.md).

    python3 player/no_words.py "song folder" ... [--dry] [--show]

The copies go in the song's `_build/no words/` under the score's own name, the dark score's too. The scores themselves aren't
touched. The player uses a copy only if it's newer than its score, so run this again after a score changes.

A line of print is the sung words when its letters, read across, are mostly a run of what the map says some part sings on
that page; its font and size then find the short lines ("oo") that are too little to tell by themselves. Hyphens and extender
lines on those lines go too. Everything else stays: tempo, dynamics, part names, rehearsal and lesson marks. --show prints
what was left in the words' font, which is where a miss would be. A scan has no text to take out, and is passed over.
"""
import argparse, collections, difflib, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ContentStream
from dark_score import mul, to_unicode, emmentaler_names, subpaths, points, PATH, PAINT

SHOW = (b'Tj', b'TJ', b"'", b'"')
CHORD = re.compile(r'([A-G][#b♯♭\uE260-\uE26F]?(maj|min|m|aj|sus|dim|aug|add|no|°|ø|\+|[0-9]|[#b♯♭\uE260-\uE26F()/])*\s*)+$')
LIGA = {0xFB00: 'ff', 0xFB01: 'fi', 0xFB02: 'fl', 0xFB03: 'ffi', 0xFB04: 'ffl'}


def letters(s):
    s = unicodedata.normalize('NFKD', s.replace('ß', 'ss'))
    return re.sub(r'[^a-z]', '', s.lower())


def font_table(page):
    out = {}
    res = page['/Resources'].get_object()
    fonts = res.get('/Font')
    for k, v in (fonts.get_object() if fonts is not None else {}).items():
        f = v.get_object(); base = str(f.get('/BaseFont', '')).split('+')[-1].lstrip('/')
        names = {}
        enc = f.get('/Encoding'); enc = enc.get_object() if enc is not None else None
        if hasattr(enc, 'get'):
            code = 0
            for d in enc.get('/Differences', []):
                if isinstance(d, (int, float)): code = int(d)
                else:
                    n = str(d).lstrip('/'); names[code] = {'hyphen': '-', 'quoteright': '’', 'fi': 'fi', 'fl': 'fl'}.get(n, n if len(n) == 1 else ''); code += 1
        out[k] = (base, to_unicode(f), names, 2 if f.get('/Subtype') == '/Type0' else 1)
    return out


def text_of(arg, font):
    if font is None: return ''
    base, uni, names, width = font
    out = ''
    for a in (arg if isinstance(arg, list) else [arg]):
        if isinstance(a, (int, float)): continue
        data = a.original_bytes if hasattr(a, 'original_bytes') else bytes(a)
        for i in range(0, len(data) - width + 1, width):
            c = int.from_bytes(data[i:i + width], 'big')
            u = uni.get(c)
            out += LIGA.get(u, chr(u)) if u else names.get(c) or (chr(c) if width == 1 else '')
    return out


def walk(ops, fonts, height):
    """each operation with, for shown text, (x, y down the page, size, font, text), and for a flat line (x0, x1, y)"""
    ctm, stack, tm, lm = (1, 0, 0, 1, 0, 0), [], (1, 0, 0, 1, 0, 0), (1, 0, 0, 1, 0, 0)
    font, size, lead, path = None, 1.0, 0.0, []
    def nl(x, y):
        nonlocal lm, tm
        lm = mul((1, 0, 0, 1, x, y), lm); tm = lm
    for i, (args, op) in enumerate(ops):
        if op in PATH: path.append((i, args, op)); continue
        if op in PAINT:
            if op != b'n' and path:
                for sub in split(path):
                    pts = points([(a, o) for _, a, o in sub], ctm)
                    if not pts or any(o in (b'c', b'v', b'y') for _, _, o in sub): continue
                    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                    if max(ys) - min(ys) < 1.1 and max(xs) - min(xs) > 1.5:
                        yield 'line', [j for j, _, _ in sub], (min(xs), max(xs), height - sum(ys) / len(ys))
            path = []
            continue
        if op == b'q': stack.append((ctm, font, size, lead))
        elif op == b'Q' and stack: ctm, font, size, lead = stack.pop()
        elif op == b'cm': ctm = mul(tuple(map(float, args)), ctm)
        elif op == b'BT': tm = lm = (1, 0, 0, 1, 0, 0)
        elif op == b'Tf': font, size = fonts.get(str(args[0])), float(args[1])
        elif op == b'TL': lead = float(args[0])
        elif op == b'Td': nl(float(args[0]), float(args[1]))
        elif op == b'TD': lead = -float(args[1]); nl(float(args[0]), float(args[1]))
        elif op == b'Tm': tm = lm = tuple(map(float, args))
        elif op == b'T*': nl(0, -lead)
        if op in SHOW:
            if op in (b"'", b'"'): nl(0, -lead)
            m = mul(tm, ctm)
            yield 'text', i, (m[4], height - m[5], round(abs(size) * (m[2] ** 2 + m[3] ** 2) ** .5, 1), font[0] if font else '', text_of(args[-1], font))


def split(path):
    out = []
    for o in path:
        if o[2] in (b'm', b're') or not out: out.append([])
        out[-1].append(o)
    return out


def covered(line, sung):
    """how much of a line's letters is runs of three or more of what one part sings"""
    best = 0
    for s in sung:
        m = difflib.SequenceMatcher(None, line, s, autojunk=False)
        best = max(best, sum(b.size for b in m.get_matching_blocks() if b.size >= min(3, len(line))))
    return best / max(len(line), 1)


def spelled(line, syll):
    """a line that is nothing but sung syllables, "Li, li, li, light." """
    ok = [True] + [False] * len(line)
    for i in range(1, len(line) + 1): ok[i] = any(ok[i - len(w)] and line[i - len(w):i] == w for w in syll if len(w) <= i)
    return ok[-1]


# instructions set in the words' font stay: they say how to play or sing
SAYS = re.compile(r'\b(ad lib|pedal|swing|swung|style|tempo|introduce|straight 8|8ths|rit|rall|cresc|dim|solo|tutti|unis|div|opt|a cappella|freely|slower|faster)\b', re.I)


def find(reader, notes):
    """per page: the operations to take out. And what was left in the words' font, to look at."""
    pages, style = [], collections.Counter()
    syll = {letters(n['word']) for n in notes} - {''}
    for k, page in enumerate(reader.pages):
        here = [n for n in notes if any(h['page'] == k for h in n['heads'])]
        sung = []
        for p in {n['part'] for n in here}: sung.append(''.join(letters(n['word']) for n in sorted((n for n in here if n['part'] == p), key=lambda n: n['start'])))
        height = float(page.mediabox.top)
        cs = ContentStream(page.get_contents(), reader) if page.get_contents() is not None else None
        items = list(walk(cs.operations, font_table(page), height)) if cs is not None else []
        text = sorted([(t[1], t[0], i, t) for kind, i, t in items if kind == 'text'], key=lambda t: t[0])
        rows = []
        for t in text:
            # a baseline, in one font and size
            for r in rows[::-1][:40]:
                if abs(r['y'] - t[0]) < .8 and r['style'] == (t[3][3], t[3][2]): r['t'].append(t); break
            else: rows.append({'y': t[0], 'style': (t[3][3], t[3][2]), 't': [t]})
        for r in rows:
            r['t'].sort(key=lambda t: (t[1], t[2]))
            # bold made by printing a letter twice, a hair apart, reads once
            r['s'] = ''.join(t[3][4] for i, t in enumerate(r['t']) if not any(u[3][4] == t[3][4] and t[1] - u[1] < .7 for u in r['t'][max(0, i - 3):i])); r['l'] = letters(r['s'])
            r['on'] = bool(sung) and len(r['l']) >= 6 and covered(r['l'], sung) > .75
            # the words hang under somebody's notes; a title at the top of a page doesn't
            r['on'] = r['on'] and any(4 < r['y'] - h['y'] < 110 and r['t'][0][1] - 30 < h['x'] < r['t'][-1][1] + 30 for n in here for h in n['heads'] if h['page'] == k)
            if r['on']: style[r['style']] += len(r['l'])
        pages.append((page, cs, items, rows, sung, here, height))
    total = sum(style.values())
    words = {s for s, n in style.items() if n > max(12, .01 * total)}
    out, left, gone, beside = [], [], 0, []
    for k, (page, cs, items, rows, sung, here, height) in enumerate(pages):
        drop, ys = set(), []
        near = [(letters(n['word']), h['x'], h['y']) for n in here for h in n['heads'][:1] if h['page'] == k and n['word']]
        left_edge = min((x for _, x, _ in near), default=0) - 12
        # a chord "A" or a part's name in the words' font isn't a word: a short line must start under a head that sings it
        under = lambda r: any(r['l'].startswith(w) and w and abs(x - r['t'][0][1]) < (16 if len(r['l']) < 3 else 40) and 4 < r['y'] - y < 110 for w, x, y in near)
        for r in rows:
            if r['style'] not in words or not r['l'] or not sung: continue
            if len(r['s'].strip()) > 1 and CHORD.match(r['s'].strip()): r['chord'] = True; continue
            if r['on'] or covered(r['l'], sung) > .6 and len(r['l']) >= 6 or (spelled(r['l'], syll) or covered(r['l'], sung) > .6) and under(r): r['hit'] = 'words'; ys.append(r['y'])
        # a second line of words just over or under a first one: another verse, or a word to sing instead
        for r in rows:
            if r['style'] in words and r['l'] and not r.get('hit') and not SAYS.search(r['s']) and len(r['l']) > 1 and not r.get('chord') and r['t'][0][1] > left_edge and any(2 < abs(r['y'] - y) < 18 for y in ys): r['hit'] = 'beside'; beside.append((k + 1, round(r['y']), r['s'].strip()))
        # words the map spells another way (an alternate language): each syllable starts under a head
        hd = [(h['x'], h['y']) for n in here for h in n['heads'] if h['page'] == k]
        for r in rows:
            if r['style'] not in words or not r['l'] or r.get('hit') or r.get('chord') or len(r['l']) < 3 or re.search(r'\d', r['s']) or SAYS.search(r['s']): continue
            t = r['t']; starts = [t[0][1]] + [b[1] for a, b in zip(t, t[1:]) if b[1] - a[1] > 1.1 * r['style'][1]]
            on = [any(abs(x - hx) < 10 and (4 < r["y"] - hy < 42 or -42 < r["y"] - hy < -4) for hx, hy in hd) for x in starts]
            if sum(on) >= .6 * len(on): r['hit'] = 'under'; beside.append((k + 1, round(r['y']), r['s'].strip()))
        ys = [r['y'] for r in rows if r.get('hit')]
        heads = [(h['x'], h['y']) for n in here for h in n['heads'] if h['page'] == k]
        for r in rows:
            # what shares a line with words and has no letters: hyphens and extenders, in any text font
            if r.get('hit') or (not r['l'] and r['s'].strip() and set(r['s']) <= set('-–—_‐ .,!?;:’\'"') and any(abs(r['y'] - y) < 2 for y in ys)):
                drop |= {t[2] for t in r['t']}; gone += len(r['l'])
            elif r['style'] in words and r['l'] and sung: left.append((k + 1, round(r['y']), r['s'].strip()))
        for kind, idx, t in items:
            if kind == 'line':
                x0, x1, y = t
                if any(-1.5 < yy - y < 3.2 or -2.5 < y - yy < 0 for yy in ys) and not any(x0 - 3 < hx < x1 + 3 and abs(hy - y) < 17 and x1 - x0 < 16 and abs(hx - (x0 + x1) / 2) < 3 for hx, hy in heads):
                    drop |= set(idx)
        out.append(drop)
    return out, left, gone, words, beside


def whole(w):
    out = PdfWriter()
    for p in w.pages: out.add_page(p)
    return out


def make(src, dst, notes):
    r = PdfReader(src)
    drops, left, gone, words, beside = find(r, notes)
    w = PdfWriter(clone_from=src)
    for page, drop in zip(w.pages, drops):
        if not drop: continue
        cs = ContentStream(page.get_contents(), w)
        cs.operations = [(([], b'T*') if o[1] in (b"'", b'"') else None) if i in drop else o for i, o in enumerate(cs.operations)]
        cs.operations = [o for o in cs.operations if o is not None]
        page.replace_contents(cs)
    if dst:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        try: w.compress_identical_objects()
        except Exception: w = whole(w)     # a source with a dangling reference (its info, say)
        with open(dst, 'wb') as f: w.write(f)
    return left, gone, words, beside



def check(src, dst, m):
    """the copy against its score, as pictures: mapped heads whose ink changed, and pixels darker than they were"""
    import numpy as np, lights_probe as L
    changed, total, ink = [], 0, 0
    if len(PdfReader(src).pages) != len(PdfReader(dst).pages): return ['pages differ'], 0, 0
    for k in range(m['pages']):
        a, b = (np.asarray(L.page(p, k, 2, 'L')).astype(int) for p in (src, dst))
        d = abs(a - b) > 60; ink += int((b < a - 60).sum())
        for n in m['notes']:
            for h in n['heads']:
                if h['page'] != k: continue
                x, y = int(h['x'] * 2), int(h['y'] * 2); total += 1
                if d[y - 7:y + 8, x - 9:x + 10].sum() > 3: changed.append((k + 1, n['bar'], n['part']))
    return changed, total, ink


if __name__ == '__main__':
    import logging; logging.getLogger('pypdf').setLevel(logging.CRITICAL)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folders', nargs='+'); ap.add_argument('--dry', action='store_true'); ap.add_argument('--show', action='store_true'); ap.add_argument('--check', action='store_true', help='compare each copy with its score')
    a = ap.parse_args()
    for f in a.folders:
        m = json.load(open(os.path.join(f, 'player map.json'))); name = os.path.basename(os.path.normpath(f))
        for key in ('score', 'score_dark'):
            if not m.get(key): continue
            left, gone, words, beside = make(os.path.join(f, m[key]), None if a.dry else os.path.join(f, '_build', 'no words', os.path.basename(m[key])), m['notes'])
            want = len(letters(''.join(n['word'] for n in m['notes'])))
            print(f'{name}: {key}: {gone} letters of words out (the map sings {want}), fonts {sorted(words)}, {len(left)} lines left in them')
            if not gone and not a.dry: os.remove(os.path.join(f, '_build', 'no words', os.path.basename(m[key]))); print('   no words found as text (a scan?): no copy')
            if a.check and gone and not a.dry and key == 'score': print('   heads changed %s of %d, new ink %d' % ((lambda c: (c[0], c[1], c[2]))(check(os.path.join(f, m[key]), os.path.join(f, '_build', 'no words', os.path.basename(m[key])), m))))
            if a.show and key == 'score':
                for l in beside: print('   taken by its place, not its spelling, page %d y %d: %s' % l)
                for l in left[:40]: print('   left, page %d y %d: %s' % l)
