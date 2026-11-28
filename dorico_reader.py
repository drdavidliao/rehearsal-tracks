#!/usr/bin/env python3
"""Dorico (Bravura / Academico) vector-PDF reader for an open SATB + piano score.

Reads the glyph stream (SKILL.md Step 2) into a per-staff, per-bar event model:
   bars[b]['staves'][k] = {'voices': {v: [event,...]}, ...}
Everything is measured from the page: staff lines, SP per staff, barlines, stems,
beams (rects + filled 4-point polygons), flags, dots, accidentals, ties/slurs
(filled crescents), lyrics (text layer), extension lines, dynamics, hairpins,
chord symbols, rehearsal marks, tempo.
"""
import sys, re, math, statistics, collections, itertools
from fractions import Fraction as F
import pdfplumber

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify      # staves_of() only

BLACK, HALF, WHOLE, XHEAD = 0xF4BE, 0xF4BD, 0xF4BC, 0xE0A9
HEADS = {BLACK: 'black', HALF: 'half', WHOLE: 'whole', XHEAD: 'x',
         0xE0A4: 'black', 0xE0A3: 'half', 0xE0A2: 'whole'}
# Dorico's slash notehead: a slash region (beats with no pitch: improvise, or strum the chord), one per beat
SLASH = 0xF4E3
RESTS = {0xE4E3: F(4), 0xE4E4: F(2), 0xE4E5: F(1), 0xE4E6: F(1, 2), 0xE4E7: F(1, 4)}
ACC = {0xE260: -1, 0xE261: 0, 0xE262: 1}
FLAGS = {0xE240: (1, 'up'), 0xE241: (1, 'down'), 0xE242: (2, 'up'), 0xE243: (2, 'down')}
DOT = 0xE1E7
CLEF = {0xE050: 'G', 0xE052: 'G8', 0xE062: 'F', 0xF472: 'G'}    # F472: the small G clef of a change at a barline
TOPLINE = {'G': 5 * 7 + 3, 'G8': 4 * 7 + 3, 'F': 3 * 7 + 5}   # diatonic index of the top line, sounding
DYN = {0xE520: 'p', 0xE522: 'f', 0xE52B: 'pp', 0xE52C: 'mp', 0xE52D: 'mf', 0xE52F: 'ff', 0xE530: 'fff', 0xE52A: 'ppp'}
STACC = {0xE4A2, 0xE4A3}
ACCENT = {0xE4A0, 0xE4A1}
DOIT = 0xE5D4
TRILL = 0xE566
TUPLET3 = 0xE883
PARENS = {0xE0F5, 0xE0F6}
FERMATA = {0xE4C0: 'upright', 0xE4C1: 'inverted'}       # above, below
METRONOME = {0xECA3: F(2), 0xECA5: F(1), 0xECA7: F(1, 2)}  # the note of a tempo mark (BravuraText), in quarters
MET_DOT = 0xECB7
STEPS = 'CDEFGAB'
KEY_SHARPS = 'FCGDAEB'


TIME_MOD = '<time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes></time-modification>'


class Glyph:
    __slots__ = ('code', 'x0', 'x1', 'y', 'size', 'font', 'staff', 'pos')

    def __init__(self, c, H):
        self.code = ord(c['text'][0]); self.x0 = c['x0']; self.x1 = c['x1']
        self.y = H - c['matrix'][5]; self.size = round(c['size'], 1); self.font = c['fontname']
        self.staff = None; self.pos = None

    @property
    def cx(self): return (self.x0 + self.x1) / 2


def cluster(xs, tol):
    out = []
    for x in sorted(xs):
        if out and x - out[-1][-1] <= tol: out[-1].append(x)
        else: out.append([x])
    return out


class PageModel:
    def __init__(self, page, nstaves):
        self.page = page
        H = self.H = page.height
        st = verify.staves_of(page)
        for s in st:
            s['sp'] = (s['lines'][4] - s['lines'][0]) / 4
            s['top'], s['bot'] = s['lines'][0], s['lines'][4]
        assert len(st) % nstaves == 0, (page.page_number, len(st))
        self.staves = st
        self.systems = [st[i:i + nstaves] for i in range(0, len(st), nstaves)]
        for si, sy in enumerate(self.systems):
            for k, s in enumerate(sy): s['sys'] = si; s['k'] = k
        self.glyphs = [Glyph(c, H) for c in page.chars if 'Bravura' in c['fontname']]
        # a trill's auxiliary note, a small head in parentheses, is not a note of the bar
        parens = [g for g in self.glyphs if g.code in PARENS]
        self.glyphs = [g for g in self.glyphs if not (g.code in HEADS and any(abs(p.y - g.y) < 1 and abs(p.cx - g.cx) < 6 for p in parens))]
        self.text = [c for c in page.chars if 'Bravura' not in c['fontname']]
        for g in self.glyphs:
            s = self.nearest_staff(g.y)
            g.staff = s
            g.pos = round((g.y - s['top']) / (s['sp'] / 2))
        vl = [l for l in page.lines if abs(l['x0'] - l['x1']) < 0.3]
        self.stems = [dict(x=l['x0'], top=l['top'], bot=l['bottom']) for l in vl if l['linewidth'] < 0.55]
        self.bars_v = [l for l in vl if l['linewidth'] >= 0.55]
        self.restaff_gap_heads()
        self.restaff_flags()
        stafflines = {round(y, 1) for s_ in st for y in s_['lines']}
        self.hlines = [l for l in page.lines if abs(l['y0'] - l['y1']) < 0.3 and not (round(l['top'], 1) in stafflines and l['x1'] - l['x0'] > 150)]
        # beams: filled rects of beam thickness and filled 4-point polygons
        self.beams = []
        for r in page.rects:
            if r['fill'] and 1.0 < r['height'] < 2.6 and r['width'] > 2:
                self.beams.append(dict(x0=r['x0'], x1=r['x1'], yl0=r['top'], yl1=r['bottom'], yr0=r['top'], yr1=r['bottom']))
        self.arcs, self.wedges = [], []
        hlines = []      # thin slanted strokes: the two lines of a hairpin drawn without its tip (one crossing a system break)
        for cv in page.curves:
            sig = ''.join(o[0] for o in cv['path'])
            if sig == 'mllllh' and cv['fill']:
                pts = [o[1] for o in cv['path'][:5]]
                xs = sorted({round(p[0], 2) for p in pts})
                xl, xr = min(p[0] for p in pts), max(p[0] for p in pts)
                L = sorted(p[1] for p in pts if abs(p[0] - xl) < 0.3)
                R = sorted(p[1] for p in pts if abs(p[0] - xr) < 0.3)
                if len(L) >= 2 and len(R) >= 2:
                    if L[-1] - L[0] < 1.0 and R[-1] - R[0] < 1.0 and xr - xl > 10:
                        hlines.append(dict(x0=xl, x1=xr, yl=(L[0] + L[-1]) / 2, yr=(R[0] + R[-1]) / 2))
                    else:
                        self.beams.append(dict(x0=xl, x1=xr, yl0=L[0], yl1=L[-1], yr0=R[0], yr1=R[-1]))
            elif sig == 'mclclh' and cv['fill']:
                p = cv['path']
                a, c1, c2, b = p[0][1], p[1][1], p[1][2], p[1][3]
                a2, b2 = p[2][1], p[0][1]
                (xl, yl), (xr, yr) = sorted([a, b])
                cy = (c1[1] + c2[1]) / 2
                over = cy < (yl + yr) / 2
                self.arcs.append(dict(xl=xl, yl=yl, xr=xr, yr=yr, over=over, top=cv['top'], bot=cv['bottom']))
            elif sig == 'mllllll':
                pts = [o[1] for o in cv['path']]
                tip = pts[0]
                other = [p for p in pts if abs(p[0] - tip[0]) > 1]
                kind = 'crescendo' if tip[0] < min(p[0] for p in other) else 'diminuendo'
                self.wedges.append(dict(x0=cv['x0'], x1=cv['x1'], y=(cv['top'] + cv['bottom']) / 2, kind=kind))
        # pair them: same ends, one rising and one falling; the wider end says which way it goes
        used = set()
        for i, a in enumerate(hlines):
            for j, b in enumerate(hlines):
                if j <= i or i in used or j in used: continue
                if abs(a['x0'] - b['x0']) > 0.5 or abs(a['x1'] - b['x1']) > 0.5: continue
                gl, gr = abs(a['yl'] - b['yl']), abs(a['yr'] - b['yr'])
                if max(gl, gr) > 8 or (a['yr'] - a['yl']) * (b['yr'] - b['yl']) >= 0: continue
                used |= {i, j}
                self.wedges.append(dict(x0=a['x0'], x1=a['x1'], y=(a['yl'] + a['yr'] + b['yl'] + b['yr']) / 4,
                                        kind='crescendo' if gr > gl else 'diminuendo', open_left=True))
        for i, a in enumerate(hlines):
            if i not in used: self.beams.append(dict(x0=a['x0'], x1=a['x1'], yl0=a['yl'] - 0.3, yl1=a['yl'] + 0.3,
                                                      yr0=a['yr'] - 0.3, yr1=a['yr'] + 0.3))
        self.barlines = [self.find_barlines(sy) for sy in self.systems]

    def restaff_gap_heads(self):
        """a notehead on ledger lines between two staves of a system belongs to the staff whose stem it hangs on:
        the low notes of a piano RH chord sit nearer the LH staff (SKILL.md 2.2). The stem's far end inside the other
        staff decides, as verify.py's head_staff does: a lone low note ending an RH beam group moves too. Its
        staccato or accent goes with it, and so does the accidental in front of it (a B natural under the RH read
        as B flat when the natural stayed on the LH, with no note there)"""
        moved = []
        heads = [g for g in self.glyphs if g.code in HEADS and g.code != WHOLE]
        for g in heads:
            s = g.staff
            if s['top'] <= g.y <= s['bot']: continue
            for t in self.stems:
                if t['bot'] - t['top'] < 1.5 * s['sp']: continue
                if not (abs(g.x1 - t['x']) < 0.9 or abs(g.x0 - t['x']) < 0.9): continue
                if not (t['top'] - 0.7 * s['sp'] <= g.y <= t['bot'] + 0.7 * s['sp']): continue
                far = t['top'] if abs(t['top'] - g.y) > abs(t['bot'] - g.y) else t['bot']
                s2 = self.nearest_staff(far)
                if not (s2['top'] - 0.1 <= far <= s2['bot'] + 0.1): continue
                if s2 is s or s2['sys'] != s['sys'] or abs(s2['k'] - s['k']) != 1: continue
                if not (min(s['top'], s2['top']) < g.y < max(s['bot'], s2['bot'])): continue
                g.staff = s2; g.pos = round((g.y - s2['top']) / (s2['sp'] / 2)); moved.append((g, s, s2))
                break
        for g, s, s2 in moved:
            for a in self.glyphs:
                if (a.code in STACC or a.code in ACCENT) and a.staff is s and abs(a.cx - g.cx) < 1.5 * s['sp'] \
                        and abs(a.y - g.y) < 2.5 * s['sp'] and not (s['top'] <= a.y <= s['bot']):
                    a.staff = s2; a.pos = round((a.y - s2['top']) / (s2['sp'] / 2))
                elif a.code in ACC and a.staff is s and abs(a.y - g.y) < 0.3 * s['sp'] and 0 <= g.x0 - a.x1 <= 4 * s['sp']:
                    a.staff = s2; a.pos = round((a.y - s2['top']) / (s2['sp'] / 2))
        self.moved_heads = moved

    def restaff_flags(self):
        """a flag belongs to the staff of the heads on its stem, not the staff it is nearest: the flag at the foot of
        a down-stemmed eighth in the piano RH's lower voice hangs nearer the LH, and the eighth read as a quarter
        (SKILL.md 2.3: stems and beams go by their heads, so do flags)"""
        heads = [g for g in self.glyphs if g.code in HEADS]
        self.moved_flags = []
        for g in self.glyphs:
            if g.code not in FLAGS: continue
            sp = g.staff['sp']
            for t in self.stems:
                if abs(g.x0 - t['x']) >= 1.2 or not (t['top'] - sp <= g.y <= t['bot'] + sp): continue
                hs = [h for h in heads if (abs(h.x1 - t['x']) < 0.9 or abs(h.x0 - t['x']) < 0.9)
                      and t['top'] - 0.7 * sp <= h.y <= t['bot'] + 0.7 * sp]
                if hs and hs[0].staff is not g.staff:
                    g.staff = hs[0].staff; g.pos = round((g.y - g.staff['top']) / (g.staff['sp'] / 2))
                    self.moved_flags.append(g)
                break

    def nearest_staff(self, y):
        best = None
        for s in self.staves:
            d = 0 if s['top'] <= y <= s['bot'] else min(abs(y - s['top']), abs(y - s['bot']))
            if best is None or d < best[0]: best = (d, s)
        return best[1]

    def find_barlines(self, sy):
        cover = collections.defaultdict(set)
        for l in self.bars_v:
            for k, s in enumerate(sy):
                if l['top'] <= s['top'] + 0.6 and l['bottom'] >= s['bot'] - 0.6:
                    cover[round(l['x0'], 1)].add(k)
        xs = [x for x, ks in cover.items() if len(ks) >= min(3, len(sy))]
        groups = cluster(xs, 4.5)
        x_start = sy[0]['x0']
        out = []
        for g in groups:
            if g[0] < x_start + 2: continue      # the system's opening line
            out.append((g[0], g[-1], len(g)))
        return out   # [(left x, right x, n lines)]


# ------------------------------------------------------------------ chords and rests on a staff
def stem_claims(pm, heads, s):
    """group noteheads into chords by the stem that claims them"""
    sp = s['sp']
    stems = [t for t in pm.stems if t['bot'] > s['top'] - 12 * sp and t['top'] < s['bot'] + 12 * sp
             and t['bot'] - t['top'] > 1.5 * sp]
    chords = []
    used = set()
    for t in stems:
        members = []
        for i, h in enumerate(heads):
            if h.code == WHOLE: continue
            if not (abs(h.x1 - t['x']) < 0.9 or abs(h.x0 - t['x']) < 0.9): continue
            if not (t['top'] - 0.7 * sp <= h.y <= t['bot'] + 0.7 * sp): continue
            members.append(i)
        if not members: continue
        ys = [heads[i].y for i in members]
        # up stem: heads at the stem's bottom end
        direction = 'up' if abs(max(ys) - t['bot']) < abs(min(ys) - t['top']) else 'down'
        chords.append(dict(stem=t, dir=direction, idx=members))
    # a head claimed by two stems: a unison of two voices keeps it in both; but a stem that touches a head from the
    # wrong side (a down stem at a head's right edge, an up stem at its left: a crotchet's stem against the half
    # notes beside it) gives it up to the stem it sits on properly
    proper = lambda c, i: (abs(heads[i].x1 - c['stem']['x']) < 0.9 if c['dir'] == 'up' else abs(heads[i].x0 - c['stem']['x']) < 0.9)
    owners = collections.defaultdict(list)
    for c in chords:
        for i in c['idx']: owners[i].append(c)
    changed = False
    for i, cs in owners.items():
        if len(cs) < 2: continue
        good = [c for c in cs if proper(c, i)]
        if good and len(good) < len(cs):
            for c in cs:
                if c not in good: c['idx'] = [j for j in c['idx'] if j != i]; changed = True
    if changed:
        chords = [c for c in chords if c['idx']]
        for c in chords:
            ys = [heads[i].y for i in c['idx']]; t = c['stem']
            c['dir'] = 'up' if abs(max(ys) - t['bot']) < abs(min(ys) - t['top']) else 'down'
    for c in chords: used |= set(c['idx'])
    loose = [i for i in range(len(heads)) if i not in used]
    return chords, loose


def beam_count(pm, t, direction, sp):
    n = 0
    ys = []
    for b in pm.beams:
        if not (b['x0'] - 0.6 <= t['x'] <= b['x1'] + 0.6): continue
        w = b['x1'] - b['x0']
        f = 0 if w < 1e-6 else min(max((t['x'] - b['x0']) / w, 0), 1)
        y0 = b['yl0'] + f * (b['yr0'] - b['yl0']); y1 = b['yl1'] + f * (b['yr1'] - b['yl1'])
        if y1 < t['top'] - 0.4 or y0 > t['bot'] + 0.4: continue
        ym = (y0 + y1) / 2
        if all(abs(ym - y) > 0.3 * sp for y in ys):
            ys.append(ym)
    return len(ys)


def dot_count(pm, heads, x_right, s, dots_all, taken):
    sp = s['sp']
    mine = []
    for j, d in enumerate(dots_all):
        if j in taken: continue
        if not (x_right + 0.1 * sp <= d.x0 <= x_right + 2.6 * sp): continue
        if any(abs(d.y - h.y) <= 0.75 * sp for h in heads):
            mine.append(j)
    if not mine: return 0, []
    cols = cluster([dots_all[j].x0 for j in mine], 0.5 * sp)
    # a second dot column must be close to the first (double dot): 0.5-1.2 SP
    n = 1
    if len(cols) > 1 and cols[1][0] - cols[0][-1] < 1.3 * sp: n = 2
    keep = [j for j in mine if dots_all[j].x0 <= cols[n - 1][-1] + 0.01]
    return n, keep


class Reader:
    def __init__(self, path, pages, nstaves=6, staff_names=None, lyric_font=None, lyric_size=None):
        self.pdf = pdfplumber.open(path)
        self.page_numbers = [i + 1 for i in pages]
        self.pms = [PageModel(self.pdf.pages[i], nstaves) for i in pages]
        self.nstaves = nstaves
        self.bars = []           # one dict per bar
        self.problems = []
        self.notes = []
        self.lyric_font, self.lyric_size = lyric_font, lyric_size
        # staff labels for the build log: S A T B by default; a score with other voices (S A1 A2 T B) passes its own
        self.staff_names = staff_names or ['S', 'A', 'T', 'B']

    def label(self, k):
        return self.staff_names[k] if k < len(self.staff_names) else f'staff {k}'

    # -------------------------------------------------------------- pass 1: bars and items
    def read(self):
        clef = {}
        key = None
        meter = (4, 4)
        for pi, pm in enumerate(self.pms):
            for si, sy in enumerate(pm.systems):
                bls = pm.barlines[si]
                x0 = sy[0]['x0']
                edges = [(x0, None)] + [(b[1], b) for b in bls]
                for bi in range(len(bls)):
                    xa = edges[bi][0]; xb = bls[bi][0]
                    bar = dict(num=len(self.bars) + 1, page=pi, sys=si, xa=xa, xb=xb,
                               first_in_system=(bi == 0), barline=bls[bi], staves=[])
                    self.bars.append(bar)
                    # time signature: Bravura digits E080-E089 on the top staff, numerator above denominator
                    ts = [g for g in pm.glyphs if g.staff is sy[0] and 0xE080 <= g.code <= 0xE089 and xa < g.cx < xb]
                    if ts:
                        rows = {}
                        for g in ts: rows.setdefault(g.pos, {})[round(g.x0, 1)] = g.code - 0xE080
                        # a lone row of digits is the count over a multi-bar rest (a singer's part), not a meter
                        if len(rows) >= 2:
                            num_, den_ = [int(''.join(str(d) for _, d in sorted(rows[p_].items()))) for p_ in sorted(rows)][:2]
                            meter = (num_, den_)
                    bar['meter'] = meter
                    bar['barlen'] = F(4 * meter[0], meter[1])
                    for k, s in enumerate(sy):
                        gl = [g for g in pm.glyphs if g.staff is s and xa < g.cx < xb]
                        bar['staves'].append(self.read_staff_bar(pm, s, gl, bar, k))
                        bar['staves'][-1]['slashes'] = len({round(g.x0, 1) for g in gl if g.code == SLASH})
                # the region after the last barline (courtesy key/clef) is ignored
        return self

    def read_staff_bar(self, pm, s, gl, bar, k):
        sp = s['sp']
        heads = [g for g in gl if g.code in HEADS]
        rests = [g for g in gl if g.code in RESTS]
        dots = [g for g in gl if g.code == DOT]
        flags = [g for g in gl if g.code in FLAGS]
        accs = [g for g in gl if g.code in ACC]
        clefs = [g for g in gl if g.code in CLEF]
        # dedupe identical glyphs
        def dd(lst):
            seen, out = set(), []
            for g in lst:
                key_ = (g.code, round(g.x0, 1), round(g.y, 1))
                if key_ in seen: continue
                seen.add(key_); out.append(g)
            return out
        heads, rests, dots, flags, accs = dd(heads), dd(rests), dd(dots), dd(flags), dd(accs)
        chords, loose = stem_claims(pm, heads, s)
        items = []
        taken = set()
        for c in chords:
            hs = [heads[i] for i in c['idx']]
            t = c['stem']
            types = {HEADS[h.code] for h in hs}
            if 'whole' in types: self.problems.append(f"bar {bar['num']} staff {k}: whole head on a stem")
            if types <= {'black', 'x'}:
                n = beam_count(pm, t, c['dir'], sp)
                fl = [f for f in flags if abs(f.x0 - t['x']) < 1.2 and (t['top'] - sp <= f.y <= t['bot'] + sp)]
                nf = max([FLAGS[f.code][0] for f in fl], default=0)
                if n and nf: self.problems.append(f"bar {bar['num']} staff {k}: beam and flag on one stem")
                base = F(1, 2 ** max(n, nf))
            elif types == {'half'}:
                base = F(2)
            else:
                self.problems.append(f"bar {bar['num']} staff {k}: mixed heads {types}"); base = F(1)
            xr = max(h.x1 for h in hs)
            nd, keep = dot_count(pm, hs, xr, s, dots, taken)
            taken |= set(keep)
            dur = base * (2 - F(1, 2 ** nd))
            items.append(dict(kind='chord', x=min(h.x0 for h in hs), xr=xr, heads=sorted(hs, key=lambda h: -h.y),
                              dir=c['dir'], stem=t, base=base, dots=nd, dur=dur,
                              xhead=any(h.code == XHEAD for h in hs)))
        # stemless heads (whole notes): group by x
        wl = sorted((heads[i] for i in loose), key=lambda h: h.x0)
        groups = []
        for h in wl:
            if h.code != WHOLE:
                self.problems.append(f"bar {bar['num']} staff {k}: {HEADS[h.code]} head at x{h.x0:.0f} has no stem")
            # Dorico sets the two whole notes of a second side by side, a notehead's width apart (1.7 SP): one chord
            if groups and (abs(h.x0 - groups[-1][0].x0) < 1.5 * sp
                           or (abs(h.x0 - groups[-1][0].x0) < 2.0 * sp and min(abs(h.y - o.y) for o in groups[-1]) <= 0.6 * sp)):
                groups[-1].append(h)
            else: groups.append([h])
        for g in groups:
            xr = max(h.x1 for h in g)
            nd, keep = dot_count(pm, g, xr, s, dots, taken)
            taken |= set(keep)
            items.append(dict(kind='chord', x=min(h.x0 for h in g), xr=xr, heads=sorted(g, key=lambda h: -h.y),
                              dir=None, stem=None, base=F(4), dots=nd, dur=F(4) * (2 - F(1, 2 ** nd)), xhead=False))
        for r in rests:
            nd, keep = dot_count(pm, [r], r.x1, s, dots, taken)
            taken |= set(keep)
            base = RESTS[r.code]
            items.append(dict(kind='rest', x=r.x0, xr=r.x1, y=r.y, base=base, dots=nd,
                              dur=base * (2 - F(1, 2 ** nd)), glyph=r, whole=(r.code == 0xE4E3)))
        left = [d for j, d in enumerate(dots) if j not in taken]
        for d in left:
            self.problems.append(f"bar {bar['num']} staff {k}: unclaimed dot at x{d.x0:.0f}")
        items.sort(key=lambda it: it['x'])
        self.triplets(items, [g for g in gl if g.code == TUPLET3], bar, k)
        return dict(items=items, accs=accs, clefs=clefs, s=s, glyphs=gl)

    def triplets(self, items, digits, bar, k):
        """each "3" times the run of notes it is centred over at 2/3: the run that holds three of some note value and
        whose middle is nearest the digit (the digit sits over the middle of the group, bracketed or not)"""
        for d in sorted(digits, key=lambda g: g.x0):
            best = None
            free = [it for it in items if not it.get('tup') and not it.get('whole')]
            for i in range(len(free)):
                for j in range(i, len(free)):
                    run = free[i:j + 1]
                    # a chord and its neighbour voice on one staff are not one run: stay with one stem direction
                    if len({it['dir'] for it in run if it['kind'] == 'chord'}) > 1: continue
                    tot = sum(it['dur'] for it in run)
                    unit = tot / 3
                    if unit not in (F(1, 4), F(1, 2), F(1), F(2)): continue
                    if not all(it['dur'] / unit == int(it['dur'] / unit) for it in run): continue
                    dist = abs((run[0]['x'] + run[-1]['xr']) / 2 - d.cx)
                    if best is None or dist < best[0] - 0.01: best = (dist, run)
            if best is None or best[0] > 12:
                self.problems.append(f"bar {bar['num']} staff {k}: triplet digit at x{d.x0:.0f} has no run of notes"); continue
            run = best[1]
            for it in run:
                it['dur'] = it['dur'] * F(2, 3); it['tup'] = 'mid'
            run[0]['tup'] = 'start'; run[-1]['tup'] = 'stop'

    # -------------------------------------------------------------- pass 2: voices and onsets
    BAR = F(4)

    def voices(self):
        for bar in self.bars:
            barlen = bar.get('barlen', self.BAR)
            for k, sb in enumerate(bar['staves']):
                items = sb['items']
                sb['voices'] = self.split(items, sb['s'], barlen, bar, k)
            self.rests_across(bar, barlen)
            for k, sb in enumerate(bar['staves']):
                self.rests_between(sb, barlen, bar, k)
            self.onsets(bar, barlen)
        return self

    def rests_across(self, bar, barlen):
        """rests set more than a staff space and a half outside their staff toward the staff next to it in the system
        (the piano RH lower voice's rests in the grand-staff gap, nearer the LH) are that staff's when they are just
        what one of its voices lacks, and taking them leaves their own staff's voice no longer than the bar"""
        tot = lambda seq: sum(it['dur'] for it in seq)
        for k, sb in enumerate(bar['staves']):
            s = sb['s']; sp = s['sp']; moved = False
            for vn, seq in list(sb['voices'].items()):
                if tot(seq) == barlen: continue
                for k2, out in ((k - 1, lambda it: it['y'] < s['top'] - 1.5 * sp), (k + 1, lambda it: it['y'] > s['bot'] + 1.5 * sp)):
                    if not 0 <= k2 < len(bar['staves']) or bar['staves'][k2]['s']['sys'] != s['sys']: continue
                    sb2 = bar['staves'][k2]
                    cand = [it for it in seq if it['kind'] == 'rest' and not it.get('whole') and out(it)]
                    fits = []
                    for m in range(1, min(len(cand), 4) + 1):
                        for sub in itertools.combinations(cand, m):
                            d = sum(it['dur'] for it in sub)
                            if tot(seq) - d > barlen: continue
                            dest = [v2 for v2, seq2 in sb2['voices'].items() if tot(seq2) + d == barlen]
                            if len(dest) == 1: fits.append((sub, dest[0]))
                        if fits: break
                    if len(fits) != 1: continue
                    sub, v2 = fits[0]
                    for it in sub:
                        seq.remove(it); sb['items'].remove(it)
                        sb2['voices'][v2].append(it); sb2['items'].append(it)
                        self.notes.append(f"REST bar {bar['num']}: the {it['dur']}-quarter rest at x{it['x']:.0f} between "
                                          f"{self.label(k)} and {self.label(k2)} is {self.label(k2)} voice {v2}'s")
                    sb2['voices'][v2].sort(key=lambda o: o['x']); sb2['items'].sort(key=lambda o: o['x'])
                    moved = True
                    break
            if moved:
                # what is left on this staff is split again, as if the rests had never been there
                sb['voices'] = self.split(sb['items'], s, barlen, bar, k)

    def rests_between(self, sb, barlen, bar, k):
        """on a staff of two voices the split gives a rest to the upper voice only above the middle line; Dorico
        leaves an upper-voice rest on or just under it beside a low voice, and a lower-voice rest above. Where moving
        rests from one voice to the other makes both fill the bar, and only one such move does, move them"""
        v = sb['voices']
        if sorted(v) != [1, 2]: return
        tot = lambda seq: sum(it['dur'] for it in seq)
        if tot(v[1]) == barlen and tot(v[2]) == barlen: return
        rests = [(n, it) for n in (1, 2) for it in v[n] if it['kind'] == 'rest' and not it.get('whole')]
        fits = []
        for m in range(1, min(len(rests), 4) + 1):
            for sub in itertools.combinations(rests, m):
                d1 = sum((it['dur'] if n == 2 else -it['dur']) for n, it in sub)
                if tot(v[1]) + d1 == barlen and tot(v[2]) - d1 == barlen: fits.append(sub)
            if fits: break
        if len(fits) != 1: return
        for n, it in fits[0]:
            v[n].remove(it); v[3 - n].append(it)
            self.notes.append(f"REST bar {bar['num']} {self.label(k)}: the {it['dur']}-quarter rest at x{it['x']:.0f} is voice {3 - n}'s, "
                              "which it completes")
        for n in v: v[n].sort(key=lambda it: it['x'])

    def split(self, items, s, barlen, bar, k):
        if not items:
            return {}
        sp = s['sp']
        xs = cluster([it['x'] for it in items], 0.8)
        shared = any(len(c) > 1 for c in xs)
        total = sum(it['dur'] for it in items if not (it['kind'] == 'rest' and it['whole']))
        wholes = [it for it in items if it['kind'] == 'rest' and it['whole']]
        if len(items) == 1 and wholes:
            items[0]['dur'] = barlen
            return {1: items}
        if not shared and total == barlen and not wholes:
            return {1: items}
        # two voices: stems up -> 1, down -> 2; rests and stemless by height and company
        mid = s['top'] + 2 * sp
        v = {1: [], 2: []}
        for it in items:
            if it['kind'] == 'chord' and it['dir'] == 'up': v[1].append(it)
            elif it['kind'] == 'chord' and it['dir'] == 'down': v[2].append(it)
        for it in items:
            if it['kind'] == 'chord' and it['dir'] is None:
                col = [o for o in items if o is not it and abs(o['x'] - it['x']) < 1.5 * sp and o['kind'] == 'chord']
                if any(o['dir'] == 'up' for o in col): v[2].append(it)
                elif any(o['dir'] == 'down' for o in col): v[1].append(it)
                else:
                    # a stemless head alone: the voice with less in it
                    (v[1] if sum(o['dur'] for o in v[1]) <= sum(o['dur'] for o in v[2]) else v[2]).append(it)
            elif it['kind'] == 'rest':
                if it['whole'] and len(items) > 1:
                    # whole rest beside other material: the empty voice's bar rest
                    (v[2] if not v[2] else v[1]).append(it); it['dur'] = barlen
                else:
                    (v[1] if it['y'] < mid - 0.1 else v[2]).append(it)
        for n in v: v[n].sort(key=lambda it: it['x'])
        if not v[2]: return {1: v[1]}
        if not v[1]: return {1: v[2]}
        # a stemless note under a whole rest (the lower voice holding a whole note, the upper resting) is voice 2
        if (len(v[1]) == 1 and len(v[2]) == 1 and v[1][0]['kind'] == 'chord' and v[1][0]['dir'] is None
                and v[2][0]['kind'] == 'rest' and v[2][0].get('whole') and v[2][0]['y'] < min(h.y for h in v[1][0]['heads'])):
            v[1], v[2] = v[2], v[1]
        return v

    def onsets(self, bar, barlen):
        # columns: x -> onset, learned from complete voices
        known = []
        # a down-stem chord with a second puts a head left of its stem: its column is at the stem, not its left edge
        colx = lambda it: it['stem']['x'] - 0.2 if it['kind'] == 'chord' and it['dir'] == 'down' and it['stem']['x'] - it['x'] > 1.0 else it['x']
        for sb in bar['staves']:
            for n, seq in sb['voices'].items():
                if sum(it['dur'] for it in seq) == barlen:
                    t = F(0)
                    for it in seq:
                        it['on'] = t; known.append((colx(it), t)); t += it['dur']
        known.sort()
        def lookup(x):
            best = None
            for kx, t in known:
                if abs(kx - x) < 1.2 and (best is None or abs(kx - x) < best[0]): best = (abs(kx - x), t)
            return None if best is None else best[1]
        for k, sb in enumerate(bar['staves']):
            for n, seq in sb['voices'].items():
                if sum(it['dur'] for it in seq) == barlen: continue
                t = F(0)
                for it in seq:
                    col = lookup(colx(it))
                    if col is not None and col > t: t = col
                    elif col is not None and col < t:
                        self.problems.append(f"bar {bar['num']} staff {k} voice {n}: item at x{it['x']:.0f} column onset {col} < running {t}")
                    it['on'] = t; t += it['dur']
                if t > barlen:
                    self.problems.append(f"bar {bar['num']} staff {k} voice {n}: {t} quarters > {barlen} " +
                                         ' '.join(f"{it['kind'][0]}{it['dur']}" for it in seq))

    # -------------------------------------------------------------- pass 3: clefs, keys, pitches
    def pitches(self):
        clef = {}
        key = 0
        self.keys = {}
        for bar in self.bars:
            # key signature: accidentals left of every rhythmic item by > 1 SP, on every staff
            ks = []
            for k, sb in enumerate(bar['staves']):
                sp = sb['s']['sp']
                first = min([it['x'] for it in sb['items']], default=bar['xb'])
                cl = [g for g in sb['clefs']]
                for g in cl:
                    pass
                kacc = [a for a in sb['accs'] if a.x1 < first - 0.9 * sp]
                sb['keyaccs'] = kacc
                ks.append(kacc)
            newkey = None
            # the top staff (one line, whose accidentals stand close to their notes) says how many; on other staves
            # only that many leftmost are the signature: a wide piano chord's accidentals can stand far left of it too
            for sb, kacc in zip(bar['staves'][1:], ks[1:]):
                kacc.sort(key=lambda a: a.x0)
                del kacc[len(ks[0]):]
                sb['keyaccs'] = kacc
            if any(ks):
                sharps = sum(1 for a in ks[0] if ACC[a.code] == 1)
                flats = sum(1 for a in ks[0] if ACC[a.code] == -1)
                newkey = sharps - flats
                for k, kacc in enumerate(ks[1:], 1):
                    s2 = sum(1 for a in kacc if ACC[a.code] == 1) - sum(1 for a in kacc if ACC[a.code] == -1)
                    if s2 != newkey:
                        self.problems.append(f"bar {bar['num']}: key signature disagrees across staves ({newkey} vs {s2} on staff {k})")
            elif bar['num'] == 1:
                newkey = 0
            if newkey is not None and newkey != key or bar['num'] == 1:
                key = newkey if newkey is not None else key
                self.keys[bar['num']] = key
            bar['key'] = key
            kalter = {}
            for i in range(abs(key)):
                kalter[(KEY_SHARPS if key > 0 else KEY_SHARPS[::-1])[i]] = 1 if key > 0 else -1
            for k, sb in enumerate(bar['staves']):
                s = sb['s']; sp = s['sp']
                for g in sorted(sb['clefs'], key=lambda g: g.x0):
                    clef.setdefault(k, [])
                cl_here = sorted(sb['clefs'], key=lambda g: g.x0)
                if bar['num'] == 1 and not cl_here:
                    self.problems.append(f"bar 1 staff {k}: no clef")
                note_accs = [a for a in sb['accs'] if a not in sb['keyaccs']]
                heads = [(h, it) for it in sb['items'] if it['kind'] == 'chord' for h in it['heads']]
                # attach each accidental to the nearest head at its staff position to its right
                expl = {}
                for a in note_accs:
                    cand = [(h.x0 - a.x1, h) for h, it in heads if h.pos == a.pos and -0.3 * sp <= h.x0 - a.x1 <= 5 * sp]
                    if not cand:
                        self.problems.append(f"bar {bar['num']} staff {k}: accidental at x{a.x0:.0f} pos {a.pos} has no note")
                        continue
                    h = min(cand, key=lambda c: c[0])[1]
                    expl[id(h)] = ACC[a.code]
                memory = {}
                cur_clef = clef.get(k)
                seq = sorted(heads, key=lambda p: p[0].x0)
                clefs_x = cl_here
                for h, it in seq:
                    c = cur_clef
                    for g in clefs_x:
                        if g.x0 < h.x0: c = CLEF[g.code]
                    if c is None:
                        self.problems.append(f"bar {bar['num']} staff {k}: no clef in force"); c = 'G'
                    dia = TOPLINE[c] - h.pos
                    step = STEPS[dia % 7]; octv = dia // 7
                    if id(h) in expl:
                        alt = expl[id(h)]; memory[h.pos] = alt; h_acc = True
                    elif h.pos in memory:
                        alt = memory[h.pos]; h_acc = False
                    else:
                        alt = kalter.get(step, 0); h_acc = False
                    h.__class__  # noqa
                    it.setdefault('pitch', {})[id(h)] = dict(step=step, alter=alt, oct=octv, acc=id(h) in expl,
                                                              acc_val=expl.get(id(h)), pos=h.pos)
                for g in clefs_x:
                    cur_clef = CLEF[g.code]
                if cur_clef: clef[k] = cur_clef
                sb['clef_start'] = CLEF[clefs_x[0].code] if clefs_x and clefs_x[0].x0 < min([it['x'] for it in sb['items']], default=1e9) else None
                # a clef printed just before a barline takes effect in the next bar
                if not sb['clef_start'] and bar['num'] > 1 and self.bars[bar['num'] - 2]['staves'][k].get('clef_after'):
                    sb['clef_start'] = self.bars[bar['num'] - 2]['staves'][k]['clef_after']
                if clefs_x and clefs_x[-1].x0 > max([it['x'] for it in sb['items']], default=-1e9):
                    sb['clef_after'] = CLEF[clefs_x[-1].code]
        return self

    # -------------------------------------------------------------- pass 4: ties and slurs
    def system_heads(self):
        """{(page, sys, k): [(head, item, bar)]} sorted by x"""
        out = collections.defaultdict(list)
        for bar in self.bars:
            for k, sb in enumerate(bar['staves']):
                for it in sb['items']:
                    it['bar'] = bar['num']; it['k'] = k
                    if it['kind'] == 'chord':
                        for h in it['heads']:
                            out[(bar['page'], bar['sys'], k)].append((h, it, bar))
        for v in out.values(): v.sort(key=lambda p: p[0].x0)
        return out

    def same_voice(self, a, b):
        """a and b (chords on one staff) belong to one voice: in one bar, by the voices split() made (every chord of a
        one-voice bar is one voice, whichever way its stem points); across bars, by stem direction, a stemless
        note going with either"""
        if a['bar'] == b['bar']:
            va, vb = self._vmap.get(id(a)), self._vmap.get(id(b))
            if va is not None and vb is not None: return va == vb
        return a['dir'] is None or b['dir'] is None or a['dir'] == b['dir']

    def ties_slurs(self):
        SH = self.system_heads()
        self.sh = SH
        self._vmap = {id(it): vn for bar in self.bars for sb in bar['staves'] for vn, seq in sb.get('voices', {}).items() for it in seq}
        pending = []     # arcs running off a system: (page, sys, k, arc, start head/item)
        ties = []        # (start head, item, stop head, item)
        for pi, pm in enumerate(self.pms):
            for arc in pm.arcs:
                s = pm.nearest_staff((arc['yl'] + arc['yr']) / 2)
                si, k = s['sys'], s['k']
                # a tie under ledger-line notes in a grand-staff gap can sit nearer the staff below (or above):
                # when the nearest staff has no head at either end and the neighbour on that side does, use it
                def ends(kk):
                    ss = pm.systems[si][kk]; spp = ss['sp']
                    return [h for h, it, b in SH.get((pi, si, kk), [])
                            if (h.x0 - 0.3 * spp <= arc['xl'] <= h.x1 + 3.2 * spp and abs(h.y - arc['yl']) < 2.2 * spp)
                            or (h.x0 - 3.2 * spp <= arc['xr'] <= h.x1 + 0.3 * spp and abs(h.y - arc['yr']) < 2.2 * spp)]
                if not ends(k):
                    kk = k - 1 if (arc['yl'] + arc['yr']) / 2 < s['top'] else k + 1
                    if 0 <= kk < len(pm.systems[si]) and ends(kk):
                        s = pm.systems[si][kk]; k = kk
                sp = s['sp']
                hs = SH.get((pi, si, k), [])
                sysr = s['x1']; sysl = pm.systems[si][0]['x0']
                firstx = hs[0][0].x0 if hs else 1e9
                A = [(h, it) for h, it, b in hs if h.x0 - 0.3 * sp <= arc['xl'] <= h.x1 + 3.2 * sp and abs(h.y - arc['yl']) < 2.2 * sp]
                B = [(h, it) for h, it, b in hs if h.x0 - 3.2 * sp <= arc['xr'] <= h.x1 + 0.3 * sp and abs(h.y - arc['yr']) < 2.2 * sp]
                incoming = arc['xl'] < firstx - 0.2 * sp
                outgoing = arc['xr'] > sysr - 1.5 * sp and not B
                # a tie: same staff position, nothing at that position between
                best = None
                if not incoming and not outgoing:
                    for ha, ia in A:
                        for hb, ib in B:
                            if hb.pos != ha.pos or hb.x0 <= ha.x1 or ia is ib: continue
                            # E4 to an E-flat printed on the same line is a slur: a tie never changes the pitch
                            pa, pb = ia.get('pitch', {}).get(id(ha)), ib.get('pitch', {}).get(id(hb))
                            if pa and pb and pb['acc'] and pb['alter'] != pa['alter']: continue
                            between = [h for h, it, b in hs if h.pos == ha.pos and ha.x0 < h.x0 < hb.x0 and it is not ia and it is not ib]
                            if between: continue
                            # a tie joins a note to the next one in its voice: no chord of that voice in between (an
                            # arc over other notes of a one-voice staff is a slur, whichever way their stems point)
                            mid = [it for h, it, b in hs if ia['xr'] < it['x'] < ib['x'] - 0.5 and it is not ia and it is not ib
                                   and self.same_voice(it, ia if it['bar'] == ia['bar'] else ib)]
                            if mid: continue
                            cost = abs(ha.y - arc['yl']) + abs(hb.y - arc['yr']) + 0.2 * (arc['xl'] - ha.x1) + 0.2 * (hb.x0 - arc['xr'])
                            if best is None or cost < best[0]: best = (cost, ha, ia, hb, ib)
                if best:
                    _, ha, ia, hb, ib = best
                    ia.setdefault('tie_start', set()).add(id(ha)); ib.setdefault('tie_stop', set()).add(id(hb))
                    ia.setdefault('tie_obj', {})[id(ha)] = arc['over']
                    ties.append((ha, ia, hb, ib))
                    continue
                if outgoing and A:
                    ha, ia = min(A, key=lambda p: abs(arc['xl'] - p[0].x1) + 0.3 * abs(p[0].y - arc['yl']))
                    pending.append(dict(pi=pi, si=si, k=k, arc=arc, h=ha, it=ia))
                    continue
                if outgoing:
                    # a slur set clear of the stems (beyond tie distance of any head) leaving the margin
                    ca = self.chord_near(hs, arc['xl'], arc['yl'], sp, left=True, over=arc['over'])
                    if ca is not None:
                        pending.append(dict(pi=pi, si=si, k=k, arc=arc, h=None, it=ca))
                        continue
                if incoming:
                    # matched later against the pending list
                    pending.append(dict(pi=pi, si=si, k=k, arc=arc, incoming=True, B=B))
                    continue
                # a slur
                ca = self.chord_near(hs, arc['xl'], arc['yl'], sp, left=True, over=arc['over'])
                cb = self.chord_near(hs, arc['xr'], arc['yr'], sp, left=False, over=arc['over'])
                if ca is None or cb is None or ca is cb:
                    self.problems.append(f"p{pm.page.page_number}: arc x{arc['xl']:.0f}-{arc['xr']:.0f} y{arc['yl']:.0f} matched no notes")
                    continue
                ca['slur_start'] = ca.get('slur_start', 0) + 1
                cb['slur_stop'] = cb.get('slur_stop', 0) + 1
        # pair arcs across system breaks
        outs = [p for p in pending if not p.get('incoming')]
        ins = [p for p in pending if p.get('incoming')]
        for o in outs:
            nxt = self.next_sys(o['pi'], o['si'])
            cand = [p for p in ins if (p['pi'], p['si']) == nxt and p['k'] == o['k'] and not p.get('used')]
            if not cand:
                self.problems.append(f"bar {o['it']['bar']} staff {o['k']}: arc runs off the system with no continuation")
                continue
            # the continuation at the same height order
            p = min(cand, key=lambda p: abs((p['arc']['yl'] - self.pms[p['pi']].systems[p['si']][p['k']]['top'])
                                            - (o['arc']['yr'] - self.pms[o['pi']].systems[o['si']][o['k']]['top'])))
            p['used'] = True
            hsn = self.sh.get((p['pi'], p['si'], p['k']), [])
            sp = self.pms[p['pi']].systems[p['si']][p['k']]['sp']
            ha, ia = o['h'], o['it']
            first_same = [(h, it) for h, it, b in hsn if ha is not None and h.pos == ha.pos]
            tie = None
            if first_same:
                hb, ib = first_same[0]
                if hb.x0 - 3.2 * sp <= p['arc']['xr'] <= hb.x1 + 0.3 * sp and abs(hb.y - p['arc']['yr']) < 2.2 * sp:
                    # and it is the first chord of its voice on this system, the other the last of its voice on that one
                    hso = self.sh.get((o['pi'], o['si'], o['k']), [])
                    before = [it for h, it, b in hsn if it['x'] < ib['x'] - 0.5 and self.same_voice(it, ib)]
                    after = [it for h, it, b in hso if it['x'] > ia['x'] + 0.5 and self.same_voice(it, ia)]
                    if not before and not after: tie = (hb, ib)
            if tie:
                hb, ib = tie
                ia.setdefault('tie_start', set()).add(id(ha)); ib.setdefault('tie_stop', set()).add(id(hb))
                ia.setdefault('tie_obj', {})[id(ha)] = o['arc']['over']
                ties.append((ha, ia, hb, ib))
            else:
                ia['slur_start'] = ia.get('slur_start', 0) + 1
                cb = self.chord_near(hsn, p['arc']['xr'], p['arc']['yr'], sp, left=False, over=p['arc']['over'])
                if cb is None:
                    self.problems.append(f"bar {ia['bar']}: slur continuation matched no note")
                else:
                    cb['slur_stop'] = cb.get('slur_stop', 0) + 1
        for p in ins:
            if not p.get('used'):
                self.problems.append(f"page {p['pi']+1} system {p['si']+1} staff {p['k']}: incoming arc with no start")
        # a tied note keeps its pitch across the barline: an F natural tied into the next bar is still F natural
        # there, whatever the key signature says, and the engraving prints no accidental on it
        for ha, ia, hb, ib in sorted(ties, key=lambda t: (t[1]['bar'], t[1]['x'])):
            pa, pb = ia['pitch'][id(ha)], ib['pitch'][id(hb)]
            if not pb['acc'] and pb['alter'] != pa['alter']:
                self.notes.append(f"bar {ib['bar']} {self.label(ib['k'])}: {pb['step']}{pb['oct']} tied from bar {ia['bar']} "
                                  f"keeps that note's alteration ({pa['alter']:+d}, not {pb['alter']:+d})")
                pb['alter'] = pa['alter']
        return self

    def next_sys(self, pi, si):
        if si + 1 < len(self.pms[pi].systems): return (pi, si + 1)
        return (pi + 1, 0)

    def chord_near(self, hs, x, y, sp, left, over):
        items = {id(it): it for h, it, b in hs}.values()
        best = None
        for it in items:
            if left:
                d = abs(x - (it['x'] + it['xr']) / 2)
            else:
                d = abs(x - (it['x'] + it['xr']) / 2)
            if d > 3.5 * sp: continue
            # the voice on the arc's side
            pen = 0
            if it['dir'] == 'down' and over: pen = 0.5 * sp
            if it['dir'] == 'up' and not over: pen = 0.5 * sp
            if best is None or d + pen < best[0]: best = (d + pen, it)
        return best[1] if best else None

    # -------------------------------------------------------------- pass 5: lyrics
    def lyrics(self, vocal_staves, font_re, size):
        self.lyric_font_re = font_re
        self.vocal_staves = list(vocal_staves)
        self.lyric_pt = size
        self.lyric_size = size
        self.notes = getattr(self, 'notes', [])
        rows_by_staff = collections.defaultdict(list)    # k -> [(pi, si, row tokens)]
        for pi, pm in enumerate(self.pms):
            H = pm.H
            cs = verify.dedupe_chars([c for c in pm.text if re.search(font_re, c['fontname']) and abs(c['size'] - size) < 0.15])
            for si, sy in enumerate(pm.systems):
                for k in vocal_staves:
                    s = sy[k]; sp = s['sp']
                    lim = sy[k + 1]['top'] if k + 1 < len(sy) else s['bot'] + 14 * sp
                    # the words go below their staff; ledger notes under it can push them past the midpoint to the
                    # next sung staff (which has no words above it), but never into the chord symbols over the piano
                    hi = sy[k + 1]['top'] - sp if k + 1 in vocal_staves else (s['bot'] + lim) / 2
                    band = [c for c in cs if s['bot'] < c['top'] < hi and s['x0'] - 5 < c['x0'] < s['x1'] + 5]
                    self.lyric_boxes = getattr(self, 'lyric_boxes', [])
                    self.lyric_boxes += [(pi, c['x0'], c['top'], c['x1'], c['bottom']) for c in band]
                    # a word set at the very end of the system can run on past it: keep the letters joined to it
                    for c in sorted((c for c in cs if s['bot'] < c['top'] < hi and c['x0'] >= s['x1'] + 5), key=lambda c: c['x0']):
                        if any(abs(c['top'] - b['top']) < 1.0 and -0.1 < c['x0'] - b['x1'] < 0.25 for b in band): band.append(c)
                    rows = []
                    for c in sorted(band, key=lambda c: c['top']):
                        for r in rows:
                            if abs(r[0] - c['top']) < 1.0: r[1].append(c); break
                        else: rows.append([c['top'], [c]])
                    if len(rows) > 1:
                        self.problems.append(f"p{pi+1} sys {si+1} staff {k}: {len(rows)} lyric rows {[round(r[0]) for r in rows]}")
                    for top, chars in rows:
                        rows_by_staff[k].append((pi, si, top, self.tokens(chars)))
        self.lyric_rows = rows_by_staff
        for k in vocal_staves:
            depth = 0
            for bar in self.bars:
                for it in sorted((it for v in bar['staves'][k]['voices'].values() for it in v), key=lambda it: it['on']):
                    if it['kind'] != 'chord': continue
                    it['slurcont'] = depth > 0
                    depth += it.get('slur_start', 0) - it.get('slur_stop', 0)
                    depth = max(depth, 0)
        for k, rows in rows_by_staff.items():
            carry = None      # previous syllable waiting for a hyphen decision across a system break
            for pi, si, top, toks in rows:
                pm = self.pms[pi]; s = pm.systems[si][k]; sp = s['sp']
                syls = [t for t in toks if t['t'] != '-']
                # syllabic joins
                for i, t in enumerate(toks):
                    if t['t'] == '-':
                        prv = next((x for x in reversed(toks[:i]) if x['t'] != '-'), None)
                        nxt = next((x for x in toks[i + 1:] if x['t'] != '-'), None)
                        if prv is not None: prv['join_next'] = True
                        elif carry is not None: carry['join_next'] = True
                        if nxt is not None: nxt['join_prev'] = True
                        elif prv is not None: prv['join_next'] = True
                if carry is not None and carry.get('join_next') and syls:
                    syls[0]['join_prev'] = True
                # extension lines
                for t in syls:
                    hit = [l for l in pm.hlines if top + 0.35 * size <= l['top'] <= top + 1.5 * size
                           and l['x1'] - l['x0'] > 1.0 * sp and t['x1'] - 1 <= l['x0'] <= t['x1'] + 2.5 * sp]
                    # the line is the syllable's immediately left of it: in "And I___" it starts within reach of
                    # "And" too, but "I" stands between
                    hit = [l for l in hit if not any(u is not t and u['x0'] >= t['x1'] - 0.1 and u['x1'] <= l['x0'] + 1 for u in syls)]
                    t['extend'] = bool(hit)
                    t['runs_off'] = any(l['x1'] > s['x1'] - 3 for l in hit)
                # a leading segment at the start of this system continues the previous syllable
                lead = [l for l in pm.hlines if top + 0.35 * size <= l['top'] <= top + 1.5 * size
                        and l['x1'] - l['x0'] > 1.0 * sp and l['x0'] < s['x0'] + 15 * sp
                        and (not syls or l['x1'] < syls[0]['x0'])]
                if lead and carry is not None and not carry.get('extend'):
                    carry['extend'] = True
                # assign to notes
                hs = self.sh.get((pi, si, k), [])
                chords = []
                for h, it, b in hs:
                    if it not in chords: chords.append(it)
                chords.sort(key=lambda it: it['x'])
                cand = [it for it in chords if not (it.get('tie_stop') and len(it['tie_stop']) == len(it['heads']))]
                j = 0
                for t in syls:
                    pick = None
                    inspan = []
                    for q in range(j, len(cand)):
                        it = cand[q]
                        c = (it['x'] + it['xr']) / 2
                        if t['x0'] - 0.3 * sp <= c <= t['x1'] + 0.3 * sp: inspan.append(q)
                        if c > t['x1'] + 0.3 * sp: break
                    if inspan:
                        # a syllable begins at the start of the slur it is sung over, not inside it
                        free = [q for q in inspan if not cand[q].get('slurcont')]
                        pick = free[0] if free else inspan[0]
                        if free and free[0] != inspan[0]:
                            self.notes.append(f"bar {cand[pick]['bar']} staff {k}: {t['t']!r} spans a slurred note; put on the note after the slur")
                    if pick is None:
                        rest = [(abs((cand[q]['x'] + cand[q]['xr']) / 2 - (t['x0'] + t['x1']) / 2), q) for q in range(j, len(cand))]
                        if rest and min(rest)[0] < 4 * sp:
                            pick = min(rest)[1]
                            self.problems.append(f"bar {cand[pick]['bar']} staff {k}: syllable {t['t']!r} placed by nearest note ({min(rest)[0]/sp:.1f} SP)")
                        else:
                            self.problems.append(f"p{pi+1} sys {si+1} staff {k}: syllable {t['t']!r} at x{t['x0']:.0f} has no note")
                            continue
                    cand[pick]['lyric'] = t
                    j = pick + 1
                if syls: carry = syls[-1]
        # syllabic
        for k in rows_by_staff:
            seq = [t for pi, si, top, toks in rows_by_staff[k] for t in toks if t['t'] != '-']
            for t in seq:
                a, b = t.get('join_prev'), t.get('join_next')
                t['syllabic'] = {(False, False): 'single', (False, True): 'begin', (True, True): 'middle', (True, False): 'end'}[(bool(a), bool(b))]
        return self

    @staticmethod
    def tokens(chars):
        chars = sorted(chars, key=lambda c: c['x0'])
        toks = []
        for c in chars:
            if c['text'] == ' ': continue
            c = dict(c); c['text'] = LIGATURES.get(c['text'], c['text'])
            if toks and c['x0'] - toks[-1]['x1'] < 0.25 and c['text'] != '-' and toks[-1]['t'] != '-':
                toks[-1]['t'] += c['text']; toks[-1]['x1'] = c['x1']
            else:
                toks.append({'t': c['text'], 'x0': c['x0'], 'x1': c['x1']})
        return toks

    # -------------------------------------------------------------- pass 6: marks
    def locate(self, pi, si, k, x):
        """(bar dict, onset) of the item nearest x on staff k of that system; bar start if none"""
        bars = [b for b in self.bars if b['page'] == pi and b['sys'] == si]
        bar = None
        for b in bars:
            if b['xa'] - 2 <= x <= b['xb'] + 1: bar = b; break
        if bar is None:
            bar = bars[0] if x < bars[0]['xa'] else bars[-1]
        its = [it for it in bar['staves'][k]['items'] if 'on' in it]
        if not its:
            its = [it for sb in bar['staves'] for it in sb['items'] if 'on' in it]
        if not its: return bar, F(0)
        it = min(its, key=lambda it: abs(it['x'] - x))
        return bar, it['on']

    def owner_candidates(self, pm, y_top, y_bot, s):
        """(staff above, staff below) when a dynamic or hairpin stands between two staves with a line of words under
        the upper one, else None. Nearest staff lines do not decide these: an engraving may hang a voice's dynamics
        under its words (nearer the next staff's lines) or set them over its staff (nearer the words above)."""
        sy = pm.systems[s['sys']]
        above = [t for t in sy if t['bot'] <= y_top]
        below = [t for t in sy if t['top'] >= y_bot]
        if not above or not below or not getattr(self, 'lyric_font_re', None): return None
        A, B = above[-1], below[0]
        words = [c for c in pm.text if re.search(self.lyric_font_re, c['fontname']) and abs(c['size'] - self.lyric_size) < 0.15
                 and c['top'] > A['bot'] and c['bottom'] <= y_top + 1 and A['x0'] - 5 < c['x0'] < A['x1'] + 5]
        return (A, B) if words else None

    def note_at(self, pi, st, x):
        """whether staff st has a note starting within a staff space of x (a dynamic sits under or over the note it
        marks)"""
        bars = [b for b in self.bars if b['page'] == pi and b['sys'] == st['sys'] and b['xa'] - 2 <= x <= b['xb'] + 1]
        return any(it['kind'] == 'chord' and abs((it['x'] + it.get('xr', it['x'])) / 2 - x) < 1.2 * st['sp']
                   for b in bars for it in b['staves'][st['k']]['items'])

    def owners(self):
        """{(page, id(mark)): staff} for every dynamic and hairpin standing between a staff's words and the next staff.
        A mark goes to the one of the two staves with a note starting under it; where both or neither have one, to the
        side this engraving uses, counted from the marks the notes decided (its words' side, or the staff's own side)."""
        cands, votes = [], collections.Counter()
        for pi, pm in enumerate(self.pms):
            marks = [(g, g.y - 1.5 * g.staff['sp'], g.y, g.cx, g.staff) for g in pm.glyphs if g.code in DYN]
            marks += [(w, w['y'] - 0.6 * pm.nearest_staff(w['y'])['sp'], w['y'] + 0.6 * pm.nearest_staff(w['y'])['sp'],
                       w['x0'] + 2, pm.nearest_staff(w['y'])) for w in pm.wedges]
            for m, yt, yb, x, s in marks:
                c = self.owner_candidates(pm, yt, yb, s)
                if not c: continue
                A, B = c
                a, b = self.note_at(pi, A, x), self.note_at(pi, B, x)
                cands.append((pi, m, A, B, a, b))
                if a != b: votes['upper' if a else 'lower'] += 1
        side = 'upper' if votes['upper'] > votes['lower'] else 'lower'
        self.notes.append(f"DYN placement: {votes['upper']} marks belong to the staff above them (under its words), "
                          f"{votes['lower']} to the staff below; the rest follow the {side} side")
        out = {}
        for pi, m, A, B, a, b in cands:
            out[(pi, id(m))] = A if (a and not b) else B if (b and not a) else (A if side == 'upper' else B)
        return out

    def marks(self, chord_staff=None, chord_font=None, chord_size=None):
        self.chord_staff = chord_staff
        self.dirs = collections.defaultdict(list)     # (bar num, k) -> [dict(on, kind, ...)]
        self.harm = collections.defaultdict(list)     # bar num -> [(on, root, alter, kind text, bass, bass alter)]
        self.notes = getattr(self, 'notes', [])
        own = self.owners()
        for pi, pm in enumerate(self.pms):
            for g in pm.glyphs:
                s = g.staff; si, k = s['sys'], s['k']
                if g.code in DYN:
                    s = own.get((pi, id(g)), s); si, k = s['sys'], s['k']
                    bar, on = self.locate(pi, si, k, g.x0)
                    place = 'above' if g.y < s['top'] else 'below'
                    self.dirs[(bar['num'], k)].append(dict(on=on, kind='dyn', val=DYN[g.code], place=place))
                elif g.code in STACC or g.code in ACCENT:
                    bar, _ = self.locate(pi, si, k, g.cx)
                    its = [it for it in bar['staves'][k]['items'] if it['kind'] == 'chord']
                    if not its:
                        self.problems.append(f"bar {bar['num']} staff {k}: articulation with no note"); continue
                    it = min(its, key=lambda it: abs((it['x'] + it['xr']) / 2 - g.cx))
                    it.setdefault('artic', []).append('staccato' if g.code in STACC else 'accent')
                elif g.code in (DOIT, TRILL):
                    bar, _ = self.locate(pi, si, k, g.cx)
                    its = [it for it in bar['staves'][k]['items'] if it['kind'] == 'chord']
                    if not its:
                        self.problems.append(f"bar {bar['num']} staff {k}: doit or trill with no note"); continue
                    # a doit stands just after its note, a trill sign under or over its note's start
                    it = min(its, key=lambda it: abs(it['xr'] - g.x0) if g.code == DOIT else abs(it['x'] - g.x0))
                    it['doit' if g.code == DOIT else 'trill'] = True
                elif g.code == 0xECA5:
                    pass
            for w in pm.wedges:
                s = own.get((pi, id(w)), pm.nearest_staff(w['y'])); si, k = s['sys'], s['k']
                if w.get('open_left') and w['x0'] < s['x0'] + 30:
                    continue          # the rest of a hairpin from the previous system: its stop is set from there
                b0, on0 = self.locate(pi, si, k, w['x0'])
                # the stop: the item at or just past the wedge's end
                place = 'above' if w['y'] < s['top'] else 'below'
                self.dirs[(b0['num'], k)].append(dict(on=on0, kind='wedge', val=w['kind'], place=place))
                end = (pi, si, w['x1'])
                if w['x1'] > s['x1'] - 1.5 * s['sp']:
                    # it runs off the system: it goes on at the start of the next one, on the same staff
                    npi, nsi = self.next_sys(pi, si)
                    if npi < len(self.pms):
                        npm = self.pms[npi]
                        cont = [w2 for w2 in npm.wedges if w2.get('open_left') and npm.nearest_staff(w2['y']) is npm.systems[nsi][k]
                                and w2['x0'] < npm.systems[nsi][k]['x0'] + 30 and w2['kind'] == w['kind']]
                        if cont:
                            end = (npi, nsi, cont[0]['x1'])
                        else:
                            self.problems.append(f"bar {b0['num']} staff {k}: hairpin runs off the system with no continuation")
                end_on = self.end_onset(end[0], end[1], k, end[2])
                self.dirs[(end_on[0]['num'], k)].append(dict(on=end_on[1], kind='wedge', val='stop', place=place))
            vocal = set(getattr(self, 'vocal_staves', []))
            top_m = min(s_['top'] for s_ in pm.staves) - 32 if pm.staves else 0
            bot_m = max(s_['bot'] for s_ in pm.staves) + 30 if pm.staves else 1e9

            sung = [b_ for b_ in getattr(self, 'lyric_boxes', []) if b_[0] == pi]

            def plain_word(wd, s, k):
                t = wd['text']
                if wd['bottom'] < top_m or wd['top'] > bot_m: return False                 # a header or footer
                if not re.search(r'[A-Za-z]', t): return False                               # numbers, "=", hyphens
                if wd['x1'] < s['x0'] + 1: return False                                       # a staff label
                if re.fullmatch(r'[A-G][#b\u266f\u266d]?[\w()#b+/\u266f\u266d\u00b0\u00f8-]{0,10}', t): return False   # a chord symbol
                if re.fullmatch(r'\(?(?:add|omit|maj|min|sus|dim|aug|alt|no)?[#b\u266f\u266d+]?\d*(?:[#b\u266f\u266d,+ ]*\d+)*\)?', t) \
                        and re.search(r'\d|add|omit|maj|sus|dim|aug|alt', t): return False         # a chord symbol's raised suffix
                # the words sung: any letter the lyric reader took
                if any(b_[1] < wd['x1'] and wd['x0'] < b_[3] and b_[2] < wd['bottom'] and wd['top'] < b_[4] for b_ in sung):
                    return False
                return True
            # text: rehearsal marks (bold letters), tempo, other words
            # faux bold strikes every letter twice in one place ("rriitt.."): read each once
            words = pm.page.dedupe_chars(tolerance=0.3).extract_words(extra_attrs=['fontname', 'size'], x_tolerance=1.5)
            for wd in words:
                fn = wd['fontname']
                if 'Bravura' in fn: continue
                s = pm.nearest_staff(wd['bottom'])
                si, k = s['sys'], s['k']
                if s['top'] - wd['bottom'] > 14 * s['sp'] and not (si == 0 and k == 0): continue
                if 'Bold' in fn and re.fullmatch(r'[A-Z]', wd['text']) and wd['bottom'] < s['top'] and k == 0:
                    # the box sits on the barline that starts its bar, often wholly left of it (on a double barline
                    # mid-system): the bar whose start is nearest the box's centre
                    cx = (wd['x0'] + wd['x1']) / 2
                    bar = min((b for b in self.bars if b['page'] == pi and b['sys'] == si), key=lambda b: abs(b['xa'] - cx))
                    bar['rehearsal'] = wd['text']
                elif 'Bold' in fn:
                    bar, on = self.locate(pi, si, k, wd['x0'])
                    self.dirs[(bar['num'], k)].append(dict(on=on, kind='words', val=wd['text'], bold=True,
                                                           place='above' if wd['bottom'] < s['top'] else 'below', x=wd['x0']))
                elif plain_word(wd, s, k):
                    # words in a plain weight ("pedal ad lib.", "cresc."): not the words sung (a sung staff's line of
                    # words, in the lyric font and size), not a bar number, not a chord symbol (read with the chords),
                    # not the page's margins (page_text)
                    bar, on = self.locate(pi, si, k, wd['x0'])
                    self.dirs[(bar['num'], k)].append(dict(on=on, kind='words', val=wd['text'], plain=True,
                                                           italic='Italic' in fn,
                                                           place='above' if wd['bottom'] < s['top'] else 'below', x=wd['x0']))
                    self.notes.append(f"WORDS bar {bar['num']} {self.label(k)}: {wd['text']!r} in a plain weight, read as staff text")
        # merge the words of one phrase into one direction: bold with bold, plain with plain, and only where they stand
        # together (on one line, a word's width apart), so "rit." and "pedal ad lib." in one bar stay two
        for key_, lst in self.dirs.items():
            for plain in (False, True):
                ws = sorted([d for d in lst if d['kind'] == 'words' and bool(d.get('plain')) == plain], key=lambda d: d['x'])
                head = None
                for d in ws:
                    if head is not None and d['place'] == head['place'] and d['x'] - head['x'] < 18 * (1 + len(head['val'])):
                        head['val'] += ' ' + d['val']; lst.remove(d)
                    else:
                        head = d
        # tempo
        pm = self.pms[0]
        met = [g for g in pm.glyphs if g.code == 0xECA5]
        if met:
            g = met[0]
            txt = ''.join(c['text'] for c in sorted(pm.text, key=lambda c: c['x0'])
                          if abs((pm.H - c['matrix'][5]) - g.y) < 2 and g.x1 < c['x0'] < g.x1 + 30)
            m = re.search(r'=\s*(\d+)', txt)
            if m: self.tempo = int(m.group(1))
        # chord symbols
        if chord_staff is not None:
            for pi, pm in enumerate(self.pms):
                for si, sy in enumerate(pm.systems):
                    s = sy[chord_staff]; sp = s['sp']
                    prev = sy[chord_staff - 1]
                    lo = (prev['bot'] + s['top']) / 2
                    # where the words above are another size than the symbols, size alone tells them apart: symbols can
                    # sit nearer the staff above than the piano on a tight system
                    if getattr(self, 'lyric_pt', None) not in (chord_size if isinstance(chord_size, (tuple, list)) else (chord_size,)): lo = prev['bot']
                    # a BravuraText glyph (flat, sharp, the slash of "F/A") is set larger than the letters, so its box
                    # stands higher: judged by its top, the slash fell outside and "F/A" was read as F and A
                    # (2026-11-14); it is judged by its box's middle
                    cs = [c for c in pm.page.chars
                          if lo < (c['top'] if 'BravuraText' not in c['fontname'] else (c['top'] + c['bottom']) / 2) < s['top']
                          and c['bottom'] < s['top']
                          and (('BravuraText' in c['fontname']) or (re.search(chord_font, c['fontname'])
                               and any(abs(c['size'] - z) < 0.15 for z in (chord_size if isinstance(chord_size, (tuple, list)) else (chord_size,)))))]
                    cs.sort(key=lambda c: c['x0'])
                    # words in the symbols' font and size ("pedal ad lib.", set just under a "D" and interleaved with
                    # it): a run of characters on one line with a word space in it is text, never a chord symbol
                    for tab in [c for c in cs if c['text'] in ('\t', ' ')]:
                        if tab not in cs: continue
                        row = [c for c in cs if abs(c['top'] - tab['top']) < 0.5 and c['size'] == tab['size']]
                        run = [tab]
                        for side in (-1, 1):
                            edge = tab
                            for c in sorted(row, key=lambda c: side * c['x0']):
                                if side * (c['x0'] - edge['x0']) <= 0: continue
                                gap = c['x0'] - edge['x1'] if side > 0 else edge['x0'] - c['x1']
                                if gap > 3: break
                                run.append(c); edge = c
                        run.sort(key=lambda c: c['x0'])
                        txt = re.sub(r'\s+', ' ', ''.join(' ' if c['text'] in ('\t', ' ') else c['text'] for c in run)).strip()
                        cs = [c for c in cs if not any(c is r_ for r_ in run)]
                        if not re.search(r'[a-z]{2}', txt): continue
                        bar, on = self.locate(pi, si, chord_staff, run[0]['x0'])
                        self.dirs[(bar['num'], chord_staff)].append(dict(on=on, kind='words', val=txt, place='above', x=run[0]['x0']))
                        self.notes.append(f"WORDS bar {bar['num']} {self.label(chord_staff)}: {txt!r} in the chord symbols' font, written as words")
                    # one line at a time: a word set just under a symbol ("Evenly" under "Eb", 2026-11-16) interleaves
                    # with it left to right and read as "EEvb". Letters go to lines by their top; a BravuraText glyph,
                    # set larger, to the line whose letters its box's middle is nearest
                    rows = []
                    for c in sorted((c for c in cs if 'BravuraText' not in c['fontname']), key=lambda c: c['top']):
                        if rows and c['top'] - rows[-1][0]['top'] < 1.0: rows[-1].append(c)
                        else: rows.append([c])
                    for c in (c for c in cs if 'BravuraText' in c['fontname']):
                        if not rows: rows.append([c]); continue
                        mid = (c['top'] + c['bottom']) / 2
                        min(rows, key=lambda row: abs((row[0]['top'] + row[0]['bottom']) / 2 - mid)).append(c)
                    toks = []
                    for row in rows:
                        row.sort(key=lambda c: c['x0'])
                        n0 = len(toks)
                        for c in row:
                            # a small "(add9)" can stand a little further from its chord than the chord's own letters
                            if len(toks) > n0 and (c['x0'] - toks[-1][-1]['x1'] < 1.2 or (c['text'] == '(' and c['x0'] - toks[-1][-1]['x1'] < 4)): toks[-1].append(c)
                            else: toks.append([c])
                    toks.sort(key=lambda t: t[0]['x0'])
                    for t in toks:
                        txt = ''.join({0xED60: 'b', 0xED61: 'n', 0xED62: '#', 0xF4DE: '#', 0xE87B: '/'}.get(ord(c['text']), c['text']) for c in t)
                        bar, on = self.locate(pi, si, chord_staff, t[0]['x0'])
                        # a word with no space in it ("Evenly") that no chord kind reads is words, as above
                        if re.search(r'[a-z]{2}', txt) and not txt.startswith('/'):
                            try: harmony_xml(txt, 0, None, 1)
                            except ValueError:
                                self.dirs[(bar['num'], chord_staff)].append(dict(on=on, kind='words', val=txt, place='above', x=t[0]['x0']))
                                self.notes.append(f"WORDS bar {bar['num']} {self.label(chord_staff)}: {txt!r} in the chord symbols' font, written as words")
                                continue
                        # onset: the piano column nearest the symbol's left edge, either staff
                        cand = [it for kk in (chord_staff, chord_staff + 1) for it in bar['staves'][kk]['items'] if 'on' in it]
                        if cand:
                            it = min(cand, key=lambda it: abs(it['x'] - t[0]['x0']))
                            on = it['on']
                        self.harm[bar['num']].append((on, txt))
            # "/B" alone: Dorico prints only the new bass when the chord stays; the file spells it out ("G/B")
            prev = None
            for n in sorted(self.harm):
                for j, (on, txt) in enumerate(sorted(self.harm[n])):
                    if txt.startswith('/') and prev:
                        self.harm[n][self.harm[n].index((on, txt))] = (on, prev + txt)
                        self.notes = getattr(self, 'notes', []) + [f"bar {n}: chord symbol {txt!r} printed alone; the file has {prev + txt!r}"]
                    elif not txt.startswith('/'):
                        prev = txt.split('/')[0]
        return self

    def tempo_marks(self):
        """every metronome mark on every page (marks() reads only page 1's), with the words printed beside it
        ("Expressively", "Lively, Irish jig") and the swing or straight mark (Metrico) printed over that bar; a swing
        or straight mark printed on its own over some staves becomes words and <sound><swing> on those staves. Call
        after marks(). The marks go in the first part; self.tempo stays page 1's first mark."""
        self.tempi = collections.defaultdict(list)
        swings = []
        for pi, pm in enumerate(self.pms):
            chars = pm.page.chars
            for g in [g for g in pm.glyphs if g.code in METRONOME]:
                near = [c for c in chars if 'Bravura' not in c['fontname'] and abs(c['top'] - g.y) < 8 and g.x1 < c['x0'] < g.x1 + 30]
                eq = min((c for c in near if c['text'] == '='), key=lambda c: c['x0'], default=None)
                if eq is None: continue
                row = sorted((c for c in near if abs(c['top'] - eq['top']) < 1), key=lambda c: c['x0'])
                m = re.match(r'\s*=\s*(\d+)', ''.join(c['text'] for c in row))
                if not m: continue
                dot = any(o.code == MET_DOT and 0 < o.x0 - g.x0 < 8 and abs(o.y - g.y) < 2 for o in pm.glyphs)
                num_end = [c for c in row if c['text'].isdigit()][-1]['x1']
                # the words: the text line starting just right of the number, or just left of the note
                cand = [w for w in pm.page.extract_words(extra_attrs=['fontname', 'size'], x_tolerance=1.5)
                        if 'Bravura' not in w['fontname'] and 'Metrico' not in w['fontname'] and 'Bold' not in w['fontname']
                        and abs((w['top'] + w['bottom']) / 2 - g.y) < 14]
                start = sorted((w for w in cand if g.x0 - 5 <= w['x0'] < num_end + 12 and abs(w['top'] - eq['top']) >= 1
                                and not re.fullmatch(r'[=\d\s]+', w['text'])), key=lambda w: w['x0'])
                words = []
                if start:
                    words = [start[0]]
                    for w in sorted(cand, key=lambda w: w['x0']):
                        if w['x0'] > words[-1]['x1'] and w['x0'] - words[-1]['x1'] < 6 and abs(w['top'] - words[-1]['top']) < 1: words.append(w)
                s = min((s for sy in pm.systems for s in sy if s['top'] > g.y - 2), key=lambda s: s['top'], default=None)
                if s is None: continue
                bar, on = self.locate(pi, s['sys'], s['k'], g.x0)
                self.tempi[bar['num']].append(dict(on=on, unit=METRONOME[g.code], dot=dot, bpm=int(m.group(1)),
                                                   words=' '.join(w['text'] for w in words) or None))
                self.notes.append(f"TEMPO bar {bar['num']}: {'dotted ' if dot else ''}{METRONOME[g.code]}-quarter note = {m.group(1)}"
                                  + (f", {' '.join(w['text'] for w in words)!r}" if words else ''))
            for w in pm.page.extract_words(extra_attrs=['fontname', 'size'], x_tolerance=1.5):
                if 'Metrico' not in w['fontname'] or '=' not in w['text']: continue
                kind = 'swing' if w['text'].endswith('\ue2a0') else 'straight'
                s = min((s for sy in pm.systems for s in sy if s['top'] > w['bottom']), key=lambda s: s['top'] - w['bottom'], default=None)
                if s is None: continue
                bar, on = self.locate(pi, s['sys'], s['k'], w['x0'])
                swings.append((bar['num'], on, s['k'], kind))
        for num, on, k, kind in sorted(set(swings)):
            tm = next((t for t in self.tempi.get(num, []) if t['on'] == on), None)
            if tm is not None:
                tm['swing'] = kind           # printed with the tempo mark, over every staff: it goes with the tempo
                continue
            self.dirs[(num, k)].append(dict(on=on, kind='swing', val=kind))
            self.notes.append(f"SWING bar {num} beat {1 + on} {self.label(k)}: {kind}")
        return self

    def fermatas(self):
        """fermatas (Bravura U+E4C0 above, U+E4C1 below): each on the note or rest of the staff it is printed over
        (under) whose centre is nearest, and on every other voice's item at that onset on that staff"""
        n = 0
        for pi, pm in enumerate(self.pms):
            for g in pm.glyphs:
                if g.code not in FERMATA: continue
                if g.staff['top'] - 0.5 <= g.y <= g.staff['bot'] + 0.5: s = g.staff
                elif FERMATA[g.code] == 'upright':
                    s = min((s for sy in pm.systems for s in sy if s['top'] > g.y), key=lambda s: s['top'], default=g.staff)
                else:
                    s = max((s for sy in pm.systems for s in sy if s['bot'] < g.y), key=lambda s: s['bot'], default=g.staff)
                bar = next((b for b in self.bars if b['page'] == pi and b['sys'] == s['sys'] and b['xa'] - 2 <= g.cx <= b['xb'] + 1), None)
                if bar is None:
                    self.problems.append(f"p{pi + 1}: fermata at x{g.x0:.0f} is in no bar"); continue
                its = [it for v in bar['staves'][s['k']]['voices'].values() for it in v]
                if not its:
                    self.problems.append(f"bar {bar['num']} {self.label(s['k'])}: fermata with no note or rest"); continue
                it = min(its, key=lambda it: abs((it['x'] + it['xr']) / 2 - g.cx))
                for o in its:
                    if o['on'] == it['on']: o['fermata'] = FERMATA[g.code]
                n += 1
                self.notes.append(f"FERMATA bar {bar['num']} {self.label(s['k'])} beat {1 + it['on']}")
        return self

    def end_onset(self, pi, si, k, x):
        """a hairpin's end: the last item that starts at or before x (+1 SP), as (bar, onset + its duration if it
        ends before x)"""
        bars = [b for b in self.bars if b['page'] == pi and b['sys'] == si]
        best = None
        for b in bars:
            for it in b['staves'][k]['items']:
                if 'on' in it and it['x'] <= x + 2:
                    if best is None or it['x'] > best[1]['x']: best = (b, it)
        if best is None: return bars[0], F(0)
        return best[0], best[1]['on']

    # -------------------------------------------------------------- emit MusicXML
    def beams_of(self, it, pm):
        """[(level, 'begin'|'continue'|'end'|'forward hook'|'backward hook')] for a chord's stem"""
        t = it['stem']
        if t is None or it['base'] >= 1: return []
        sp = pm.systems[0][0]['sp']
        bs = []
        for b in pm.beams:
            if not (b['x0'] - 0.6 <= t['x'] <= b['x1'] + 0.6): continue
            w = b['x1'] - b['x0']
            f = 0 if w < 1e-6 else min(max((t['x'] - b['x0']) / w, 0), 1)
            y0 = b['yl0'] + f * (b['yr0'] - b['yl0']); y1 = b['yl1'] + f * (b['yr1'] - b['yl1'])
            if y1 < t['top'] - 0.4 or y0 > t['bot'] + 0.4: continue
            bs.append(((y0 + y1) / 2, b))
        if not bs: return []
        # level 1 is at the stem tip
        tip = t['top'] if it['dir'] == 'up' else t['bot']
        bs.sort(key=lambda p: abs(p[0] - tip))
        out = []
        for lvl, (ym, b) in enumerate(bs, 1):
            at0 = abs(b['x0'] - t['x']) < 1.0
            at1 = abs(b['x1'] - t['x']) < 1.0
            if at0 and at1: continue
            if b['x1'] - b['x0'] < 2.5 * sp and (at0 or at1):
                # a hook: does another stem sit at its other end?
                other = b['x1'] if at0 else b['x0']
                if not any(abs(s2['x'] - other) < 1.0 for s2 in pm.stems):
                    out.append((lvl, 'forward hook' if at0 else 'backward hook')); continue
            out.append((lvl, 'begin' if at0 else ('end' if at1 else 'continue')))
        return out

    def page_text(self):
        """[(page number, line of text)] printed in a page's top margin (over the first system's tempo and rehearsal
        marks) or bottom margin (under the last system's marks): headers, footers, page numbers"""
        out = []
        for pi, pm in enumerate(self.pms):
            if not pm.staves: continue
            top = min(s['top'] for s in pm.staves) - 32
            bot = max(s['bot'] for s in pm.staves) + 30
            cs = verify.dedupe_chars([c for c in pm.text if c['bottom'] < top or c['top'] > bot])
            rows = []
            for c in sorted(cs, key=lambda c: (round(c['top']), c['x0'])):
                if rows and abs(rows[-1][-1]['top'] - c['top']) < 2 and c['x0'] - rows[-1][-1]['x1'] < 20: rows[-1].append(c)
                else: rows.append([c])
            for r_ in rows:
                r_.sort(key=lambda c: c['x0'])
                t = ''
                for i, c in enumerate(r_):
                    if i and c['x0'] - r_[i - 1]['x1'] > 0.25 * c['size']: t += ' '
                    t += c['text']
                t = re.sub(r'\s+', ' ', t).strip()      # some exports set the word spaces as tabs
                if t: out.append((self.page_numbers[pi], t))
        return out

    def emit(self, path, meta, parts):
        """parts: [(name, abbrev, [staff indices], midi program)]"""
        DIV = 24
        E = []
        w = E.append
        w('<?xml version="1.0" encoding="UTF-8" standalone="no"?>')
        w('<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">')
        w('<score-partwise version="4.0">')
        w(f'<work><work-title>{esc(meta["title"])}</work-title></work>')
        w('<identification>')
        for role, nm in meta.get('creators', []):
            w(f'<creator type="{role}">{esc(nm)}</creator>')
        w('<encoding><software>rehearsal-tracks: Dorico PDF glyph reader</software>'
          f'<encoding-date>{meta["date"]}</encoding-date>'
          '<supports element="accidental" type="yes"/><supports element="beam" type="yes"/>'
          '<supports element="stem" type="yes"/></encoding>')
        w('</identification>')
        # page 210 x 297 mm at 7 mm per 40 tenths
        w('<defaults><scaling><millimeters>7</millimeters><tenths>40</tenths></scaling>'
          '<page-layout><page-height>1697</page-height><page-width>1200</page-width>'
          '<page-margins type="both"><left-margin>80</left-margin><right-margin>80</right-margin>'
          '<top-margin>80</top-margin><bottom-margin>80</bottom-margin></page-margins></page-layout></defaults>')
        w(f'<credit page="1"><credit-words default-x="600" default-y="1610" justify="center" valign="top" font-size="22">{esc(meta["title"])}</credit-words></credit>')
        lines = meta.get('credit_lines', [])
        if lines:
            w('<credit page="1">' + ''.join(
                (f'<credit-words default-x="1120" default-y="1540" justify="right" valign="top" font-size="10">' if i == 0
                 else '<credit-words>') + esc(l) + ('\n' if i < len(lines) - 1 else '') + '</credit-words>'
                for i, l in enumerate(lines)) + '</credit>')
        if meta.get('copyright'):
            cl = meta['copyright']
            w('<credit page="1">' + ''.join(
                (f'<credit-words default-x="600" default-y="70" justify="center" valign="bottom" font-size="6">' if i == 0
                 else '<credit-words>') + esc(l) + ('\n' if i < len(cl) - 1 else '') + '</credit-words>'
                for i, l in enumerate(cl)) + '</credit>')
        # plain-weight words that are part of the credits (an "Arranged by" line set low, beside the first system) are
        # credits, not staff text
        creds = re.sub(r'\W', '', ' '.join([meta.get('title', '')] + list(meta.get('credit_lines', []))
                                            + list(meta.get('copyright', [])))).lower()
        for key_, lst in self.dirs.items():
            for d in [d for d in lst if d['kind'] == 'words' and d.get('plain')]:
                if re.sub(r'\W', '', d['val']).lower() in creds:
                    lst.remove(d); self.notes.append(f"WORDS bar {key_[0]}: {d['val']!r} is part of the credits, not staff text")
        for key_, lst in list(self.dirs.items()):
            for d in [d for d in lst if d['kind'] == 'words' and d.get('plain')]:
                n_ = re.sub(r'\W', '', d['val']).lower()
                same = [e for (b_, k_), l2 in self.dirs.items() if b_ == key_[0] for e in l2
                        if e is not d and e['kind'] == 'words' and not e.get('plain')
                        and re.sub(r'\W', '', e['val']).lower() == n_]
                # ... or as the words of a tempo mark (tempo_marks())
                same += [tm for tm in getattr(self, 'tempi', {}).get(key_[0], [])
                         if n_ and n_ in re.sub(r'\W', '', str(tm.get('words') or '')).lower()]
                if same: lst.remove(d)
        # what each page prints above its first system and below its last: running headers ("Full score", the title
        # and page number), footers. SKILL.md, "A transcription is the whole page"; the title block on page 1 is above.
        said = {re.sub(r'\W', '', str(v)).lower() for v in [meta.get('title', '')] + list(meta.get('credit_lines', []))
                + list(meta.get('copyright', []))}
        for (page, text) in self.page_text():
            t_ = re.sub(r'\W', '', text).lower()
            if t_ in said or (len(t_) > 6 and t_ in creds): continue     # already a credit (a line of it)
            w(f'<credit page="{page}"><credit-words>{esc(text)}</credit-words></credit>')
        w('<part-list>')
        vocal = [p for p in parts if len(p[2]) == 1]
        if len(vocal) > 1:
            w('<part-group type="start" number="1"><group-symbol>bracket</group-symbol><group-barline>no</group-barline></part-group>')
        for pn, (name, ab, ks, prog) in enumerate(parts, 1):
            if pn == len(vocal) + 1 and len(vocal) > 1:
                w('<part-group type="stop" number="1"/>')
            w(f'<score-part id="P{pn}"><part-name>{esc(name)}</part-name><part-abbreviation>{esc(ab)}</part-abbreviation>'
              f'<score-instrument id="P{pn}-I1"><instrument-name>{esc(name)}</instrument-name></score-instrument>'
              f'<midi-instrument id="P{pn}-I1"><midi-channel>{pn if pn < 10 else pn + 1}</midi-channel><midi-program>{prog}</midi-program></midi-instrument></score-part>')
        w('</part-list>')
        for pn, (name, ab, ks, prog) in enumerate(parts, 1):
            w(f'<part id="P{pn}">')
            multi = len(ks) > 1
            self._open_slurs = collections.defaultdict(list)   # (staff, voice) -> slur numbers open, innermost last
            cur_clefs = {}
            for bar in self.bars:
                pm = self.pms[bar['page']]
                attrs = ''
                num = bar['num']
                w(f'<measure number="{num}">')
                BARLEN = bar.get('barlen', self.BAR)
                new_meter = num == 1 or bar.get('meter') != self.bars[num - 2].get('meter')
                if num == 1 or num in self.keys or new_meter:
                    a = '<attributes>'
                    if num == 1: a += f'<divisions>{DIV}</divisions>'
                    if num == 1 or num in self.keys: a += f'<key><fifths>{self.keys.get(num, bar["key"])}</fifths></key>'
                    if new_meter:
                        bt, bty = bar.get('meter', (4, 4))
                        a += f'<time><beats>{bt}</beats><beat-type>{bty}</beat-type></time>'
                    if num == 1 and multi: a += f'<staves>{len(ks)}</staves>'
                    if num == 1:
                        for si_, k in enumerate(ks, 1):
                            c = bar['staves'][k]['clef_start'] or 'G'
                            a += clef_xml(c, si_ if multi else None); cur_clefs[k] = c
                    a += '</attributes>'
                    attrs = a
                # clef changes
                for si_, k in enumerate(ks, 1):
                    c = bar['staves'][k].get('clef_start')
                    if num > 1 and c and c != cur_clefs.get(k):
                        attrs += '<attributes>' + clef_xml(c, si_ if multi else None) + '</attributes>'
                        cur_clefs[k] = c
                # a slash region (SLASH heads, no pitches: the bar reads as rests) starts and stops as MusicXML's
                # measure-style slash, so a reader draws slashes where the page does
                for si_, k in enumerate(ks, 1):
                    now = bool(bar['staves'][k].get('slashes'))
                    was = num > 1 and bool(self.bars[num - 2]['staves'][k].get('slashes'))
                    if now != was:
                        attrs += (f'<attributes><measure-style{f' number="{si_}"' if multi else ''}>'
                                  f'<slash type="{'start' if now else 'stop'}" use-stems="no"/></measure-style></attributes>')
                w(attrs)
                if bar.get('barline_left'):
                    pass
                if pn == 1 and bar.get('rehearsal'):
                    w(f'<direction placement="above"><direction-type><rehearsal enclosure="square">{bar["rehearsal"]}</rehearsal></direction-type></direction>')
                if pn == 1 and getattr(self, 'tempi', None) is not None:
                    for tm in self.tempi.get(num, []): w(tempo_xml(tm, DIV))
                elif pn == 1 and num == 1 and getattr(self, 'tempo', None):
                    w(f'<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit>'
                      f'<per-minute>{self.tempo}</per-minute></metronome></direction-type><sound tempo="{self.tempo}"/></direction>')
                pos = F(0)
                for si_, k in enumerate(ks, 1):
                    sb = bar['staves'][k]
                    vs = sb['voices'] or {1: []}
                    dirs = sorted(self.dirs.get((num, k), []), key=lambda d: d['on'])
                    harm = sorted(self.harm.get(num, []), key=lambda h: h[0]) if (multi and si_ == 1 and getattr(self, 'chord_staff', None) == k) else []
                    for vn, seq in sorted(vs.items()):
                        voice = vn + (4 if si_ == 2 else 0)
                        if pos > 0:
                            w(f'<backup><duration>{int(pos * DIV)}</duration></backup>'); pos = F(0)
                        if not seq:
                            w(f'<note><rest measure="yes"/><duration>{int(BARLEN * DIV)}</duration><voice>{voice}</voice>'
                              + (f'<staff>{si_}</staff>' if multi else '') + '</note>')
                            pos = BARLEN
                            continue
                        pend_d = dirs if vn == min(vs) else []
                        pend_h = harm if vn == min(vs) else []
                        for idx, it in enumerate(seq):
                            if it['on'] > pos:
                                # directions/harmony before the gap
                                w(f'<forward><duration>{int((it["on"] - pos) * DIV)}</duration><voice>{voice}</voice>'
                                  + (f'<staff>{si_}</staff>' if multi else '') + '</forward>')
                                pos = it['on']
                            nxt_on = seq[idx + 1]['on'] if idx + 1 < len(seq) else BARLEN + 1
                            for d in [d for d in pend_d if d['on'] < nxt_on]:
                                w(direction_xml(d, d['on'] - it['on'], si_ if multi else None, DIV))
                                pend_d.remove(d)
                            for h in [h for h in pend_h if h[0] < nxt_on]:
                                w(harmony_xml(h[1], h[0] - it['on'], si_ if multi else None, DIV))
                                pend_h.remove(h)
                            w(self.note_xml(it, voice, si_ if multi else None, DIV, pm, bar))
                            pos += it['dur']
                        for d in pend_d: w(direction_xml(d, d['on'] - pos, si_ if multi else None, DIV))
                        for h in pend_h: w(harmony_xml(h[1], h[0] - pos, si_ if multi else None, DIV))
                        if pos < BARLEN:
                            w(f'<forward><duration>{int((BARLEN - pos) * DIV)}</duration><voice>{voice}</voice>'
                              + (f'<staff>{si_}</staff>' if multi else '') + '</forward>')
                            pos = BARLEN
                bl = bar['barline']
                if bar is self.bars[-1]:
                    w('<barline location="right"><bar-style>light-heavy</bar-style></barline>')
                elif bl[2] >= 2:
                    w('<barline location="right"><bar-style>light-light</bar-style></barline>')
                w('</measure>')
            w('</part>')
        w('</score-partwise>')
        open(path, 'w').write('\n'.join(E) + '\n')

    def note_xml(self, it, voice, staff, DIV, pm, bar):
        stf = f'<staff>{staff}</staff>' if staff else ''
        if it['kind'] == 'rest':
            meas = it.get('whole') and it['dur'] == bar.get('barlen', self.BAR)
            s = '<note>' + ('<rest measure="yes"/>' if meas else '<rest/>') + f'<duration>{int(it["dur"] * DIV)}</duration>'
            s += f'<voice>{voice}</voice>'
            if not meas: s += f'<type>{TYPE[it["base"]]}</type>' + '<dot/>' * it['dots']
            if it.get('tup'): s += TIME_MOD
            s += stf
            nots = f'<tuplet type="{it["tup"]}"/>' if it.get('tup') in ('start', 'stop') else ''
            if it.get('fermata'): nots += f'<fermata type="{it["fermata"]}"/>'
            if nots: s += f'<notations>{nots}</notations>'
            return s + '</note>'
        out = ''
        beams = self.beams_of(it, pm)
        heads = sorted(it['heads'], key=lambda h: h.y, reverse=True)   # low to high
        for i, h in enumerate(heads):
            p = it['pitch'][id(h)]
            s = '<note>' + ('<chord/>' if i else '')
            s += f"<pitch><step>{p['step']}</step>" + (f"<alter>{p['alter']}</alter>" if p['alter'] else '') + f"<octave>{p['oct']}</octave></pitch>"
            s += f'<duration>{int(it["dur"] * DIV)}</duration>'
            ts = id(h) in it.get('tie_stop', set()); tb = id(h) in it.get('tie_start', set())
            if ts: s += '<tie type="stop"/>'
            if tb: s += '<tie type="start"/>'
            s += f'<voice>{voice}</voice><type>{TYPE[it["base"]]}</type>' + '<dot/>' * it['dots']
            if p['acc']:
                s += '<accidental>' + {1: 'sharp', -1: 'flat', 0: 'natural'}[p['acc_val']] + '</accidental>'
            if it.get('tup'): s += TIME_MOD
            if it['dir']: s += f'<stem>{it["dir"]}</stem>'
            if h.code == XHEAD: s += '<notehead>x</notehead>'
            s += stf
            if i == 0:
                for lvl, kind in beams: s += f'<beam number="{lvl}">{kind}</beam>'
            nots = ''
            if ts: nots += '<tied type="stop"/>'
            if tb: nots += '<tied type="start" orientation="%s"/>' % ('over' if it.get('tie_obj', {}).get(id(h)) else 'under')
            if i == 0:
                # nested slurs (one inside another, or two ending on one note) need their own numbers
                op = getattr(self, '_open_slurs', collections.defaultdict(list))[(staff, voice)]
                for _ in range(it.get('slur_stop', 0)): nots += f'<slur type="stop" number="{op.pop() if op else 1}"/>'
                for _ in range(it.get('slur_start', 0)):
                    n_ = min(set(range(1, 7)) - set(op)); op.append(n_)
                    nots += f'<slur type="start" number="{n_}"/>'
                if it.get('tup') in ('start', 'stop'): nots += f'<tuplet type="{it["tup"]}"/>'
                if it.get('trill'): nots += '<ornaments><trill-mark/></ornaments>'
                if it.get('artic') or it.get('doit'):
                    nots += '<articulations>' + ''.join(f'<{a}/>' for a in it.get('artic', [])) + ('<doit/>' if it.get('doit') else '') + '</articulations>'
                if it.get('fermata'): nots += f'<fermata type="{it["fermata"]}"/>'
            if nots: s += f'<notations>{nots}</notations>'
            if i == 0 and it.get('lyric'):
                t = it['lyric']
                s += f'<lyric number="1"><syllabic>{t["syllabic"]}</syllabic><text>{esc(t["t"])}</text>' + ('<extend/>' if t.get('extend') else '') + '</lyric>'
            s += '</note>'
            out += s
        return out


    # -------------------------------------------------------------- lyric repairs and melisma lines
    def lyric_fix(self, k, bar, on, text=None, syllabic=None, extend=None, add=None, why=''):
        """change the syllable on staff k at (bar, onset); `add` puts a new one on a note that has none"""
        b = self.bars[bar - 1]
        its = [it for v in b['staves'][k]['voices'].values() for it in v if it['kind'] == 'chord' and it['on'] == on]
        if not its: raise ValueError(f'no note on staff {k} bar {bar} at {on}')
        it = its[0]
        if add is not None:
            if it.get('lyric'): raise ValueError(f'bar {bar} staff {k} at {on} already has {it["lyric"]["t"]!r}')
            it['lyric'] = dict(t=add, syllabic=syllabic or 'single', extend=bool(extend), fixed=True)
        else:
            t = it.get('lyric')
            if t is None: raise ValueError(f'bar {bar} staff {k} at {on}: no syllable to fix')
            if text is not None: t['t'] = text
            if syllabic is not None: t['syllabic'] = syllabic
            if extend is not None: t['extend'] = extend
            t['fixed'] = True
        self.notes.append(f"FIX bar {bar} {self.label(k)} beat {1 + on}: {why}")

    def melisma_lines(self, vocal_staves):
        """a syllable held over moving (not tied) notes that carry no syllable gets an extender, even where
        the page prints a hyphen (SKILL.md 2.5)"""
        for k in vocal_staves:
            seq = [it for bar in self.bars for it in sorted((it for v in bar['staves'][k]['voices'].values() for it in v), key=lambda it: it['on'])]
            for i, it in enumerate(seq):
                t = it.get('lyric')
                if not t or t.get('extend'): continue
                held = []
                for nx in seq[i + 1:]:
                    if nx['kind'] != 'chord' or nx.get('lyric'): break
                    held.append(nx)
                if held and any(len(nx.get('tie_stop', ())) < len(nx['heads']) for nx in held):
                    t['extend'] = True; t['added_line'] = True
                    self.notes.append(f"LINE bar {it['bar']} {self.label(k)}: {t['t']!r} held over {len(held)} moving note(s); "
                                      f"the page prints {'a hyphen' if t['syllabic'] in ('begin','middle') else 'nothing'}, the file an extender")
        return self

    def matching_lines(self, vocal_staves, share=0.5):
        """a word-end syllable held only by a tie, printed without a line, gets one when the same word on the same
        figure (its note value and the length it is tied through) is printed with a line more often than not
        elsewhere in the piece: the engraver dropped it in a few places (SKILL.md 2.5)"""
        figs = {}
        for k in vocal_staves:
            seq = [it for bar in self.bars for it in sorted((it for v in bar['staves'][k]['voices'].values() for it in v), key=lambda it: it['on'])]
            for i, it in enumerate(seq):
                t = it.get('lyric')
                if not t or t['syllabic'] not in ('single', 'end') or not it.get('tie_start'): continue
                held = it['dur']
                for nx in seq[i + 1:]:
                    if nx['kind'] != 'chord' or nx.get('lyric') or not nx.get('tie_stop'): break
                    held += nx['dur']
                    if not nx.get('tie_start'): break
                figs.setdefault((t['t'], it['dur'], held), []).append((k, it, t))
        for (word, dur, held), occ in figs.items():
            lined = sum(1 for _, _, t in occ if t.get('extend'))
            if not lined or lined / len(occ) <= share: continue
            for k, it, t in occ:
                if t.get('extend'): continue
                t['extend'] = True; t['added_line'] = True
                self.notes.append(f"LINE bar {it['bar']} {self.label(k)}: {word!r} tied through, printed with no line; "
                                  f"{lined} of the {len(occ)} same words on the same figure have one")
        return self


LIGATURES = verify.LIGATURES   # Academico's fi and fl ligatures have no Unicode mapping in these PDFs; one table, kept in verify.py

TYPE = {F(4): 'whole', F(2): 'half', F(1): 'quarter', F(1, 2): 'eighth', F(1, 4): '16th', F(1, 8): '32nd'}


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def clef_xml(c, number):
    n = f' number="{number}"' if number else ''
    return {'G': f'<clef{n}><sign>G</sign><line>2</line></clef>',
            'G8': f'<clef{n}><sign>G</sign><line>2</line><clef-octave-change>-1</clef-octave-change></clef>',
            'F': f'<clef{n}><sign>F</sign><line>4</line></clef>'}[c]


def direction_xml(d, off, staff, DIV):
    stf = f'<staff>{staff}</staff>' if staff else ''
    o = f'<offset>{int(off * DIV)}</offset>' if off else ''
    if d['kind'] == 'dyn':
        return (f'<direction placement="{d["place"]}"><direction-type><dynamics><{d["val"]}/></dynamics></direction-type>'
                f'{o}{stf}</direction>')
    if d['kind'] == 'wedge':
        return f'<direction placement="{d["place"]}"><direction-type><wedge type="{d["val"]}" number="1"/></direction-type>{o}{stf}</direction>'
    if d['kind'] == 'words':
        b = (' font-weight="bold"' if d.get('bold') else '') + (' font-style="italic"' if d.get('italic') else '')
        return f'<direction placement="{d["place"]}"><direction-type><words{b}>{esc(d["val"])}</words></direction-type>{o}{stf}</direction>'
    if d['kind'] == 'swing':
        return (f'<direction placement="above">{swing_figure(d["val"])}{o}{stf}'
                f'<sound>{SWING_XML[d["val"]]}</sound></direction>')
    raise ValueError(d)


def swing_figure(kind):
    """the printed figure as MusicXML draws it: two beamed eighths = a triplet quarter and eighth (swing), or = two
    beamed eighths (straight). The page prints the figure, not words; words standing in for it would be text the page
    does not print."""
    note = lambda t, inner='': f'<metronome-note><metronome-type>{t}</metronome-type>{inner}</metronome-note>'
    pair = (note('eighth', '<metronome-beam number="1">begin</metronome-beam>')
            + note('eighth', '<metronome-beam number="1">end</metronome-beam>'))
    trip = lambda ty: f'<metronome-tuplet type="{ty}" bracket="yes"><actual-notes>3</actual-notes><normal-notes>2</normal-notes></metronome-tuplet>'
    right = (note('quarter', trip('start')) + note('eighth', trip('stop'))) if kind == 'swing' else pair
    return f'<direction-type><metronome>{pair}<metronome-relation>equals</metronome-relation>{right}</metronome></direction-type>'
SWING_XML = {'swing': '<swing><first>2</first><second>1</second><swing-type>eighth</swing-type></swing>',
             'straight': '<swing><straight/></swing>'}


def tempo_xml(tm, DIV):
    """a tempo mark from Reader.tempo_marks(): the metronome mark, <sound tempo> in quarters a minute (a dotted
    quarter = 75 is 112.5), the swing mark printed with it, and its words as a direction of their own after it"""
    unit = {F(2): 'half', F(1): 'quarter', F(1, 2): 'eighth'}[tm['unit']]
    q = tm['bpm'] * tm['unit'] * (F(3, 2) if tm['dot'] else 1)
    qs = str(int(q)) if q.denominator == 1 else f'{float(q):g}'
    o = f'<offset>{int(tm["on"] * DIV)}</offset>' if tm['on'] else ''
    sw = tm.get('swing')
    s = (f'<direction placement="above"><direction-type><metronome><beat-unit>{unit}</beat-unit>' + ('<beat-unit-dot/>' if tm['dot'] else '')
         + f'<per-minute>{tm["bpm"]}</per-minute></metronome></direction-type>'
         + (swing_figure(sw) if sw else '') + o
         + (f'<sound tempo="{qs}">{SWING_XML[sw]}</sound>' if sw else f'<sound tempo="{qs}"/>') + '</direction>')
    if tm.get('words'):
        s += f'<direction placement="above"><direction-type><words>{esc(tm["words"])}</words></direction-type>{o}</direction>'
    return s


KIND = [('maj9', 'major-ninth', None), ('aug', 'augmented', None), ('maj7', 'major-seventh', None), ('m7', 'minor-seventh', None), ('m9', 'minor-ninth', None), ('m6', 'minor-sixth', None), ('m11', 'minor-11th', None),
        ('dim7', 'diminished-seventh', None), ('dim', 'diminished', None), ('9', 'dominant-ninth', None),
        ('9sus4', 'suspended-fourth', None), ('7sus4', 'suspended-fourth', None), ('sus2', 'suspended-second', None),
        ('sus4', 'suspended-fourth', None), ('sus', 'suspended-fourth', None), ('m', 'minor', None),
        ('7', 'dominant', None), ('6', 'major-sixth', None), ('add9', 'major', 'add9'), ('11', 'dominant-11th', None),
        ('', 'major', None)]


def harmony_xml(txt, off, staff, DIV):
    m = re.fullmatch(r'([A-G])([b#n]?)(.*?)(?:/([A-G])([b#n]?))?', txt)
    if not m: raise ValueError(f'chord symbol {txt!r}')
    root, ra, rest, bass, ba = m.groups()
    alt = {'b': -1, '#': 1}
    kind = None
    # Dorico sets "(add9)", "(add11)", "(omit3)" smaller after the kind: the kind text keeps them, degrees play them
    degs = re.findall(r'\((add|omit|#|b)(\d+)\)', rest)
    base = re.sub(r'\((?:add|omit|#|b)\d+\)', '', rest)
    for suf, k, deg in KIND:
        if base == suf: kind = (k, suf); break
    if kind is None: raise ValueError(f'chord kind {rest!r} in {txt!r}')
    s = '<harmony print-frame="no"><root><root-step>%s</root-step>%s</root>' % (root, f'<root-alter>{alt[ra]}</root-alter>' if ra in alt else '')
    s += f'<kind text="{esc(rest)}">{kind[0]}</kind>'
    if bass:
        s += '<bass><bass-step>%s</bass-step>%s</bass>' % (bass, f'<bass-alter>{alt[ba]}</bass-alter>' if ba in alt else '')
    for typ, n in degs:
        s += (f'<degree print-object="no"><degree-value>{n}</degree-value><degree-alter>{ {"#": 1, "b": -1}.get(typ, 0) }</degree-alter>'
              f'<degree-type>{"subtract" if typ == "omit" else "add"}</degree-type></degree>')
    if off: s += f'<offset>{int(off * DIV)}</offset>'
    if staff: s += f'<staff>{staff}</staff>'
    return s + '</harmony>'



def finish(r, pre, final, meta, parts):
    """Write the file twice: `pre` exactly as read, and `final` with words ended at melismas so Sibelius draws the
    extender lines (SKILL.md 2.5). Make any Cantai copy from `pre`: Cantai reads the hyphens."""
    from chorale.musicxml import break_words_at_melismas
    r.emit(pre, meta, parts)
    xml, changed = break_words_at_melismas(open(pre).read())
    open(final, 'w').write(xml)
    print('problems', len(r.problems)); print('\n'.join(r.problems))
    print('notes', len(getattr(r, 'notes', []))); print('\n'.join(getattr(r, 'notes', [])))
    print('word breaks at melismas', len(changed)); print('\n'.join(changed))
