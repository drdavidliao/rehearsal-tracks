"""Stamp the lesson plan's steps onto the score PDF: a translucent circled label (A1, A2 ...) on the staff of the
part(s) that step teaches, at the bar where it starts, with the play counts beside it."""
import io, os, re, sys
from fractions import Fraction as F
from reportlab.pdfgen import canvas as rlcanvas
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from pypdf import PdfReader, PdfWriter
from . import render      # registers the fonts
from . import plan as planmod
from . import unison

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dorico_reader as dex

from . import analyze
UNI = '#E0A100'      # unison shading: amber, apart from the part colours


class _PartK(dict):
    """part name -> its staff in each system (the sung staves come first, top to bottom); iterates the score's parts"""
    def __missing__(self, p): return analyze.PARTS.index(p)
    def get(self, p, d=None): return analyze.PARTS.index(p) if p in analyze.PARTS else d
    def __iter__(self): return iter(list(analyze.PARTS))


class _Col(dict):
    def __missing__(self, p): return analyze.EVERYONE if p == 'all' else analyze.colour(p)


PART_K = _PartK()
COL = _Col()


def text_w(t, font, size):
    return pdfmetrics.stringWidth(t, font, size)


class Stamper:
    def __init__(self, reader):
        self.r = reader
        self.marks = {}      # page index -> [draw ops]
        self.used = {}       # (page, sys, staff, bar) -> x already taken
        self.hide = {}       # page -> [(x0, x1, y0, y1)] where badges sit: counts under them are left out

    def geom(self, bar, k, on=0):
        b = self.r.bars[bar - 1]
        pm = self.r.pms[b['page']]
        s = pm.systems[b['sys']][k]
        items = [it for it in b['staves'][k]['items']]
        if on:
            # a phrase that starts inside the bar: just before its first note
            at = [it['x'] for it in items if it.get('on') == on]
            if at: return b, pm, s, min(at) - 3
        x_first = min([it['x'] for it in items], default=b['xa'] + 6)
        # at the start of a system the bar begins with clef and key: start by the first note instead
        x = max(b['xa'] + 3, x_first - 10) if b['first_in_system'] else b['xa'] + 3
        return b, pm, s, x

    def floor(self, pm, si, x0, x1):
        """the lowest point of the system above (its last staff, and the words under it) between x0 and x1,
        or None on a page's first system: marks set above a system stay below it"""
        if si == 0: return None
        prev, cur = pm.systems[si - 1][-1], pm.systems[si][0]
        mid = (prev['bot'] + cur['top']) / 2
        words = [c['bottom'] for c in pm.text if prev['bot'] < c['top'] < mid and c['x1'] > x0 and c['x0'] < x1]
        lines = [l['bottom'] for l in pm.hlines if prev['bot'] < l['top'] < mid and l['x1'] > x0 and l['x0'] < x1]   # extenders
        return max(words + lines + [prev['bot']])

    def badge(self, bar, k, label, cap, color, lift=4.4, dx=0, on=0):
        """queue a badge; badges on the same staff, bar and onset are laid out together"""
        self.queue = getattr(self, 'queue', {})
        self.queue.setdefault((bar, k, lift, dx, on), []).append((label, cap, color))

    def layout(self):
        self.row_end = {}    # (bar, staff) -> right end of the badges and caption laid out there
        self.row_start = {}  # (bar, staff) -> their left end
        pending = []         # why tags, laid out once all the badges are
        # every part badge's place, before any is laid out: a caption that runs on must not land on the next one
        others = []
        for (bar2, k2, lift2, dx2, on2) in self.queue:
            if lift2 < 6:
                b2, _, _, x2 = self.geom(bar2, k2, on2)
                others.append((b2['page'], b2['sys'], k2, x2 + dx2))
        for (bar, k, lift, dx, on), bs in sorted(self.queue.items(), key=lambda kv: kv[0][2]):
            b, pm, s, x = self.geom(bar, k, on)
            x += dx
            if k == 0 and lift < 6 and bar in self.letter_bars and not on:
                x += 15          # clear the boxed rehearsal letter
            r = 6.3
            sp = s['sp']
            cy = s['top'] - lift * sp
            before = False       # the badge goes before the letter box, its caption to the left
            if lift >= 6:
                # the everyone row: where systems are close it would land on the words of the system above. Then
                # it goes as low as clears them, and with no room above the part's badges, into their row after them
                capw0 = max((text_w(c, 'Sans', 5.6) for _, c, _ in bs if c), default=0)
                fl = self.floor(pm, b['sys'], x - 4, x + 2 * r * len(bs) + capw0 + 12)
                if fl is not None and cy - r < fl + 1:
                    cy = fl + 1 + r
                    low = s['top'] - 4.4 * sp
                    if cy + r > low - r - 1:
                        cy = low
                        if (bar, k) in self.row_end:
                            x = self.row_end[(bar, k)] + 6
                            if x + 2 * r * len(bs) + capw0 + 12 > float(pm.page.width) - 8:
                                # no room after them before the page edge: before the letter box instead
                                # (the boxed letter sits just left of the bar's first barline)
                                x = (b['xa'] - 16 if bar in self.letter_bars else self.row_start[(bar, k)]) - 4 - 2 * r * len(bs)
                                before = True
                        elif bar in self.letter_bars:
                            x += 15 - dx
            if lift < 6 and k > 0:
                # stay below the words of the staff above: the middle of the gap between them and this staff
                above = [c['bottom'] for c in pm.text if s['top'] - 14 * sp < c['bottom'] < s['top'] - 2
                         and x - 30 < c['x0'] < x + 90]
                if above:
                    cy = max(cy, (max(above) + s['top']) / 2 - 1)
            pw = float(pm.page.width)
            dyn = [g for g in pm.glyphs if g.staff is s and g.code in dex.DYN and g.y < s['top'] and abs(g.y - 4 - cy) < r + 6]
            n = len(bs)
            span = n * 2 * r + (n - 1) * 1.5
            # the circles stay at the bar; they only step past a dynamic sitting right under them
            if on:
                # a badge on a pickup note stays on the note: above a dynamic printed there, not past it
                over = [g for g in dyn if x - 1 <= g.x1 and g.x0 <= x + span + 1]
                if over:
                    up = min(g.y for g in over) - 7 - r
                    # words above the lifted circle, or reaching into it: the tenor's "Aa" ended 0.5 pt below the bass's
                    # A5 there and was not counted, so A5 sat on it (an SATB with piano, m2, 2026-11-28)
                    words = [c['bottom'] for c in pm.text if s['top'] - 14 * sp < c['bottom'] and c['top'] < up + r
                             and c['bottom'] < s['top'] and x - 10 < c['x0'] < x + span + 10] if k > 0 else []
                    fl = self.floor(pm, b['sys'], x - 4, x + span + 4) if k == 0 else None
                    if words or (fl is not None and up - r < fl + 1):
                        # no room above it (the words of the staff above): just left of the dynamic, caption left
                        x = min(g.x0 for g in over) - span - 2
                        before = True
                    else:
                        cy = up
                        dyn = [g for g in pm.glyphs if g.staff is s and g.code in dex.DYN and g.y < s['top'] and abs(g.y - 4 - cy) < r + 6]
            if on and not before:
                # nor on a beam or stem over the note: above it where the words of the staff above leave room, else
                # just after it
                x_note = x + 3 - dx     # geom's place is 3 pt before the pickup's first note
                after = False
                ink = [(bm['x0'], bm['x1'], min(bm['yl0'], bm['yr0']), max(bm['yl1'], bm['yr1'])) for bm in pm.beams]
                ink += [(t['x'] - 0.3, t['x'] + 0.3, t['top'], t['bot']) for t in pm.stems]
                hit = lambda: [i for i in ink if s['top'] - 6 * sp < i[2] < s['top'] + sp and x - 1 <= i[1]
                               and i[0] <= x + span + 1 and i[2] < cy + r + 1 and i[3] > cy - r - 1]
                for _ in range(6):
                    ins = hit()
                    if not ins: break
                    up = min(i[2] for i in ins) - 1.5 - r
                    words = [c['bottom'] for c in pm.text if s['top'] - 14 * sp < c['bottom'] < s['top'] - 2
                             and x - 10 < c['x0'] < x + span + 10] if k > 0 else []
                    if not words or up - r > max(words) + 0.5:
                        cy = up
                    else:
                        x = max(i[1] for i in ins) + 1.5
                        after = True
                # "just after" the beam must not cross the barline or sit on a dynamic: alto 2's H1 after its pickup
                # triplet covered the next bar's mf and barline (an SATB with piano, m95, 2026-11-28). Then just before
                # the pickup's first ink (its accidental), caption left, where that is clear; else past the barline and
                # the dynamic
                dyn_at = lambda x_: [g for g in pm.glyphs if g.staff is s and g.code in dex.DYN and g.x1 > x_ - 1
                                     and g.x0 < x_ + span + 1 and abs(g.y - 4 - cy) < r + 6]
                if after and (x + span + 1 > b['xb'] or dyn_at(x)):
                    first = min([g.x0 for g in pm.glyphs if g.staff is s and (g.code in dex.HEADS or g.code in dex.ACC)
                                  and x_note - 12 < g.x1 and g.x0 <= x_note + 1] + [x_note])     # its head and accidental, not a rest before it
                    xb_ = first - 1.5 - span
                    blocked = ([g for g in pm.glyphs if g.staff is s and g.x1 > xb_ - 0.5 and g.x0 < xb_ + span + 0.5
                                and abs(g.y - cy) < r + 8] +
                               [i for i in ink if i[1] > xb_ - 0.5 and i[0] < xb_ + span + 0.5 and i[2] < cy + r and i[3] > cy - r] +
                               [c for c in pm.text if c['x1'] > xb_ - 0.5 and c['x0'] < xb_ + span + 0.5
                                and c['bottom'] - 0.2 * (c['bottom'] - c['top']) > cy - r and c['top'] < cy + r] +
                               dyn_at(xb_))
                    if not blocked and xb_ > s['x0'] + 2 and xb_ > b['xa']:
                        x, before = xb_, True
                    else:
                        x = max(x, b['xb'] + 3)
                        for _ in range(3):
                            d_ = dyn_at(x)
                            if not d_: break
                            x = max(g.x1 for g in d_) + 2
            for g in ([] if before or on else dyn):
                if x - 1 <= g.x1 and g.x0 <= x + span + 1:
                    x = g.x1 + 2
            # on the top staff the circles keep off printed words at their height too (a tempo word, a boxed letter):
            # they step right past them. "In1" sat on "Very slowly" and "G2" on the boxed G (2026-11-16). Only there:
            # at a lower staff the text at that height is the words of the staff above, which the badge already sits
            # below, and stepping past them took badges out of their bars (the sweep, 2026-11-16)
            if not before and k == 0:
                box_x = [o['xa'] for o in self.r.bars if k == 0 and lift < 6 and o['num'] in self.letter_bars
                         and o['page'] == b['page'] and o['sys'] == b['sys']]
                for _ in range(6):
                    ink_c = [c for c in pm.text if c['bottom'] - 0.2 * (c['bottom'] - c['top']) > cy - r and c['top'] < cy + r
                             and c['x1'] > x - 0.5 and c['x0'] < x + span + 0.5 and c['x0'] > s['x0']]
                    blk = [c['x1'] for c in ink_c] + [xa + 3 for xa in box_x if xa - 18 <= x + span + 0.5 and xa + 3 >= x - 0.5]
                    if not blk: break
                    x = max(blk) + 2
            # below the top staff the badge sits between the words of the staff above and its own staff; where that gap
            # is too small for the circle it touches a word (G1 on the sopranos' "oh", an SATB with piano, m73,
            # 2026-11-16). Then it steps right past that word, or else left of it, but never further than about one
            # word: past a line of words it leaves its bar (the sweep's lesson the same day)
            if not before and k > 0 and lift < 6:
                # a word's extender line is part of it: stepping right off the tenor's "Aa" put the bass's A5 on its
                # line (2026-11-28)
                above_bot = pm.systems[b['sys']][k - 1]['bot']
                ext = [l for l in pm.hlines if above_bot + 0.5 < l['top'] < s['top'] - 0.5]

                def touching(x_, lines=True):
                    return [c for c in pm.text if c['bottom'] - 0.2 * (c['bottom'] - c['top']) > cy - r and c['top'] < cy + r
                            and c['x1'] > x_ - 0.5 and c['x0'] < x_ + span + 0.5 and c['x0'] > s['x0']] + \
                           [l for l in (ext if lines else []) if cy - r < l['top'] < cy + r and l['x1'] > x_ - 0.5
                            and l['x0'] < x_ + span + 0.5 and l['x0'] > s['x0']]

                def step(lines):
                    # right past what it touches, or else left of it: about a word at most, and never out of its bar
                    # (stepping left off a line took L2-L4 over the barline before their bar, 2026-11-28)
                    hit = touching(x, lines)
                    if not hit: return x
                    xr = x
                    for _ in range(3):
                        t_ = touching(xr, lines)
                        if not t_: break
                        xr = max(c['x1'] for c in t_) + 1.5
                    xl = min(c['x0'] for c in hit) - span - 1.5
                    if not touching(xr, lines) and xr - x <= 22 and xr + span < b['xb'] - 1:
                        return xr
                    if not touching(xl, lines) and x - xl <= 22 and xl > s['x0'] + 2 and xl > b['xa'] + 1:
                        return xl
                    return None
                # clear of words and their lines where it can be; else clear of the words at least
                x_ = step(True)
                if x_ is None: x_ = step(False)
                if x_ is not None: x = x_
            caps = [c for _, c, _ in bs if c]
            if n == 1:
                cap = caps[0] if caps else ''
            else:
                cap = '  ·  '.join(f"{lab}: {c}" for lab, c, _ in bs if c)
            capw = text_w(cap, 'Sans', 5.6) if cap else 0
            # on the top staff a caption also keeps off the boxed letter of a bar on this system (just left of its barline)
            boxes = [o['xa'] for o in self.r.bars if k == 0 and o['num'] in self.letter_bars and o['page'] == b['page'] and o['sys'] == b['sys']]
            # nor on printed words: the words of the staff above, or a boxed letter at a system's start, which can
            # stand further left of the bar's barline than `boxes` allows for
            # the caption's own height against the words' ink: a font box's bottom fifth is descender space
            ink_text = [c for c in pm.text if c['bottom'] - 0.2 * (c['bottom'] - c['top']) > cy - 2.2 and c['top'] < cy + 2.2]
            # and off a word's extender line at its height, off any staff: with one count per shared rhythm, captions
            # that had gone left of a count ran right onto the line of the staff above's words (2026-11-28)
            lines_ink = [l for l in pm.hlines if cy - 3 < l['top'] < cy + 3 and l['x1'] - l['x0'] < 150
                         and not any(t['top'] - 0.6 <= l['top'] <= t['bot'] + 0.6 for sy_ in pm.systems for t in sy_)]
            def decide(ink_text):
                def clear(a0, a1):
                    # not across a system's bracket and opening barline, which run from its top staff to its last: below
                    # the top staff a caption stays inside the staff or wholly in the margin (page 6, 2026-11-16); over the
                    # top staff the margin is clear (the sweep: a soprano caption there had been sent past a boxed letter)
                    bracket = k > 0 and a0 <= s['x0'] + 1 and a1 >= s['x0'] - 12
                    return (a0 > 8 and not bracket and a1 < pw - 8 and all(g.x1 < a0 or g.x0 > a1 for g in dyn)
                            and all(xa + 3 < a0 or xa - 18 > a1 for xa in boxes)
                            and all(c['x1'] < a0 or c['x0'] > a1 for c in ink_text))
                side = 'right'
                if before and cap:
                    side = 'left'
                counted = (bar, k) in getattr(self, 'count_y', {}) and lift < 6

                def run_on():
                    # the caption to the right, past whatever is in its way at its height
                    a0 = x + span + 1.5
                    for _ in range(8):
                        a1 = a0 + capw + 6
                        block = ([g.x1 for g in dyn if g.x0 <= a1 and g.x1 >= a0] +
                                 [xa + 3 for xa in boxes if xa - 18 <= a1 and xa + 3 >= a0] +
                                 [c['x1'] for c in ink_text if c['x0'] <= a1 and c['x1'] >= a0])
                        if not block: break
                        a0 = max(block) + 2
                    return a0
                if before and cap and not clear(x - capw - 8, x - 1.5):
                    # left of a pickup's dynamic, a caption with no room on the left (the page edge at a system's start:
                    # three captions ran off page 6, 2026-11-16) runs on to the right past the dynamic instead
                    a0 = run_on()
                    side = ('right', a0 - (x + span + 1.5)) if clear(a0, a0 + capw + 6) else 'above'
                elif before:
                    pass
                elif cap and counted and clear(x - capw - 8, x - 1.5) and x - capw - 8 > self.r.pms[b['page']].systems[b['sys']][k]['x0']:
                    side = 'left'          # the count runs along the right: the caption goes back into the bar before
                elif cap and not clear(x + span + 1.5, x + span + capw + 8):
                    side = 'left' if clear(x - capw - 8, x - 1.5) else 'above'
                    if side == 'above':
                        # no room either side of the circles: 'above' lands on the words of the staff above, so
                        # rather run the caption on to the right past the dynamic in its way, where that is clear
                        # past the dynamic in its way, and past any words at the caption's height after it
                        a0 = run_on()
                        if a0 > x + span + 1.5 and clear(a0, a0 + capw + 6):
                            side = ('right', a0 - (x + span + 1.5))
                return side, clear, run_on
            # a line is soft: a caption runs on past a long extender line only where it lands no more than about a
            # word further on than it would ignoring lines (a caption had run to the far end of a "Doo" line,
            # 2026-11-28)
            side, clear, run_on = decide(ink_text + lines_ink)
            side_w, clear_w, run_on_w = decide(ink_text)
            sh_ = lambda sd: sd[1] if isinstance(sd, tuple) else 0
            if (side == 'above' and side_w != 'above') or sh_(side) > sh_(side_w) + 25:
                side, clear, run_on = side_w, clear_w, run_on_w
            # a say step's caption with no room beside its badge that would run on into the next badge on its row
            # (or sit above, on the words of the staff above) is just "say": the checklist has the words. Its
            # caption ran past the next bar's dynamic and onto that bar's own badges and caption, three staves
            # at once (an SATB with piano, a say step for m70 against J's badges in m71, 2026-11-27)
            short = getattr(self, 'short', {}).get((bar, k, bs[0][0])) if n == 1 else None
            if short and cap and (isinstance(side, tuple) or side == 'above'):
                reach = x + span + 1.5 + (side[1] if isinstance(side, tuple) else 0) + capw + 6
                if side == 'above' or any(p_ == b['page'] and sy_ == b['sys'] and k_ == k and x + span < x2 < reach
                                          for p_, sy_, k_, x2 in others):
                    cap = short
                    capw = text_w(cap, 'Sans', 5.6)
                    if clear(x + span + 1.5, x + span + capw + 8):
                        side = 'right'
                    elif clear(x - capw - 8, x - 1.5):
                        side = 'left'
                    else:
                        a0 = run_on()
                        side = ('right', a0 - (x + span + 1.5)) if clear(a0, a0 + capw + 6) else 'above'
            circles = []
            for m, (lab, c, col) in enumerate(bs):
                circles.append((x + r + m * (2 * r + 1.5), lab, col))
            self.marks.setdefault(b['page'], []).append(('group', circles, cy, r, cap, side, bs[0][2], pm.H))
            # a count written over this bar gives way to the badge: the badge says where to start
            x_lo = x - 2 if side != 'left' else x - capw - 10
            x_hi = x + span + (capw + 10 + (side[1] if isinstance(side, tuple) else 0) if cap and side != 'left' and side != 'above' else 2)
            self.hide.setdefault(b['page'], []).append((x_lo, x_hi, cy - r - 0.5, cy + r + 0.5))
            self.row_end[(bar, k)] = max(self.row_end.get((bar, k), 0), x_hi)
            self.row_start[(bar, k)] = min(self.row_start.get((bar, k), x_lo), x_lo)
            why = getattr(self, 'whys', {}).get((bar, k))
            if why and lift < 6:
                xa_ = (x + span + capw + 10) if (cap and side == 'right') else x + span + 3
                pending.append((b, pm, k, x, xa_, cy, r) + why)
        # the why tags go last, around every badge: within the block's bars where they end on the system, short of
        # the next badge on their row, in short form where the long one does not fit
        for b, pm, k, x, xa_, cy, r, why, why_short, to in pending:
            pw = float(pm.page.width)
            e = self.r.bars[to - 1]
            end = e['xb'] - 4 if (e['page'], e['sys']) == (b['page'], b['sys']) else pw - 8
            for x0, x1, y0, y1 in self.hide.get(b['page'], []):
                if x0 > xa_ and y0 < cy + 4.2 and y1 > cy - 4.2: end = min(end, x0 - 2)
            if xa_ + text_w(why, 'Sans-Oblique', 5.8) + 8 > end:
                why = why_short
            ww = text_w(why, 'Sans-Oblique', 5.8) + 8

            def words_at(a0, a1, yc):
                # printed words the tag would cover: the words of the staff above, on a row above (2026-11-16, the
                # tag sat on the altos' "lay - deh")
                return [c for c in pm.text if c['bottom'] - 0.2 * (c['bottom'] - c['top']) > yc - 4.2 and c['top'] < yc + 4.2
                        and c['x1'] > a0 and c['x0'] < a1]
            if xa_ + ww > end and x - 4 - ww >= 30 and xa_ + ww > pw - 8:
                xa_, cyw = x - 4 - ww, cy                  # no room to the right: to the left of the badge
            elif xa_ + ww > end:
                xa0, cy_up = min(x, pw - 8 - ww), cy - 2 * r - 3
                fl = self.floor(pm, b['sys'], xa0, xa0 + ww) if k == 0 else None
                if fl is not None and cy_up - 4.2 < fl + 1:
                    cy_up = min(fl + 5.2, cy - r - 4.4)       # not onto the words of the system above
                if words_at(xa0, xa0 + ww, cy_up) and x - 4 - ww >= 30 and not words_at(x - 4 - ww, x - 4, cy):
                    xa_, cyw = x - 4 - ww, cy              # the row above has words: to the left of the badge
                else:
                    xa_, cyw = xa0, cy_up                  # a row above, kept on the page
            else:
                cyw = cy
            self.marks[b['page']].append(('why', xa_, cyw, why, pm.H))

    def split_line(self, bar, label, parts=None, pu=None):
        """the dashed line where a letter's second half starts: through all the sung staves, or, for parts whose
        second half starts elsewhere, through theirs only, just before their pickup note when they have one"""
        if pu is not None:
            bar -= 1
        b = self.r.bars[bar - 1]
        pm = self.r.pms[b['page']]
        sy = pm.systems[b['sys']]
        xa = b['xa']
        if b['first_in_system']:
            # a system's first bar begins with clef and key: the line goes just before the first note or rest
            xs = [it['x'] for sb in b['staves'][:len(analyze.PARTS)] for it in sb['items']]
            if xs: xa = min(xs) - 6
        lw = text_w(label, 'Sans-Bold', 6.5) + 4

        def label_dx(x, top):
            # the label (12 pt over the line's top) steps right past a bar number at its height: one sat under
            # "J 2nd half" (2026-11-16). Only a number: stepping past the words of the staff above took labels a line
            # of words away from their line (the sweep, 2026-11-16)
            y0, y1 = top - 12 - 6.5, top - 12 + 1.5
            dx = 0
            for _ in range(4):
                hit = [c['x1'] for c in pm.text if c['text'].isdigit() and c['top'] < y1 and c['bottom'] > y0 and c['x1'] > x + 2 + dx and c['x0'] < x + 2 + dx + lw]
                if not hit: break
                dx = max(hit) + 2 - (x + 2)
            return dx
        def label_at(x, top, s):
            # a part's own split label, 12 pt over its line's top, lands on the words of the staff above (an SATB's
            # m58, 2026-11-16): then it goes just under those words, where it fits over its staff, and steps
            # right past a dynamic or bar number there
            base = top - 12
            box = lambda yb, dx: (x + 2 + dx, x + 2 + dx + lw, yb - 5.2, yb + 1.5)
            def ink(yb, dx):
                a0, a1, y0, y1 = box(yb, dx)
                words = [c for c in pm.text if c['bottom'] - 0.2 * (c['bottom'] - c['top']) > y0 and c['top'] < y1 and c['x1'] > a0 and c['x0'] < a1]
                dyns = [g for g in pm.glyphs if g.code in dex.DYN and g.y + 0.5 > y0 and g.y - 1.5 * g.staff['sp'] < y1 and g.x1 > a0 and g.x0 < a1]
                return words, dyns
            yb = base
            words = [c for c in ink(yb, 0)[0] if not c['text'].isdigit()]      # a bar number is stepped past, below
            if words:
                low = max(c['bottom'] - 0.2 * (c['bottom'] - c['top']) for c in words) + 6.4
                if low + 1.5 <= s['top'] - 0.5:
                    yb = low
            dx = 0
            for _ in range(4):
                words, dyns = ink(yb, dx)
                blk = [c['x1'] for c in words if yb != base or c['text'].isdigit()] + [g.x1 for g in dyns]
                if not blk: break
                dx = max(blk) + 2 - (x + 2)
            if dx > 25: dx = 0
            return dx, yb - base

        if parts is None:
            top = sy[0]['top'] - 14
            fl = self.floor(pm, b['sys'], xa, xa + lw)
            if fl is not None:
                top = max(top, min(fl + 18, sy[0]['top'] - 2))    # the label sits 12 pt over the line's top
            self.marks.setdefault(b['page'], []).append(('split', xa, top, sy[len(analyze.PARTS) - 1]['bot'] + 4, label, pm.H, label_dx(xa, top)))
            return
        for i, p in enumerate(sorted(parts, key=PART_K.get)):
            k = PART_K[p]
            s = sy[k]
            x = xa
            if pu is not None:
                at = [it['x'] for it in b['staves'][k]['items'] if it.get('on') == pu]
                x = (min(at) if at else b['xa'] + (b['xb'] - b['xa']) * float(pu) / float(self.barlen)) - 4
            t_ = s['top'] - 1.6 * s['sp']
            dx, dy = (label_at(x, t_, s) if i == 0 else (0, 0))
            self.marks.setdefault(b['page'], []).append(('split', x, t_, s['bot'] + 1.6 * s['sp'], label if i == 0 else '', pm.H,
                                                         dx, dy))

    def flag(self, bar, text):
        b = self.r.bars[bar - 1]
        pm = self.r.pms[b['page']]
        s = pm.systems[b['sys']][0]
        self.marks.setdefault(b['page'], []).append(('flag', b['xa'] + 20, s['top'] - 26, text, pm.H))

    def collisions(self):
        """every badge circle, caption, why tag and count syllable that lands on printed words, a word's extender line,
        a dynamic, or (a circle) a barline: [(page, kind, label, what)]. Printed on every run, so a remade score is
        looked at where it needs it (2026-11-28)"""
        out = []
        for pg, ops in sorted(self.marks.items()):
            pm = self.r.pms[pg]
            hide = self.hide.get(pg, [])
            staves = [s for sy in pm.systems for s in sy]
            ext = [l for l in pm.hlines if l['x1'] - l['x0'] < 150
                   and not any(s['top'] - 0.6 <= l['top'] <= s['bot'] + 0.6 for s in staves)]
            dyns = [g for g in pm.glyphs if g.code in dex.DYN]
            bl = [(o['xb'], pm.systems[o['sys']][0]['top'], pm.systems[o['sys']][len(analyze.PARTS) - 1]['bot'])
                  for o in self.r.bars if o['page'] == pg]

            def on(x0, x1, y0, y1, barline=False):
                what = [''.join(c.get('text', '') for c in pm.text if c['x1'] > x0 and c['x0'] < x1 and c['top'] < y1
                                and c['bottom'] - 0.2 * (c['bottom'] - c['top']) > y0)]
                what = [f'words "{what[0]}"'] if what[0] else []
                if any(l['x1'] > x0 and l['x0'] < x1 and y0 < l['top'] < y1 for l in ext): what.append('an extender line')
                if any(g.x1 > x0 + 0.5 and g.x0 < x1 - 0.5 and g.y - 6 < y1 and g.y + 1 > y0 for g in dyns): what.append('a dynamic')
                if barline and any(x0 + 1 < xb < x1 - 1 and t < y1 and b_ > y0 for xb, t, b_ in bl): what.append('a barline')
                return ', '.join(what)
            for op in ops:
                if op[0] == 'group':
                    _, circles, cy, r, cap, side, _, _ = op
                    for cx, lab, _ in circles:
                        w = on(cx - r + 0.8, cx + r - 0.8, cy - r + 0.8, cy + r - 0.8, barline=True)
                        if w: out.append((pg + 1, 'badge', lab, w))
                    if cap:
                        tw = text_w(cap, 'Sans', 5.6) + 5
                        x0, x1 = circles[0][0] - r, circles[-1][0] + r
                        sh = side[1] if isinstance(side, tuple) else 0
                        sd = side[0] if isinstance(side, tuple) else side
                        bx, ys = ((x1 + 1.5 + sh, (cy - 2.5, cy + 2.5)) if sd == 'right' else
                                  (x0 - 1.5 - tw, (cy - 2.5, cy + 2.5)) if sd == 'left' else
                                  ((x0 + x1) / 2 - tw / 2, (cy - r - 7.5, cy - r - 2.5)))
                        w = on(bx + 2, bx + tw - 2, *ys)
                        if w: out.append((pg + 1, 'caption', circles[0][1], w))
                elif op[0] == 'why':
                    _, x, cy, text, _ = op
                    w = on(x + 3, x + text_w(text, 'Sans-Oblique', 5.8) + 3.5, cy - 2.5, cy + 2.5)
                    if w: out.append((pg + 1, 'why tag', text[:24], w))
                elif op[0] == 'count':
                    _, x, y, lab, strong, _ = op
                    if any(x0 - 3 <= x <= x1 + 3 and y - 5.6 < y1 - 1.5 and y > y0 + 1.5 for x0, x1, y0, y1 in hide):
                        continue
                    hw = text_w(lab, 'Sans-Bold' if strong else 'Sans', 6.4 if strong else 5.6) / 2
                    w = on(x - hw, x + hw, y - (5.6 if strong else 4.8), y - 0.3)
                    if w and w != 'an extender line': out.append((pg + 1, 'count', lab, w))
        return out

    def draw(self, src, dst, legend):
        rd = PdfReader(src)
        wr = PdfWriter()
        for i, page in enumerate(rd.pages):
            ops = self.marks.get(i, [])
            if ops or i == 0:
                w, h = float(page.mediabox.width), float(page.mediabox.height)
                buf = io.BytesIO()
                c = rlcanvas.Canvas(buf, pagesize=(w, h))
                if i == 0:
                    c.setFont('Sans-Oblique', 6.5); c.setFillColor(colors.HexColor('#666666'))
                    c.drawRightString(w - 30, h - 16, legend)
                hide = self.hide.get(i, [])
                for op in sorted(ops, key=lambda op: op[0] != 'rect'):
                    if op[0] == 'count' and any(x0 - 3 <= op[1] <= x1 + 3 and op[2] - 5.6 < y1 - 1.5 and op[2] > y0 + 1.5 for x0, x1, y0, y1 in hide):
                        continue
                    getattr(self, '_' + op[0])(c, *op[1:])
                c.save()
                buf.seek(0)
                page.merge_page(PdfReader(buf).pages[0])
            wr.add_page(page)
        with open(dst, 'wb') as f:
            wr.write(f)

    def _group(self, c, circles, cy, r, cap, side, capcol, H):
        for m, (cx, lab, col) in enumerate(circles):
            self._badge(c, cx, cy, r, lab, None, col, H)
        if cap:
            x0 = circles[0][0] - r; x1 = circles[-1][0] + r
            self._caption(c, x0, x1, cy, r, cap, side, capcol, H)

    def _caption(self, c, x0, x1, cy, r, cap, side, color, H):
        y = H - cy
        col = colors.HexColor(color)
        tw = text_w(cap, 'Sans', 5.6)
        sh = 0
        if isinstance(side, tuple): side, sh = side          # to the right, stepped past a dynamic
        if side == 'right': bx, by = x1 + 1.5 + sh, y - 4
        elif side == 'left': bx, by = x0 - 1.5 - (tw + 5), y - 4
        else: bx, by = (x0 + x1) / 2 - (tw + 5) / 2, y + r + 1
        c.saveState()
        c.setFillColor(colors.white); c.setFillAlpha(0.8)
        c.roundRect(bx, by, tw + 5, 8, 2.5, stroke=0, fill=1)
        c.setFillAlpha(1); c.setFillColor(col)
        c.setFont('Sans', 5.6)
        c.drawString(bx + 2.5, by + 2, cap)
        c.restoreState()

    def _badge(self, c, cx, cy, r, label, cap, color, H, side='right'):
        y = H - cy
        col = colors.HexColor(color)
        c.saveState()
        c.setFillColor(col); c.setFillAlpha(0.22)
        c.setStrokeColor(col); c.setStrokeAlpha(0.85); c.setLineWidth(0.9)
        c.circle(cx, y, r, stroke=1, fill=1)
        c.setFillAlpha(1); c.setFillColor(colors.HexColor('#1a1a1a'))
        fs = 6.6 if len(label) <= 2 else 5.6 if len(label) == 3 else 4.8
        c.setFont('Sans-Bold', fs)
        c.drawCentredString(cx, y - fs * 0.36, label)
        if cap:
            tw = text_w(cap, 'Sans', 5.6)
            if side == 'right': bx, by = cx + r + 1.5, y - 4
            elif side == 'left': bx, by = cx - r - 1.5 - (tw + 5), y - 4
            else: bx, by = cx - (tw + 5) / 2, y + r + 1
            c.setFillColor(colors.white); c.setFillAlpha(0.8)
            c.roundRect(bx, by, tw + 5, 8, 2.5, stroke=0, fill=1)
            c.setFillAlpha(1); c.setFillColor(col)
            c.setFont('Sans', 5.6)
            c.drawString(bx + 2.5, by + 2, cap)
        c.restoreState()

    def _split(self, c, x, top, bot, label, H, dx=0, dy=0):
        c.saveState()
        c.setStrokeColor(colors.HexColor(COL['all'])); c.setStrokeAlpha(0.55); c.setLineWidth(1.1)
        c.setDash(3, 2.5)
        c.line(x, H - top, x, H - bot)
        c.setFillColor(colors.HexColor(COL['all'])); c.setFont('Sans-Bold', 6.5)
        c.drawString(x + 2 + dx, H - top + 12 - dy, label)
        c.restoreState()

    def _why(self, c, x, cy, text, H):
        c.saveState()
        tw = text_w(text, 'Sans-Oblique', 5.8)
        y = H - cy
        c.setFillColor(colors.HexColor('#fff1b8')); c.setFillAlpha(0.9)
        c.roundRect(x, y - 4.2, tw + 7, 8.4, 2.5, stroke=0, fill=1)
        c.setFillAlpha(1); c.setFillColor(colors.HexColor('#5a4500')); c.setFont('Sans-Oblique', 5.8)
        c.drawString(x + 3.5, y - 2, text)
        c.restoreState()

    def shade(self, bars, parts, dashed):
        """a translucent box over these bars on these parts' staves, one box per system and run of adjacent staves"""
        ks = sorted(PART_K[p] for p in parts)
        blocks = []
        for k in ks:
            if blocks and blocks[-1][-1] == k - 1: blocks[-1].append(k)
            else: blocks.append([k])
        bysys = {}
        for n in bars:
            b = self.r.bars[n - 1]
            bysys.setdefault((b['page'], b['sys']), []).append(b)
        for (pi, si), bs in bysys.items():
            pm = self.r.pms[pi]
            sy = pm.systems[si]
            for blk in blocks:
                top, bot = sy[blk[0]], sy[blk[-1]]
                sp = top['sp']
                # from the first sung note to the last, not over rests that lead in or trail off
                first = [it for k in blk for it in bs[0]['staves'][k]['items'] if it['kind'] == 'chord']
                last = [it for k in blk for it in bs[-1]['staves'][k]['items'] if it['kind'] == 'chord']
                x0 = bs[0]['xa'] + 1
                lead = [it for k in blk for it in bs[0]['staves'][k]['items']]
                if first and (bs[0]['first_in_system'] or min(lead, key=lambda it: it['x'])['kind'] == 'rest'):
                    x0 = min(it['x'] for it in first) - 5
                x1 = bs[-1]['xb'] - 1
                tail = [it for k in blk for it in bs[-1]['staves'][k]['items']]
                if last and max(tail, key=lambda it: it['x'])['kind'] == 'rest':
                    x1 = max(it['xr'] for it in last) + 7
                self.marks.setdefault(pi, []).append(('rect', x0, top['top'] - 1.3 * sp, x1, bot['bot'] + 1.3 * sp, dashed, pm.H))

    def beat_lines(self, bar, parts):
        """dashed beat lines through a tricky bar, on the staves of the parts it is tricky for: like bar lines,
        just before the first note on each beat (between notes where no note starts on it)"""
        b = self.r.bars[bar - 1]
        pm = self.r.pms[b['page']]
        sy = pm.systems[b['sys']]
        known = sorted({(it['on'], it['x']) for sb in b['staves'] for it in sb['items'] if 'on' in it})
        if not known: return
        barlen = self.barlen
        pts = [(it_on, x) for it_on, x in known]
        firsts = {}
        for on, x in pts: firsts[on] = min(x, firsts.get(on, x))
        xs = sorted(firsts.items())
        end = (barlen, b['xb'])
        beat = getattr(self, 'meter', (1, False))[0]
        for t in (beat * k for k in range(1, int(barlen / beat) + (barlen % beat > 0))):
            if t in firsts:
                x = firsts[t] - 2.2
            else:
                before = [q for q in xs if q[0] < t] or [(0, b['xa'])]
                after = [q for q in xs if q[0] > t] or [end]
                (t0, x0), (t1, x1) = before[-1], after[0]
                x = x0 + (x1 - x0) * float((t - t0) / (t1 - t0)) - 1
            for p in parts:
                s = sy[PART_K[p]]
                self.marks.setdefault(b['page'], []).append(('beat', x, s['top'] - 0.4 * s['sp'], s['bot'] + 0.4 * s['sp'], pm.H))

    def counts(self, bar, parts, sub):
        """the count to speak, written over each affected staff: '1 & 2 &' (sub=2) or '1 e & a 2 e & a' (sub=4),
        each syllable over the moment it names"""
        b = self.r.bars[bar - 1]
        pm = self.r.pms[b['page']]
        sy = pm.systems[b['sys']]
        names = {2: ['&'], 4: ['e', '&', 'a']}[sub]
        for i, p in enumerate(sorted(parts, key=PART_K.get)):
            k = PART_K[p]
            s = sy[k]
            own = {}
            for it in b['staves'][k]['items']:
                if 'on' in it: own[it['on']] = min(it['x'], own.get(it['on'], it['x']))
            every = {}
            for sb in b['staves']:
                for it in sb['items']:
                    if 'on' in it: every[it['on']] = min(it['x'], every.get(it['on'], it['x']))
            pts = sorted({**every, **own}.items())
            first_x = min(own.values()) if own else b['xa'] + 4
            if not pts: continue
            def xat(t):
                if t in own: return own[t]
                if t in every: return every[t]
                before = [q for q in pts if q[0] < t] or [(0, first_x)]
                after = [q for q in pts if q[0] > t] or [(self.barlen, b['xb'] - 4)]
                (t0, x0), (t1, x1) = before[-1], after[0]
                return x0 + (x1 - x0) * float((t - t0) / (t1 - t0))
            # 'e' and 'a' only in beats where this part has a note on one: a beat of 8ths reads '2 &'
            starts = {e_on for e_on in own}
            labs = []
            bt, compound = getattr(self, 'meter', (1, False))
            if compound:
                # dotted-quarter beats, '1 & a'; with 16ths, 'ta' between, only in beats that have a note on one
                for j in range(int(self.barlen / bt)):
                    b0 = bt * j
                    labs.append((b0, str(j + 1), True))
                    busy = sub == 4 and any(b0 + F(m, 4) in starts for m in (1, 3, 5))
                    for m, nm in enumerate(['ta', '&', 'ta', 'a', 'ta'], 1):
                        if nm == 'ta' and not busy: continue
                        labs.append((b0 + F(m, 4), nm, False))
                beats_ = []
            else:
                beats_ = range(int(self.barlen))
            for beat in beats_:
                labs.append((F(beat), str(beat + 1), True))
                busy = sub == 4 and any(F(beat) + F(m, 4) in starts for m in (1, 3))
                for m, nm in enumerate(names, 1):
                    if sub == 4 and nm != '&' and not busy: continue
                    labs.append((F(beat) + F(m, sub), nm, False))
            # above the staff, and above any note that climbs over it
            heads = [h.y for it in b['staves'][k]['items'] if it['kind'] == 'chord' for h in it['heads']]
            y = min([s['top'] - 1.15 * s['sp']] + [hy - 1.6 * s['sp'] for hy in heads])
            self.count_y = getattr(self, 'count_y', {})
            self.count_y[(bar, k)] = y
            # a syllable that would land on printed words (the words of the staff above, where the engraving leaves no
            # row between them and this staff) is left out; an extender line may run behind one. 58 of 198 syllables
            # sat on words in an SATB with 3.5 pt between a staff's words and the next staff (2026-11-28)
            for t, lab, strong in labs:
                xc = xat(t) + 2.2
                w = text_w(lab, 'Sans-Bold' if strong else 'Sans', 6.4 if strong else 5.6)
                h_ = 6.4 if strong else 5.6
                if any(c['x1'] > xc - w / 2 and c['x0'] < xc + w / 2 and c['top'] < y
                       and c['bottom'] - 0.2 * (c['bottom'] - c['top']) > y - h_ for c in pm.text):
                    self.left_out = getattr(self, 'left_out', [])
                    self.left_out.append((bar, p, lab))
                    continue
                self.marks.setdefault(b['page'], []).append(('count', xc, y, lab, strong, pm.H))

    def _count(self, c, x, y, lab, strong, H, page=None):
        c.saveState()
        font = 'Sans-Bold' if strong else 'Sans'
        size = 6.4 if strong else 5.6
        w = text_w(lab, font, size)
        c.setFillColor(colors.white); c.setFillAlpha(0.75)
        c.rect(x - w / 2 - 0.6, H - y - 1.6, w + 1.2, size + 0.6, stroke=0, fill=1)
        c.setFillAlpha(1); c.setFillColor(colors.HexColor('#C0392B'))
        c.setFont(font, size)
        c.drawCentredString(x, H - y, lab)
        c.restoreState()

    def _beat(self, c, x, top, bot, H):
        c.saveState()
        c.setStrokeColor(colors.HexColor('#C0392B')); c.setStrokeAlpha(0.85); c.setLineWidth(0.9)
        c.setDash(2.4, 1.8)
        c.line(x, H - top, x, H - bot)
        c.restoreState()

    def _rect(self, c, x0, y0, x1, y1, dashed, H):
        col = colors.HexColor(UNI)
        c.saveState()
        c.setFillColor(col); c.setStrokeColor(col)
        if dashed:
            c.setFillAlpha(0.07); c.setStrokeAlpha(0.9); c.setLineWidth(1.0); c.setDash(4, 2.5)
        else:
            c.setFillAlpha(0.2); c.setStrokeAlpha(0.6); c.setLineWidth(0.6)
        c.roundRect(x0, H - y1, x1 - x0, y1 - y0, 3, stroke=1, fill=1)
        c.restoreState()

    def _flag(self, c, x, y, text, H):
        c.saveState()
        tw = text_w(text, 'Sans-Oblique', 6.5)
        c.setFillColor(colors.HexColor('#fff4c2')); c.setFillAlpha(0.85)
        c.roundRect(x - 2, H - y - 3, tw + 6, 10, 2.5, stroke=0, fill=1)
        c.setFillAlpha(1); c.setFillColor(colors.HexColor('#5a4500')); c.setFont('Sans-Oblique', 6.5)
        c.drawString(x + 1, H - y, text)
        c.restoreState()


def annotate(pdf, pages, plan, steps, dst, mode='drill', score=None, nstaves=6, plan_obj=None):
    rd = dex.Reader(pdf, pages, nstaves=nstaves).read().voices()
    st = Stamper(rd)
    st.letter_bars = {sec['a'] for sec in plan if sec['letter'] != 'Intro'}
    for sec in plan:
        if sec['kind'] == 'repeat':
            m = re.match(r"Same notes as (\S+) \(m\d+\)(, a (?:half|whole) step (?:higher|lower))?", sec['notes'][0])
            if m:
                sec['items'][-1]['near_cap'] = f"= {m.group(1)}" + (' in a new key' if m.group(2) else '') + ' · all S'
        if sec['kind'] == 'near':
            blocks = [it for it in sec['items'] if it['kind'] == 'block']
            first, final = blocks[0]['items'][0]['label'], blocks[-1]['items'][-1]['label']
            last = sec['items'][-1]
            last['near_cap'] = (f"after {first}–{final}" if first != final else f"after {first}") + \
                (f" (m{blocks[0]['bar']})" if len(blocks) == 1 else '') + ": all S from here"
    # unison passages: a solid box over the parts singing the very same notes, dashed over parts doubling at the octave
    for n0, n1, uni, octv in unison.passages(score):
        if len(uni) < 2 and n1 == n0: continue          # a lone bar of octave doubling is not worth a box
        bars = list(range(n0, n1 + 1))
        if len(uni) >= 2:
            st.shade(bars, uni, dashed=False)
            if octv: st.shade(bars, octv, dashed=True)
        else:
            st.shade(bars, uni + octv, dashed=True)
    # beat lines through the bars flagged as rhythmically tricky, whether the plan drills them or slows them down
    st.barlen = 4
    if score is not None:
        from . import analyze as _an
        lens = _an.bar_lengths(score)
    flagged = getattr(plan_obj, 'flagged', {})
    for n, ps in sorted(flagged.items()):
        if score is not None: st.barlen, st.meter = lens[n], score.meter(n)
        st.beat_lines(n, sorted(ps, key=lambda p: PART_K[p]))
    # the count to speak over the same staves: 1 e & a where the passage has 16ths, else 1 &,
    # decided per part over each run of flagged bars so one passage reads one way
    if score is not None:
        sub_of = {}
        for p in PART_K:
            bars = sorted(n for n, ps in flagged.items() if p in ps)
            runs_ = []
            for n in bars:
                if runs_ and runs_[-1][-1] == n - 1: runs_[-1].append(n)
                else: runs_.append([n])
            for run in runs_:
                # 16th-level if any note of this part starts or ends off the 8th grid in the run
                fine = any(e['midi'] is not None and (e['on'].denominator == 4 or (e['on'] + e['dur']).denominator == 4)
                           for n in run for e in score.bars[p].get(n, []))
                for n in run:
                    sub_of[(n, p)] = 4 if fine else 2
        # a rhythm shared by counted parts on adjacent staves is counted once, over the top one; the beat lines run
        # through them all. Five rows of counts in a tight system sat on the words of the staves above (2026-11-28)
        rhythm = lambda n, p: tuple((e['on'], e['dur'], e['midi'] is None) for e in score.bars[p].get(n, []))
        for n in sorted({n for n, _ in sub_of}):
            ps = sorted((p for p in PART_K if (n, p) in sub_of), key=PART_K.get)
            groups = []
            for p in ps:
                g = groups[-1] if groups else None
                if (g and PART_K[p] == PART_K[g[-1]] + 1 and rhythm(n, p) == rhythm(n, g[0])
                        and sub_of[(n, p)] == sub_of[(n, g[0])]):
                    g.append(p)
                else:
                    groups.append([p])
            st.barlen, st.meter = lens[n], score.meter(n)
            for g in groups:
                st.counts(n, [g[0]], sub_of[(n, g[0])])
    st.whys = {}
    for sec in plan:
        for blk in sec['items']:
            if blk['kind'] == 'block' and blk.get('why') and blk['items']:
                # on the highest staff the block touches, where there is most room above
                k0 = min(PART_K[p] for jt in blk['items'] for p in jt['parts'])
                st.whys[(blk['items'][0]['bar'], k0)] = ('why: ' + blk['why'], 'why: ' + blk['why_short'], blk['to'])
    for it in steps:
        cap = it.get('near_cap') or planmod.caption(it)
        if it['kind'] == 'rhythm' and len(it['parts']) == len(analyze.PARTS):
            # the whole choir speaks the rhythm: one badge for everyone, first thing in the letter
            st.badge(it['bar'], 0, it['label'], cap, COL['all'], lift=9.6, dx=24)
            continue
        if it['kind'] == 'all':
            st.badge(it['bar'], 0, it['label'], cap, COL['all'], lift=9.6, dx=24)
            continue
        if it['kind'] == 'say':
            st.short = getattr(st, 'short', {})
            st.short[(it['bar'], PART_K[it['parts'][0]], it['label'])] = 'say'
            st.badge(it['bar'], PART_K[it['parts'][0]], it['label'], cap, COL[it['parts'][0]], on=it['on'])
            continue
        for p in it['parts']:
            bar, on = it.get('at', {}).get(p, (it['bar'], 0))
            st.badge(bar, PART_K[p], it['label'], cap, COL[p] if len(it['parts']) < len(analyze.PARTS) else COL['all'], on=on)
        if it.get('split'):
            pass
        # rhythm spots inside a part's steps: a small marker at that bar
        for t, c in it.get('sub', []):
            if t.startswith('Rhythm') and c:
                for p in it['parts']:
                    st.badge(int(re.search(r'\bm(\d+)', t).group(1)), PART_K[p], 'Rh', '', COL[p])
    for sec in plan:
        its = [it for it in sec['items'] if it.get('split')]
        if not its: continue
        main = max({it['split'] for it in its if it.get('split_pu') is None} or {its[0]['split']},
                   key=lambda c: sum(len(it['parts']) for it in its if it['split'] == c and it.get('split_pu') is None))
        own = [it for it in its if it['split'] != main or it.get('split_pu') is not None]
        if not own:
            st.split_line(main, f"{sec['letter']} 2nd half")
            continue
        # the parts' second halves start in different places: a line through each part's own staff
        rest = [p for it in its if it not in own for p in it['parts']]
        if rest: st.split_line(main, f"{sec['letter']} 2nd half", parts=rest)
        for it in own:
            st.split_line(it['split'], f"{sec['letter']} 2nd half" if not rest else f"{'+'.join(planmod.ABBR[p] for p in it['parts'])} 2nd half",
                          parts=it['parts'], pu=it.get('split_pu'))
    st.layout()
    lo = getattr(st, 'left_out', [])
    if lo:
        by = {}
        for n, p, lab in lo: by.setdefault((n, p), []).append(lab)
        print('count syllables left out (on printed words):',
              '; '.join(f"m{n} {p}: {' '.join(ls)}" for (n, p), ls in sorted(by.items(), key=lambda kv: (kv[0][0], PART_K[kv[0][1]]))))
    col_ = st.collisions()
    print('marks on printed words, lines, dynamics or barlines:', 'none' if not col_ else len(col_))
    for pg, kind, lab, what in col_:
        print(f'  page {pg}: {kind} {lab} on {what}')
    st.draw(pdf, dst, 'A1, A2 … = teaching order within each letter.   P = play (listen)   S = play and sing   '
            + ('Rh m24 = slow rhythm work on bar 24' if mode == 'drill' else '↓ = down tempo'))
