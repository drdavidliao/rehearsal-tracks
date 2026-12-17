"""Plates: a song's lyric video and memorization lesson frames drawn from its lyric sheet plan alone, before any
audio exists (SKILL.md 10.1 and 10.5), each build checked.

    python3 -m memorize.plates PLAN.json [-o OUT_DIR] [--at 20,75] [--part Bass] [--kinds KINDS.json]

OUT_DIR (default: the plan's folder's _build/plates/) gets:
  lyric plate.png                 the 16:9 lyric video's page, unlit (sections shaded by kind, the lesson's header,
                                  no chapter strip: the sheet at the full height)
  lyric still @20s.png            with the lights it would show at 20 s, every part in its colour
  lyric still, Bass @20s.png      the same in that part's own video (its colour where it sings, others grey)
  lesson 1 full sheet.png         the memorization lesson's states, with its chapter strip (equal shares here: the
  lesson 2 block NN <name>.png    real lesson sizes them by running time): the whole sheet; each section spotlit
  lesson 3 key words.png          with the rest darkened (block by block); key words only; pictures only
  lesson 4 pictures.png
  plates check.txt                the checks below, what each found
The lights' times are nominal: the lyrics file's tempo marks as written, repeats unrolled, from the first downbeat,
fermatas not held (default --at: a quarter, half and three quarters of the way through). Section kinds come from the
plan's sections ("kind"); --kinds (a JSON object, section key -> kind) supplies them for an older plan without
touching it (a heading printed twice is keyed "Chorus", "Chorus 2", ... as the lessons key it).

Checks, on every build (exit status 1 if any fails):
  rows      every row of the plan is on the plate: each of its words has a box and is drawn
  kinds     every section has a kind with a shade
  boxes     no section box overlaps another, and none runs off the screen or into the header or the strip
  clipped   no word, tag, dot or emoji is drawn outside the screen, and no word outside its section's box
  same      the lyric plate is the lesson's full-sheet plate apart from the strip and the scale (pixels compared
            after scaling and a 2 px blur, same header)
  header    the title and the centred label one size on every plate (the song's header fitted once); on every plate
            the title, bar number, label and each legend entry are apart and on the screen (a long
            title and label: memorize/draw.py shrinks the label, then the title); the strip's playhead (placed where
            it is clear) crosses no chip label
  keywords  the key-word plate shows every word the sheet sets bold (the plan's key words, in their rows) and no other
  lights    on every still, each syllable is lit as the parts singing it then say (from the plan, not the drawing
            code): stacked part colours; in a part's view its colour, grey where only others sing; the rest unlit
"""
import argparse, json, math, os, sys
import numpy as np
import cairo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lyric_sheet as ls
import score_video as sv
from stem_vs_score import load_score, beats_to_sec
from memorize import draw as D

FADED, EMOJI_GROW = 0.12, 1.35       # as memorize/lesson.py draws them


def nominal(W):
    """to_audio(mi, q0, q1) -> [(s0, s1)] per playing, and the length: the tempo marks as written."""
    _, _, tempos = sv.load_score_all(W.path)       # every part's tempo marks
    if not tempos:
        print('plates: no tempo mark in the lyrics file; nominal timing at 100 per quarter')
        tempos = [(0.0, 100.0)]
    order = sv.play_order(W.parts[0])
    piece_q = max(n['on'] + n['dur'] for ns in W.notes for n in ns)
    blen = [b - a for a, b in zip(W.starts, list(W.starts[1:]) + [piece_q])]
    occ, u = {}, 0
    for mi in order:
        occ.setdefault(mi, []).append(u)
        u += blen[mi]
    sec = lambda q: beats_to_sec(float(q), tempos)

    def to_audio(mi, q0, q1):
        return [(sec(us + q0 - W.starts[mi]), sec(us + q1 - W.starts[mi])) for us in occ.get(mi, [])]
    return to_audio, sec(u)


def clear_now(v, t0, t1):
    """A time in [t0, t1) where the strip's playhead crosses no chip's label (the lesson's playhead moves; a plate
    shows one moment, so it takes one where the line is clear of the words): the first, scanning from t0."""
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, D.W, D.H)
    for f in [0.01 * j for j in range(1, 100)]:
        v.now = t0 + f * (t1 - t0)
        D.LAST.clear()
        D.toc(cairo.Context(surf), v)
        x0, _, x1, _ = D.LAST['playhead']
        if not any(b[0] < x1 and x0 < b[2] for _, b in D.LAST['chips']):
            return v
    return v


def lesson_views(DS):
    """(file name, View) for each lesson state, with a strip of equal-share chapters."""
    names = [s['name'] for s in DS.sections]
    n = len(names)
    toc = [('Shape', 0, 1), ('Block by block', 1, 1 + n, [(nm, 1 + k, 2 + k) for k, nm in enumerate(names)]),
           ('Key words', 1 + n, 2 + n), ('Pictures', 2 + n, 3 + n)]
    base = dict(toc=toc, shade=1.0)
    out = [('lesson 1 full sheet.png', clear_now(D.View(header='The shape of the song', **base), 0, 1))]
    for k, s in enumerate(DS.sections):
        out.append((f'lesson 2 block {k + 1:02d} {s["name"].replace("/", " ").replace(":", "")}.png',
                    clear_now(D.View(header=f'{s["name"]}: the story', spot=(s['name'],), spot_k=1.0, **base),
                              1 + k, 2 + k)))
    key = DS.key
    out.append(('lesson 3 key words.png', clear_now(D.View(header='Key words only', plain_alpha=0.0,
                                                           alpha={i: 0.0 for i in DS.tok if i not in key}, **base),
                                                    1 + n, 2 + n)))
    emo = [i for i in key if DS.tok[i].get('emoji')]
    out.append(('lesson 4 pictures.png', clear_now(D.View(header='Pictures only', alpha={i: 0.0 for i in DS.tok},
                                                          ealpha={i: 1.0 for i in emo},
                                                          escale={i: EMOJI_GROW for i in emo}, **base),
                                                   2 + n, 3 + n)))
    return out


sizes = set()       # (title scale, label size) of every plate drawn: one per song (draw.header_fit)


def header_problems(DS, strip):
    """After a draw: the title (at the scale drawn), the bar number and label (as drawn) and every legend entry, as
    boxes; none may overlap another or leave the screen. With the strip: the playhead crosses no chip label."""
    L = DS.L
    P, bottom = geometry(DS, strip)
    sc = (D.H - D.TOC_H) / D.H if strip else 1.0
    off = (D.W - D.W * sc) / 2
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 8, 8)
    cx = cairo.Context(surf)
    ls.set_opts(cx)
    boxes = []

    def text_box(x, y, s, size, bold):
        cx.select_font_face(L.font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        cx.set_font_size(size)
        e = cx.text_extents(s)
        return P(x + e.x_bearing, y + e.y_bearing) + P(x + e.x_bearing + e.width, y + e.y_bearing + e.height)
    t = L.items[0]
    boxes.append(('title', text_box(t[1], t[2], t[3], t[4] * D.LAST.get('title_scale', 1.0), t[5])))
    for it in L.items[1:]:
        if it[0] == 'text' and abs(it[2] - L.head_y) < 1e-6 and it[1] >= L.legend_left - 1e-6:
            boxes.append((f'legend "{it[3]}"', text_box(it[1], it[2], it[3], it[4], it[5])))
        elif it[0] == 'dot' and it[1] >= L.legend_left - 1e-6 and it[2] < L.top:
            _, x, y, r, _ = it
            boxes.append(('legend dot', P(x - r, y - r) + P(x + r, y + r)))
    for kind, s, (x0, y0, x1, y1) in D.LAST.get('header', []):
        boxes.append((f'{kind} "{s}"', (off + x0 * sc, y0 * sc, off + x1 * sc, y1 * sc)))
    probs = []
    for i, (na, a) in enumerate(boxes):
        if a[0] < 0 or a[1] < 0 or a[2] > D.W or a[3] > bottom:
            probs.append(f'{na} leaves the screen')
        for nb, b in boxes[i + 1:]:
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                probs.append(f'{na} overlaps {nb}')
    sizes.add((round(D.LAST.get('title_scale', 1.0), 4), round(D.LAST.get('label_size', 0.0), 3)))
    if strip and 'playhead' in D.LAST:
        x0, y0, x1, y1 = D.LAST['playhead']
        probs += [f'the playhead crosses "{s}"' for s, b in D.LAST['chips'] if b[0] < x1 and x0 < b[2]]
    return probs


def geometry(DS, strip):
    """page units -> screen pixels, as draw.draw places the page (scaled to fit above the strip, centred)"""
    sc = (D.H - D.TOC_H) / D.H if strip else 1.0
    off = (D.W - D.W * sc) / 2
    return lambda x, y: (off + (DS.ox + x * DS.k) * sc, y * DS.k * sc), (D.H - D.TOC_H if strip else D.H)


def check(DS, rep):
    """The geometric checks; rep(name, ok, text)."""
    S, L = DS.S, DS.L
    # rows
    drawn = set(DS.owner.values())
    rows = bad = 0
    for title, lines in S.sections:
        for ln in lines:
            for ts in [ln['tokens']] + ln['conts']:
                rows += 1
                miss = [t for t in ts if not L.boxes.get(t['id']) or t['id'] not in drawn]
                if miss:
                    bad += 1
                    rep('rows', False, f'{title}, row at bar {ts[0]["bar"]}: not drawn: '
                                       + ' '.join(t['text'] for t in miss))
    rep('rows', not bad, f'{rows} rows of the plan, {rows - bad} drawn whole')
    # kinds
    nok = [s['name'] for s in DS.sections if s['kind'] not in D.SHADE]
    rep('kinds', not nok, f'{len(DS.sections)} sections, each with a kind and shade' if not nok else
        'no kind: ' + ', '.join(nok))
    rule_y = next(it for it in L.items if it[0] == 'rule')[2]
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 8, 8)
    cx = cairo.Context(surf)
    ls.set_opts(cx)
    for strip in (False, True):
        P, bottom = geometry(DS, strip)
        where = 'lesson plates (strip)' if strip else 'lyric plate'
        # boxes
        bx = [(s['name'], P(b[0], b[1]) + P(b[2], b[3])) for s in DS.sections for b in s['boxes']]
        probs = []
        for i, (na, a) in enumerate(bx):
            if a[0] < 0 or a[2] > D.W or a[3] > bottom or a[1] < P(0, rule_y)[1]:
                probs.append(f'{na}: box ({a[0]:.0f},{a[1]:.0f})-({a[2]:.0f},{a[3]:.0f}) runs off the screen '
                             f'or into the header/strip')
            for nb, b in bx[i + 1:]:
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    probs.append(f'{na} and {nb}: boxes overlap')
        rep('boxes', not probs, f'{where}: {len(bx)} section boxes, none overlapping or off the screen'
            if not probs else f'{where}: ' + '; '.join(probs[:6]))
        # clipped
        sec_of = {tid: s for s in DS.sections for tid in s['ids']}
        probs = []
        for i, it in enumerate(L.items):
            if it[0] == 'text':
                _, x, y, s, size, bold, italic, _ = it
                cx.select_font_face(L.font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                                    cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
                cx.set_font_size(size)
                e = cx.text_extents(s)
                x0, y0, x1, y1 = x + e.x_bearing, y + e.y_bearing, x + e.x_bearing + e.width, y + e.y_bearing + e.height
            elif it[0] == 'emoji':
                _, x, y, ch, size = it
                s = ch
                x0, y0, x1, y1 = x, y - size * 0.8, x + size * 0.95, y + size * 0.15
            elif it[0] == 'dot':
                _, x, y, r, _ = it
                s = 'dot'
                x0, y0, x1, y1 = x - r, y - r, x + r, y + r
            else:
                continue
            a, b = P(x0, y0), P(x1, y1)
            if a[0] < 0 or a[1] < 0 or b[0] > D.W or b[1] > bottom:
                probs.append(f'"{s}" off the screen')
                continue
            tid = DS.owner.get(i)
            if tid is not None and it[0] == 'text':
                inside = any(bb[0] <= x0 and x1 <= bb[2] and bb[1] <= y0 and y1 <= bb[3] for bb in sec_of[tid]['boxes'])
                if not inside:
                    probs.append(f'"{s}" (bar {DS.tok[tid]["bar"]}) outside its section\'s box')
        rep('clipped', not probs, f'{where}: every word, tag, dot and emoji inside the screen, every word inside its '
            'section' if not probs else f'{where}: ' + '; '.join(probs[:8]) + (f' (+{len(probs) - 8})' if len(probs) > 8 else ''))


def keyword_problems(DS, views):
    """The key-word plate shows exactly the plan's key words, row by row: every word set bold on the sheet (the plan's
    bold words in the rows they were chosen in) has ink on the plate, and no word set plain has any; measured on the
    drawn plate against the same plate with every word gone."""
    import copy as cp
    v = dict(views)['lesson 3 key words.png']
    key = to_array(D.draw(DS, v))
    v0 = cp.copy(v)
    v0.alpha = {i: 0.0 for i in DS.tok}
    v0.plain_alpha = 0.0
    bare = to_array(D.draw(DS, v0))
    L = DS.L
    P, _ = geometry(DS, True)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 8, 8)
    cx = cairo.Context(surf)
    ls.set_opts(cx)
    out = []
    for i, it in enumerate(L.items):
        if it[0] != 'text' or abs(it[4] - L.fs) > 1e-6 or DS.owner.get(i) is None or \
                not any(ch.isalpha() for ch in it[3]):              # punctuation set plain after a key word
            continue
        _, x, y, s, size, bold, italic, _ = it
        cx.select_font_face(L.font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                            cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        cx.set_font_size(size)
        e = cx.text_extents(s)
        a, b = P(x + e.x_bearing, y + e.y_bearing), P(x + e.x_bearing + e.width, y + e.y_bearing + e.height)
        x0, y0, x1, y1 = int(a[0]) + 1, int(a[1]) + 1, int(b[0]), int(b[1])
        if x1 <= x0 or y1 <= y0:
            continue
        ink = np.abs(key[y0:y1, x0:x1].astype(int) - bare[y0:y1, x0:x1].astype(int)).max() > 60
        if ink != bool(bold):
            out.append(f'bar {DS.tok[DS.owner[i]]["bar"]} "{s}": ' + ('shown, but plain on the sheet' if ink else
                                                                     'a key word, not shown'))
    return out


def to_array(surf):
    surf.flush()
    a = np.ndarray((D.H, D.W, 4), np.uint8, surf.get_data())
    return a[:, :, 2::-1].copy()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('plan')
    ap.add_argument('-o', '--out')
    ap.add_argument('--at', help='comma-separated nominal times (s) for the lit stills')
    ap.add_argument('--part', help='a sung part for the part-video stills (default: the last sung part)')
    ap.add_argument('--kinds', help='JSON file: section key -> kind, for a plan without "kind"s')
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.plan)), '_build', 'plates')
    os.makedirs(out, exist_ok=True)
    S = ls.Sheet(a.plan)
    kinds = json.load(open(a.kinds)) if a.kinds else None
    probs = [p for p in S.problems if not (kinds and '"kind"' in p)]
    if probs:
        sys.exit('lyric sheet plan not finished:\n   ' + '\n   '.join(probs))
    DS = D.Sheet(a.plan, kinds=kinds, S=S)
    L = DS.L
    log = []

    def rep(name, ok, text):
        line = f'{name:<8} {"PASS" if ok else "FAIL"}  {text}'
        log.append((name, ok, line))
        print(line)

    hdr, lit = [], []

    def save(surf, name):
        surf.write_to_png(os.path.join(out, name))
        print(f'   {name}')
        hdr.extend(f'{name}: {x}' for x in header_problems(DS, name.startswith('lesson')))
        return surf

    print(f'plates for {S.plan["title"]} in {out}')
    # the lyric video
    unlit = to_array(save(ls.draw_frame(S, L, ((), None), None, DS=DS), 'lyric plate.png'))
    to_audio, dur = nominal(S.W)
    wins = ls.windows(S, to_audio)
    part = a.part or S.W.names[-1]
    if part not in S.W.names:
        sys.exit(f'--part {part}: not a sung part ({", ".join(S.W.names)})')
    times = [float(x) for x in a.at.split(',')] if a.at else [round(dur * f) for f in (0.25, 0.5, 0.75)]
    bar_t = []
    for mi, n in enumerate(S.W.numbers):
        bar_t += [(s0, n) for s0, _ in to_audio(mi, S.W.starts[mi], S.W.starts[mi])]
    bar_t.sort()
    for t in times:
        act = tuple(sorted((tid, p) for t0, t1, tid, p in wins if t0 <= t < t1))
        bar = next((n for s0, n in reversed(bar_t) if s0 <= t + 1e-6), None)
        for f, nm in ((None, f'lyric still @{t:.0f}s.png'), (part, f'lyric still, {part} @{t:.0f}s.png')):
            img = to_array(save(ls.draw_frame(S, L, (act, bar), None, featured=f, DS=DS), nm))
            base = unlit if f is None else to_array(ls.draw_frame(S, L, ((), None), None, featured=f, DS=DS))
            lit.extend(f'{nm}: {x}' for x in ls.lights_problems(S, DS, (act, bar), f, img, base))
    print(f'   (nominal timing: {dur:.1f} s, the tempo marks as written)')
    # the lesson
    for name, v in lesson_views(DS):
        save(D.draw(DS, v), name)
    # checks
    check(DS, rep)
    if len(sizes) > 1:
        hdr.append(f'the title and label are not one size on every plate: (title scale, label px) {sorted(sizes)}')
    rep('header', not hdr, 'every plate: title, bar number, label and legend apart and on the screen; the strip\'s '
        'playhead clear of every chip label' if not hdr else '; '.join(hdr[:8]) + (f' (+{len(hdr) - 8})' if len(hdr) > 8 else ''))
    kw = keyword_problems(DS, lesson_views(DS))
    rep('keywords', not kw, 'the key-word plate: every bold word of the sheet shown, every plain word gone' if not kw
        else '; '.join(kw[:8]) + (f' (+{len(kw) - 8})' if len(kw) > 8 else ''))
    rep('lights', not lit, f'{2 * len(times)} stills: every syllable lit as its parts sing it at that moment (rebuilt '
        f'from the plan: all parts\' colours stacked; in {part}\'s view its colour, grey where only others sing), the '
        'rest unlit' if not lit else '; '.join(lit[:8]) + (f' (+{len(lit) - 8})' if len(lit) > 8 else ''))
    v = lesson_views(DS)[0][1]
    v.header = ''
    les = to_array(D.draw(DS, v))
    lyr = to_array(ls.draw_frame(S, L, ((), None), None, DS=DS))
    from PIL import Image, ImageFilter
    sc = (D.H - D.TOC_H) / D.H
    w = round(D.W * sc)
    x0 = (D.W - w) // 2
    # compared in grey after a 2 px blur, which leaves the edge noise of drawing at two scales (max ~55) and keeps
    # a word missing (175), a 2 px shift (128) or the shading gone (mean 12), as tried on a finished sheet
    g = lambda im: np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2)), np.int16)
    d = np.abs(g(Image.fromarray(les[:D.H - D.TOC_H, x0:x0 + w])) -
               g(Image.fromarray(lyr).resize((w, D.H - D.TOC_H), Image.LANCZOS)))
    m, mx = float(d.mean()), int(d.max())
    rep('same', m < 2.5 and mx < 90, f'lyric plate scaled to the lesson page against the lesson\'s full sheet (same '
        f'header, 2 px blur): mean difference {m:.2f}, largest {mx} of 255 (limits 2.5, 90)')
    with open(os.path.join(out, 'plates check.txt'), 'w') as f:
        f.write(f'Plates check for {S.plan["title"]} (memorize/plates.py)\n' + '\n'.join(l for _, _, l in log) + '\n')
    sys.exit(0 if all(ok for _, ok, _ in log) else 1)


if __name__ == '__main__':
    main()
