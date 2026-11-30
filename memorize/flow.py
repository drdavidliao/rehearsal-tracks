"""A memorization lesson drawn as a story map (a flowchart) instead of the lyric sheet.

The map is one flat 1920x1080 picture that never moves: a root feeling at the top, concept nodes in columns, and
leaves holding the lyric sheet's rows word for word (bold key words with their emoji, the sheet's part tags, each
syllable lit in the singing parts' colours as it is sung, a Roman numeral over the syllable where each chord starts).
Every item has its final place from the first frame (laid out with everything shown); a lesson reveals items one by
one: a link draws itself along its curve, a node grows out of the point its link lands on, a leaf fades in, and a
watercolour wash spreads from the root behind the columns whose gate item has appeared.

Everything about a song is in a spec file (a Python file defining SPEC); this module has no song content.

    SPEC = {
      'title': str, 'root': {'id': 'root', 'label': str, 'col': column, 'dx': stem x offset in the column},
      'cols': {name: (x0, x1)}, 'rows': n,
      'top': y, 'bottom': y, 'lane': px above a row (room for arcs), 'ind': px a hanging leaf is indented,
      'items': [ {'id', 'type': 'node'|'leaf', 'col', 'row', 'kind', 'label' (node) | 'rows': [[section, row], ...]
                  (leaf), 'hang': parent id (hangs under it), 'inset': (left, right) px, 'tag': str (else the parts,
                  when not everyone sings)} ],
      'links': [ {'id', 'from', 'to', 'style': 'side'|'arc'|'hook'} ],
      'stem': [node ids hanging on the root's stem, top to bottom],
      'heads': [ {'col', 'text', 'kind', 'gate': item id} ],
      'wash': [ {'col', 'gate': item id} ],
      'alias': [ {'from': section, 'to': section, 'rows': [[[from row, ...], to row], ...]} ]   (a later chorus lit on
                 the chorus-1 leaves, token by token in order),
      'numerals': path of numerals.json ({'base': {tid: [text, mood]}, set name: {...}}),
      'numsets': {section: set name}   (while that section is sung its set replaces the base on its target tokens),
      'kinds': {kind: colour}, 'node_fill': {kind: colour},
    }
"""
import json, math, os, runpy, sys
import cairo
import numpy as np

from . import draw as D
from .lesson import Lesson, smooth, FADED

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lyric_sheet as ls

W, H, TOC_H = D.W, D.H, D.TOC_H
SERIF, SANS_DEMI, SANS_MED, DISPLAY = 'Charter', 'Avenir Next Demi Bold', 'Avenir Next Medium', 'Iowan Old Style'
FS, LH = 19.5, 32            # lyric size, line pitch (room above each line for its numerals)
NFS, NLH = 19, 24            # node label size, line pitch
NUM_FS = 11.5
NUMPAD = 2
PADX, PADY = 14, 9
PAPER, INK, MUTED = '#FBF8F2', '#2B2A33', '#8C8677'
ROOT_FILL, WASH = '#8A3F4E', '#E9A86F'
NUM_COL = {'major': '#A0522D', 'minor': '#2F64A0', 'sus': '#8C8677'}
DIM = 0.62                   # how far a spotlight dims what is outside it
# reveal durations (s)
DUR = {'node': 0.7, 'leaf': 0.6, 'link': 0.8, 'stem': 0.8, 'root': 1.2, 'wash': 2.5}


def rgb(h, a=1.0):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def font(cx, face, size, bold=False):
    cx.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cx.set_font_size(size)


def rr(cx, x, y, w, h, r):
    cx.new_sub_path()
    cx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cx.close_path()


def _ctx(surf):
    cx = cairo.Context(surf)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    cx.set_font_options(fo)
    return cx


def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


def split(p0, p1, p2, p3, t):
    """The first part [0, t] of a cubic, as a cubic (de Casteljau)."""
    lerp = lambda a, b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = lerp(p0, p1), lerp(p1, p2), lerp(p2, p3)
    d, e = lerp(a, b), lerp(b, c)
    return p0, a, d, lerp(d, e)


def words(ids, tok):
    out, cur = [], []
    for i in ids:
        cur.append(i)
        if tok[i]['syl'] in ('single', 'end'):
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def align(src, dst, tok):
    """Token ids src -> list of dst token ids, word by word (equal word counts required). Words with equal syllable
    counts pair syllable by syllable; otherwise each src syllable takes its share of the dst word's syllables."""
    ws, wd = words(src, tok), words(dst, tok)
    if len(ws) != len(wd):
        raise ValueError(f'{len(ws)} words against {len(wd)}')
    out = {}
    for a, b in zip(ws, wd):
        n, m = len(a), len(b)
        for k, t in enumerate(a):
            out[t] = b[k * m // n:(k + 1) * m // n] or [b[min(k * m // n, m - 1)]]
    return out


class FlowMap:
    """The map: its items' places, every leaf's words laid out, the links' curves. Built from (plan, kinds, spec
    path) so a worker process can rebuild it. Looks like a lyric Sheet to Lesson (tok, key, sections, S, word_ids)."""

    def __init__(self, plan, kinds, spec_path):
        self.args = (plan, kinds, spec_path)
        self.sheet = D.Sheet(plan, kinds)
        self.spec = SP = runpy.run_path(spec_path)['SPEC']
        self.kc = SP['kinds']
        self.nfill = SP['node_fill']
        self.items = {it['id']: dict(it) for it in SP['items']}
        sec = {s['name']: s for s in self.sheet.sections}
        for it in self.items.values():
            if it['type'] == 'leaf':
                it['tok_rows'] = [sec[s]['rows'][r] for s, r in it['rows']]
        # a later chorus's tokens, lit on the chorus-1 leaves (word by word: a word sung as one syllable lights all
        # the syllables of its counterpart)
        self.alias = {}
        for a in SP.get('alias', []):
            fr, to = sec[a['from']]['rows'], sec[a['to']]['rows']
            for frs, tr in a['rows']:
                src = [t for r in frs for t in fr[r]]
                try:
                    m = align(src, to[tr], self.tok)
                except ValueError as e:
                    raise ValueError(f"alias {a['from']} rows {frs} -> {a['to']} row {tr}: {e}")
                self.alias.update(m)
        nj = json.load(open(SP['numerals']))
        self.nums = {k: {int(t): v for t, v in d.items()} for k, d in nj.items()}
        self.numsets = SP.get('numsets', {})
        self.layout()

    # look like a lyric Sheet
    def __getattr__(self, k):
        if k in ('tok', 'key', 'sections', 'S', 'word_ids', 'section_of'):
            return getattr(self.sheet, k)
        raise AttributeError(k)

    # ------------------------------------------------------------------ layout
    def parts_tag(self, ids):
        ps = set()
        for i in ids:
            ps |= set(self.tok[i].get('parts', {}))
        if len(ps) >= len(self.S.colours):
            return ''
        sets = json.load(open(self.args[0]))['sets']
        return sets.get('+'.join(self.S.W.sort_parts(ps)), {}).get('label', '')

    def words_of(self, rows):
        out = []
        for r in rows:
            ws, cur = [], []
            for i in r:
                cur.append(i)
                if self.tok[i]['syl'] in ('single', 'end'):
                    ws.append(cur)
                    cur = []
            if cur:
                ws.append(cur)
            out.append(ws)
        return out

    def set_text(self, cx, rows, x0, x1, y0):
        """Words of rows inside [x0, x1], each row on a new line, wrapped by word. Returns (height, draw list):
        ('text', tid, x, y, s, bold, adv) and ('emoji', tid, x, y, ch)."""
        x, y = x0, y0 + NUMPAD + LH * 0.84
        lines, out = 0, []
        for wi, ws in enumerate(self.words_of(rows)):
            if wi:
                x, y = x0, y + LH
            lines += 1
            for w in ws:
                bold = any(i in self.key for i in w)
                et = next((i for i in w if self.tok[i].get('emoji')), None)
                font(cx, SERIF, FS, bold)
                segs = [(i, self.tok[i]['text']) for i in w]
                ww = sum(cx.text_extents(t).x_advance for _, t in segs) + (FS * 1.15 if et is not None else 0)
                if x > x0 and x + ww > x1:
                    x, y = x0, y + LH
                    lines += 1
                for i, t in segs:
                    adv = cx.text_extents(t).x_advance
                    out.append(('text', i, x, y, t, bold, adv))
                    x += adv
                if et is not None:
                    out.append(('emoji', et, x + FS * 0.12, y, self.tok[et]['emoji']))
                    x += FS * 1.15
                x += FS * 0.26
        return lines * LH + NUMPAD, out

    def node_lines(self, cx, text, width):
        font(cx, SANS_DEMI, NFS)
        lines, cur = [], ''
        for w in text.split(' '):
            t = (cur + ' ' + w).strip()
            if cx.text_extents(t).x_advance > width and cur:
                lines.append(cur)
                cur = w
            else:
                cur = t
        return lines + [cur]

    def measure(self, cx, it):
        x0, x1 = self.spec['cols'][it['col']]
        l, r = it.get('inset', (0, 0))
        x0, x1 = x0 + l, x1 - r
        if it['type'] == 'node':
            it['lines'] = self.node_lines(cx, it['label'], x1 - x0 - 28)
            return x0, x1, len(it['lines']) * NLH + 18
        h, _ = self.set_text(cx, it['tok_rows'], x0 + PADX, x1 - PADX, 0)
        if 'tag' not in it:
            it['tag'] = '' if it.get('hang') else self.parts_tag([t for r in it['tok_rows'] for t in r])
        return x0, x1, h + 2 * PADY - 4

    def layout(self):
        SP = self.spec
        cx = _ctx(cairo.ImageSurface(cairo.FORMAT_RGB24, 8, 8))
        rows = [[it for it in self.items.values() if it['row'] == r] for r in range(SP['rows'])]
        heights, local = [], []
        for its in rows:
            main = [it for it in its if not it.get('hang')]
            ms = {it['id']: self.measure(cx, it) for it in its}
            tagged = any(self.items[i].get('tag') for i in ms if self.items[i]['type'] == 'leaf'
                         and not self.items[i].get('hang'))
            above = SP['lane'] + (14 if tagged else 0) + max(ms[it['id']][2] for it in main) / 2
            pos = {}
            for it in main:
                x0, x1, h = ms[it['id']]
                pos[it['id']] = (x0, above - h / 2, x1, above + h / 2)
            # hanging items, in spec order, stacked under their parent
            below = {}
            for it in its:
                if not it.get('hang'):
                    continue
                par = self.items[it['hang']]
                pb = pos[par['id']]
                first = par['id'] not in below
                gap = (14 if par['type'] == 'node' else 18) if first else (10 if par['type'] == 'node' else 16)
                y = (pb[3] if first else below[par['id']]) + gap
                x0, x1, h = ms[it['id']]
                pos[it['id']] = (x0, y, x1, y + h)
                below[par['id']] = y + h
            heights.append(max(b[3] for b in pos.values()))
            local.append((above, pos))
        spare = (SP['bottom'] - SP['top'] - sum(heights)) / max(SP['rows'] - 1, 1)
        self.spare = spare
        y = SP['top']
        self.box, self.axis, self.rowtop = {}, {}, []
        for r, (above, pos) in enumerate(local):
            self.rowtop.append(y)
            self.axis[r] = y + above
            for k, b in pos.items():
                self.box[k] = (b[0], b[1] + y, b[2], b[3] + y)
            y += heights[r] + max(spare, 0)
        # words of every leaf, at their places
        self.draws = {}
        self.tbox = {}
        for it in self.items.values():
            if it['type'] == 'leaf':
                b = self.box[it['id']]
                _, out = self.set_text(cx, it['tok_rows'], b[0] + PADX, b[2] - PADX, b[1] + PADY)
                self.draws[it['id']] = out
                for d in out:
                    if d[0] == 'text':
                        self.tbox[d[1]] = (d[2], d[3], d[2] + d[6], it['id'])
        # the root and its stem
        rt = SP['root']
        font(cx, DISPLAY, 25)
        w = cx.text_extents(rt['label']).x_advance
        xs = SP['cols'][rt['col']][0] + rt['dx']
        self.stem_x = xs
        self.box[rt['id']] = (xs - w / 2 - 22, 14, xs + w / 2 + 22, 56)
        self.items[rt['id']] = dict(rt, type='root', kind='root')
        # curves: id -> (p0, c1, c2, p3, kind, from, to)
        self.curves = {}
        for ln in SP['links']:
            a, b = self.box[ln['from']], self.box[ln['to']]
            ia, ib = self.items[ln['from']], self.items[ln['to']]
            kind = ln.get('kind') or ib['kind']
            if ln['style'] == 'side':
                y = self.axis[ib['row']]
                if b[0] >= a[2]:
                    p0, p3 = (a[2], y), (b[0], y)
                else:
                    p0, p3 = (a[0], y), (b[2], y)
                k = max(abs(p3[0] - p0[0]) * 0.5, 18)
                s = 1 if p3[0] > p0[0] else -1
                c = (p0, (p0[0] + s * k, p0[1]), (p3[0] - s * k, p3[1]), p3)
            elif ln['style'] == 'arc':
                T = self.rowtop[ib['row']]
                ex = b[2] - 40
                # up out of the source's top edge into the lane above the row, over whatever stands between,
                # down onto the target's top edge
                x0_ = a[0] + 22
                c = ((x0_, a[1]), (x0_, T - 6), (ex + 120, T - 8), (ex, b[1]))
            elif ln['style'] == 'hook':
                xs_ = a[0] + ln.get('dx', 14)
                ym = (b[1] + b[3]) / 2
                c = ((xs_, a[3]), (xs_, a[3] + (ym - a[3]) * 0.75), (xs_ + 4, ym), (b[0], ym))
            else:
                raise ValueError(ln['style'])
            self.curves[ln['id']] = c + (kind, ln['from'], ln['to'])
        prev = self.box[rt['id']][3]
        for nid in SP['stem']:
            b = self.box[nid]
            self.curves['stem:' + nid] = ((xs, prev), (xs, prev + 10), (xs, b[1] - 10), (xs, b[1]), 'root',
                                          rt['id'], nid)
            prev = b[3]
        # where each item grows from: the end of the curve that lands on it
        self.origin = {}
        for cid, c in self.curves.items():
            self.origin.setdefault(c[6], c[3])
        self._wash = None

    # ------------------------------------------------------------------ wash
    def wash_masks(self):
        """Blurred masks: the root's, and each wash column's (float arrays H x W, 0..1)."""
        if self._wash is None:
            from PIL import Image, ImageDraw, ImageFilter
            SP = self.spec
            out = {}

            def blur(draw_fn):
                m = Image.new('L', (W, H), 0)
                draw_fn(ImageDraw.Draw(m))
                return np.asarray(m.filter(ImageFilter.GaussianBlur(26))).astype(np.float32) / 255
            rb = self.box[SP['root']['id']]
            out['root'] = blur(lambda d: d.ellipse((rb[0] - 40, rb[1] - 20, rb[2] + 40, rb[3] + 40), fill=255))
            for wsh in SP['wash']:
                x0, x1 = SP['cols'][wsh['col']]
                out[wsh['col']] = blur(lambda d: d.rounded_rectangle((x0 - 18, 60, x1 + 18, SP['bottom'] - 10), 40,
                                                                     fill=255))
            yy = np.linspace(0, 1, H)[:, None].astype(np.float32)
            self._wash = (out, (0.20 - 0.11 * yy))
        return self._wash


# ---------------------------------------------------------------------- drawing
def head(cx, tip, tx, ty, alpha_colour):
    nx, ny = -ty, tx
    L, Wd = 13, 4.6
    b = (tip[0] - tx * L, tip[1] - ty * L)
    notch = (tip[0] - tx * L * 0.72, tip[1] - ty * L * 0.72)
    cx.set_source_rgba(*alpha_colour)
    cx.move_to(*tip)
    cx.curve_to(tip[0] - tx * L * 0.5 + nx * Wd * 0.4, tip[1] - ty * L * 0.5 + ny * Wd * 0.4,
                b[0] + nx * Wd, b[1] + ny * Wd, b[0] + nx * Wd, b[1] + ny * Wd)
    cx.line_to(*notch)
    cx.line_to(b[0] - nx * Wd, b[1] - ny * Wd)
    cx.curve_to(b[0] - nx * Wd, b[1] - ny * Wd, tip[0] - tx * L * 0.5 - nx * Wd * 0.4,
                tip[1] - ty * L * 0.5 - ny * Wd * 0.4, *tip)
    cx.fill()


def curve(cx, c, colour, p, alpha, arrow=True):
    """Draw curve c = (p0, c1, c2, p3) up to fraction p of its length (by parameter), a dot where it leaves, the
    swept head once it lands. The line stops short of the head's notch so the point just touches the target."""
    if p <= 0.001 or alpha <= 0.003:
        return
    p0, c1, c2, p3 = c
    tx, ty = p3[0] - c2[0], p3[1] - c2[1]
    n = math.hypot(tx, ty) or 1
    tx, ty = tx / n, ty / n
    tip = (p3[0] - tx * 3, p3[1] - ty * 3)
    base = (tip[0] - tx * 11, tip[1] - ty * 11) if arrow else tip
    full = (p0, c1, c2, base)
    seg = split(*full, min(p, 1.0))
    cx.set_source_rgba(*rgb(colour, 0.8 * alpha))
    cx.set_line_width(1.7)
    cx.set_line_cap(cairo.LINE_CAP_ROUND)
    cx.move_to(*seg[0])
    cx.curve_to(*seg[1], *seg[2], *seg[3])
    cx.stroke()
    cx.arc(p0[0], p0[1], 2.6, 0, 2 * math.pi)
    cx.fill()
    if arrow and p > 0.85:
        head(cx, tip, tx, ty, rgb(colour, 0.8 * alpha * smooth((p - 0.85) / 0.15)))


def draw(fm, v, path=None):
    SP = fm.spec
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    cx = _ctx(surf)
    cx.set_source_rgba(*rgb(PAPER))
    cx.paint()
    rev = getattr(v, 'reveal', {})
    R = lambda i: rev.get(i, 0.0)
    spot = set(v.spot) if v.spot else set()
    dim = lambda i: 1.0 if not spot or i in spot else 1 - DIM * v.spot_k

    # wash: the root's bloom, then each column whose gate has appeared
    masks, grad = fm.wash_masks()
    a = masks['root'] * R(SP['root']['id'])
    for wsh in SP['wash']:
        g = R(wsh['gate'])
        if g > 0:
            a = np.maximum(a, masks[wsh['col']] * g)
    if a.max() > 0:
        a = a * grad
        wc = np.array(rgb(WASH)[:3]) * 255
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        for c, k in ((0, 2), (1, 1), (2, 0)):        # cairo RGB24 is BGRx
            buf[..., k] = (buf[..., k] * (1 - a) + wc[c] * a).astype(np.uint8)
        surf.mark_dirty()

    # title, legend, step
    font(cx, DISPLAY, 30)
    cx.set_source_rgba(*rgb(INK))
    cx.move_to(24, 46)
    cx.show_text(SP['title'])
    legend(cx, fm, v)
    font(cx, SANS_DEMI, 12.5)
    for hd in SP['heads']:
        g = R(hd['gate'])
        if g <= 0:
            continue
        x0, x1 = SP['cols'][hd['col']]
        cx.set_source_rgba(*rgb(fm.kc[hd['kind']], g * dim(hd['gate'])))
        cx.move_to(x0, 72)
        cx.show_text(' '.join(hd['text'].upper()).replace('   ', '    '))
        cx.set_line_width(0.8)
        cx.move_to(x0, 80)
        cx.line_to(x0 + (x1 - x0) * g, 80)
        cx.stroke()

    # curves (behind the boxes)
    off = getattr(v, 'offset', {})
    for cid, c in fm.curves.items():
        p = R(cid)
        if p <= 0:
            continue
        kind, fr, to = c[4], c[5], c[6]
        if off.get(fr) or off.get(to):
            continue                       # no link while a card is away from its place
        col = ROOT_FILL if kind == 'root' else fm.kc[kind]
        al = (0.7 if kind == 'root' else 1.0) * min(dim(fr), dim(to)) if spot else (0.7 if kind == 'root' else 1.0)
        curve(cx, c[:4], col, p, al)

    # root
    rid = SP['root']['id']
    if R(rid) > 0:
        g = R(rid)
        b = fm.box[rid]
        rr(cx, b[0], b[1], b[2] - b[0], b[3] - b[1], 21)
        cx.set_source_rgba(*rgb(ROOT_FILL, g))
        cx.fill()
        font(cx, DISPLAY, 25)
        cx.set_source_rgba(1, 1, 1, g)
        cx.move_to(b[0] + 22, b[1] + 29)
        cx.show_text(SP['root']['label'])

    epulse = getattr(v, 'epulse', {})
    for iid, it in fm.items.items():
        if it['type'] == 'node':
            draw_node(cx, fm, it, R(iid), dim(iid), epulse.get(iid, 0) * R(iid), off.get(iid, 0))
    for iid, it in fm.items.items():
        if it['type'] == 'leaf':
            draw_leaf(cx, fm, it, v, R(iid), dim(iid))
    if v.toc:
        D.toc(cx, v)
    if path:
        surf.write_to_png(path)
    return surf


def draw_node(cx, fm, it, p, dm, glow, dx=0.0):
    if p <= 0.003:
        return
    b = fm.box[it['id']]
    b = (b[0] + dx, b[1], b[2] + dx, b[3])
    ox, oy = fm.origin.get(it['id'], ((b[0] + b[2]) / 2 - dx, (b[1] + b[3]) / 2))
    if dx:
        ox, oy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2      # away from its place: grows from its own centre
    s = 0.35 + 0.65 * p
    cx.save()
    cx.translate(ox, oy)
    cx.scale(s, s)
    cx.translate(-ox, -oy)
    if glow > 0:
        for k in range(6, 0, -1):
            rr(cx, b[0] - k * 2.2, b[1] - k * 2.2, b[2] - b[0] + k * 4.4, b[3] - b[1] + k * 4.4, 8 + k * 2.2)
            cx.set_source_rgba(1.0, 0.82, 0.25, 0.07 * glow)
            cx.fill()
    rr(cx, b[0], b[1], b[2] - b[0], b[3] - b[1], 8)
    cx.set_source_rgba(*rgb(fm.nfill[it['kind']], p * dm))
    cx.fill()
    font(cx, SANS_DEMI, NFS)
    cx.set_source_rgba(1, 1, 1, p * (0.35 + 0.65 * dm))
    for i, ln in enumerate(it['lines']):
        cx.move_to(b[0] + 14, b[1] + 9 + (i + 0.8) * NLH - 2)
        cx.show_text(ln)
    cx.restore()


def draw_leaf(cx, fm, it, v, p, dm):
    if p <= 0.003:
        return
    b = fm.box[it['id']]
    al = p * dm
    rr(cx, b[0], b[1], b[2] - b[0], b[3] - b[1], 11)
    cx.set_source_rgba(*rgb(fm.kc[it['kind']], 0.085 * al))
    cx.fill()
    if it.get('tag'):
        font(cx, SANS_MED, 11.5)
        cx.set_source_rgba(*rgb(MUTED, al))
        cx.move_to(b[0] + 4, b[1] - 5)
        cx.show_text(' '.join(it['tag'].upper()))
    nums = dict(fm.nums['base'])
    ns = getattr(v, 'numset', None)
    if ns and ns in fm.nums:
        scope = {d for ds in fm.alias.values() for d in ds}
        for t in scope:
            nums.pop(t, None)
        nums.update(fm.nums[ns])
    lit = set(v.lit)
    numr = {}
    for d in fm.draws[it['id']]:
        if d[0] != 'text':
            continue
        _, tid, x, y, t, bold, adv = d
        if tid in nums:
            txt, md = nums[tid]
            font(cx, SANS_DEMI, NUM_FS)
            xn = max(x, numr.get(y, -1e9) + 5)
            cx.set_source_rgba(*rgb(NUM_COL[md], al))
            cx.move_to(xn, y - FS * 0.83)
            cx.show_text(txt)
            numr[y] = xn + cx.text_extents(txt).x_advance
        g = v.pulse.get(tid, 0)
        if g > 0:
            rr(cx, x - 3, y - FS * 0.85, adv + 6, FS * 1.15, FS * 0.3)
            cx.set_source_rgba(1.0, 0.86, 0.2, 0.55 * g * al)
            cx.fill()
        if tid in lit:
            cols = [fm.S.colours[q] for q in fm.S.W.sort_parts(getattr(v, 'litparts', {}).get(tid, fm.tok[tid]['parts']))]
            top, bot = y - FS * 0.78, y + FS * 0.28
            hh = (bot - top) / len(cols)
            for j, c in enumerate(cols):
                cx.set_source_rgba(*rgb(c, 0.5 * p))
                cx.rectangle(x - 2, top + j * hh, adv + 4, hh)
                cx.fill()
    for d in fm.draws[it['id']]:
        if d[0] == 'text':
            _, tid, x, y, t, bold, adv = d
            wa = v.alpha.get(tid, 1.0) * al
            if wa <= 0.003:
                continue
            font(cx, SERIF, FS, bold)
            cx.set_source_rgba(*rgb(INK, wa))
            cx.move_to(x, y)
            cx.show_text(t)
        else:
            _, tid, x, y, ch = d
            ea = v.ealpha.get(tid, v.alpha.get(tid, 1.0)) * al
            if ea <= 0.003:
                continue
            sc = v.escale.get(tid, 1.0)
            s = ls.emoji_surface(ch)
            cx.save()
            k = FS * sc / 128
            cx.translate(x - FS * (sc - 1) / 2, y - FS * 0.84 - FS * (sc - 1) / 2)
            cx.scale(k, k)
            cx.set_source_surface(s, 0, 0)
            cx.paint_with_alpha(ea)
            cx.restore()


def legend(cx, fm, v):
    """Top right: the parts' colours as in the lyric videos' legend; under it the bar, the step and the numerals' key."""
    S = fm.S
    font(cx, SANS_MED, 15)
    x = W - 24
    for p in reversed(list(S.colours)):
        w = cx.text_extents(p).x_advance
        x -= w
        rr(cx, x - 18, 17, 13, 13, 3)
        cx.set_source_rgba(*rgb(S.colours[p], 0.75))
        cx.fill()
        cx.set_source_rgba(*rgb(INK))
        cx.move_to(x, 29)
        cx.show_text(p)
        x -= 22
    font(cx, SANS_DEMI, 13)
    y = 54
    x = W - 24
    for txt, md in (('i  minor', 'minor'), ('I  major', 'major')):
        w = cx.text_extents(txt).x_advance
        x -= w
        cx.set_source_rgba(*rgb(NUM_COL[md]))
        cx.move_to(x, y)
        cx.show_text(txt)
        x -= 16
    parts = [f'bar {v.bar}' if v.bar is not None else '', v.header or '']
    s = '   ·   '.join(q for q in parts if q) + '   ·'
    font(cx, SANS_MED, 15)
    w = cx.text_extents(s).x_advance
    cx.set_source_rgba(*rgb(MUTED))
    cx.move_to(x - w, y)
    cx.show_text(s)


# ---------------------------------------------------------------------- the lesson
class FlowLesson(Lesson):
    """Lesson over a FlowMap. Script phrases (and segments) may carry:
        reveal: [item or curve ids], each starting STAGGER s after the one before, from the phrase's start
        glow:   [node ids] glowing while the phrase is said
        place:  {node id: dx} the node is shown dx px from its place until settled
        settle: [node ids] they slide home (SLIDE s) from the phrase's start; links to them wait until they are home
    A sung excerpt or a mode may name leaves instead of a section: 'leaf:ID' or 'leaf:ID+ID'.
    Modes add ('none',) (no words, no emoji), ('pictures',) (no words, emoji at their size) and ('fadedall',)
    (every non-key word faded)."""
    STAGGER = 0.45

    def build(self):
        super().build()
        self.rev, self.place, self.settle = {}, {}, {}
        for s in self.segs:
            plist = s.get('phrases', [])
            if s.get('reveal'):
                self._sched(s['reveal'], s['t0'])
            for p in plist:
                if p.get('reveal'):
                    self._sched(p['reveal'], p['t0'] + p.get('reveal_at', 0.0))
                # an item first shown away from its place (dx px), sliding home when settled
                self.place.update(p.get('place', {}))
                for i in p.get('settle', []):
                    self.settle.setdefault(i, p['t0'])
        return self

    SLIDE = 0.9

    def span(self, section):
        """A section, or 'leaf:ID[+ID...]': the span of those leaves' syllables. A line's excerpt runs to the end of
        its own last syllable, then stops before the first other syllable that starts after that (else its tail
        plays, and lights, words the lesson hasn't put up yet). Other parts' words sung over the line stay, lit
        where they sit. The lead-in keeps the music before the line, which may hold the end of the line before:
        lit where it sits if on screen, unseen if not yet put up."""
        a, b = super().span(section)
        if isinstance(section, str) and section.startswith('leaf:'):
            ids = set(self.ids_of(section))
            end = max(self.last[i] for i in ids)
            nxt = [self.first[t] for t in self.first if t not in ids and self.first[t] >= end - 1e-3]
            if nxt:
                b = max(min(b, min(nxt) - self.CUT), end - self.CUT)
        return a, b

    CUT = 0.08   # s before the next line's first lit syllable

    def ids_of(self, sec):
        if isinstance(sec, str) and sec.startswith('leaf:'):
            return [t for i in sec[5:].split('+') for r in self.sh.items[i]['tok_rows'] for t in r]
        return super().ids_of(sec)

    def _sched(self, ids, t0):
        for k, i in enumerate(ids):
            if i in self.rev:
                continue
            fm = self.sh
            kind = ('stem' if i.startswith('stem:') else 'link' if i in fm.curves else
                    fm.items[i]['type'] if i in fm.items else None)
            if kind is None:
                raise KeyError(f'reveal: no item or curve {i!r}')
            self.rev[i] = (t0 + k * self.STAGGER, DUR[kind])

    def mode_alpha(self, mode):
        if mode[0] == 'none':
            return {i: 0.0 for i in self.sh.tok}, {i: 0.0 for i in self.sh.tok}, {}
        if mode[0] == 'fadedall':
            return {i: FADED for i in self.sh.tok if i not in self.sh.key}, {}, {}
        if mode[0] == 'pictures':
            return ({i: 0.0 for i in self.sh.tok}, {i: 1.0 for i in self.sh.key if self.sh.tok[i].get('emoji')}, {})
        return super().mode_alpha(mode)

    def view(self, t):
        v = super().view(t)
        fm = self.sh
        v.reveal = {i: round(smooth((t - a) / d), 3) for i, (a, d) in self.rev.items() if t >= a}
        v.offset = {}
        for i, dx in self.place.items():
            k = smooth((t - self.settle[i]) / self.SLIDE) if i in self.settle and t >= self.settle[i] else 0.0
            if k < 1:
                v.offset[i] = round(dx * (1 - k), 1)
        # a later chorus lights the chorus-1 leaves, with its own numerals
        raw = v.lit
        v.lit = tuple(d for i in raw for d in fm.alias.get(i, [i]))
        # the colours are the parts singing NOW (the sung syllable's), never those of the chorus-1 syllable it lights
        v.litparts = {}
        for i in raw:
            for d in fm.alias.get(i, [i]):
                v.litparts[d] = v.litparts.get(d, frozenset()) | frozenset(fm.tok[i]['parts'])
        v.pulse = {d: g for i, g in v.pulse.items() for d in fm.alias.get(i, [i])}
        v.numset = None
        seg = next((s for s in reversed(self.segs) if s['t0'] <= t), None)
        if seg is not None and 'sing' in seg and seg['t0'] <= t < seg['t1']:
            st = seg['song0'] + (t - seg['t0'])
            j = int(np.searchsorted(self.lt, st + 5e-4, side='right')) - 1
            while j >= 0 and not self.lit[j]:
                j -= 1
            if j >= 0:
                sec = fm.section_of(self.lit[j][0])['name']
                v.numset = fm.numsets.get(sec)
        v.epulse = {}
        if seg is not None:
            for p in seg.get('phrases', []):
                if p.get('glow') and p['t0'] - 0.05 <= t < p['t1'] + 0.25:
                    u = t - p['t0']
                    g = smooth(u / 0.25) * (0.78 + 0.22 * math.cos(2 * math.pi * u / 1.1))
                    g *= 1 - smooth((t - p['t1']) / 0.25)
                    for i in p['glow']:
                        v.epulse[i] = round(max(v.epulse.get(i, 0), g), 3)
        v.extra_key = (tuple(sorted(v.reveal.items())), tuple(sorted(v.epulse.items())), v.numset,
                       tuple(sorted(v.offset.items())), tuple(sorted((d, tuple(sorted(q))) for d, q in v.litparts.items())))
        return v

    def pool(self):
        return _init, (self.sh.args,), _draw


_FM = None


def _init(args):
    global _FM
    _FM = FlowMap(*args)


def _draw(job):
    path, v = job
    draw(_FM, v, path)
