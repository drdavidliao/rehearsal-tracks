"""Two (or three) parts printed on one staff: one stem where they move together, a stem each where the print gives them one (for engrave.py).

A staff of the config with "merge": [[part, staff, voice], ...] (top part first) gets its voices made here: voice 0 has the chords and the
top part, voice 1 the lower part wherever it stands apart. Parts stand apart where their rhythm differs, and where split.json (stems.py:
the scan shows stems both ways) or the config's "split" / "joined" says so. Words come from the top part; a word the lower part holds
longer has `hold`, that part's last note. A slur or tie that runs from a stem of its own into a shared one (or out of it) stays in the
lower voice, which gets a `ghost` there: a note that isn't printed and only carries the curve's end. The parts themselves stay as they were: check.py compares the engraving with them."""
import copy


def same(a, b):
    return a.pos == b.pos and a.dur == b.dur and a.type == b.type and a.dots == b.dots and a.rest == b.rest and bool(a.grace) == bool(b.grace) and [t[0] for t in a.tuplet] == [t[0] for t in b.tuplet]


def chord(es):
    """one event for notes struck together: each pitch once, marks and slurs once"""
    e = copy.copy(es[0]); ps = {}
    for x in es:
        for p in x.pitches:
            k = (p['step'], p['octave'], p['alter']); q = ps.get(k)
            if q: q.update(tie=q['tie'] or p['tie'], acc=q['acc'] or p['acc'], paren=q['paren'] or p['paren'])
            else: ps[k] = dict(p)
    e.pitches = sorted(ps.values(), key=lambda p: p['octave'] * 7 + 'cdefgab'.index(p['step']))
    if len(e.pitches) > 1:                                                        # a tie curves away from the other part's note
        for i, p in enumerate(e.pitches):
            if p['tie'] and not p['tie_side'] and i in (0, len(e.pitches) - 1): p['tie_side'] = 'above' if i else 'below'
    e.arts = []; e.slurs = []; e.gliss = []
    for x in es:
        e.arts += [a for a in x.arts if a not in e.arts]; e.gliss += [g for g in x.gliss if g not in e.gliss]
    return e


def groups(evs):
    """the events of a bar in lots that can't be taken apart: a beam, a tuplet, a run of grace notes with its note"""
    out, cur, beam, tup = [], [], False, 0
    for e in evs:
        cur.append(e); beam = e.beam in ('begin', 'continue') or (beam and e.beam not in ('end',) and e.rest)
        tup += sum(t[0] == 'start' for t in e.tuplet) - sum(t[0] == 'stop' for t in e.tuplet)
        if not beam and tup <= 0 and not e.grace: out.append(cur); cur = []
    return out + ([cur] if cur else [])


def merge(song, st, split):
    """fills st['voices'] with made voices kept beside the top part's own; st['src'] keeps the parts"""
    src = [tuple(v) for v in st['merge']]; st['src'] = src; B = [song.bars_of(v) for v in src]; nb = len(song.lengths); vs = [[[] for _ in range(nb)] for _ in src]; made = {}      # made: id(raw) -> (voice, event)
    joined = set(song.c.get('joined', []))
    for mi in range(nb):
        rows = [b[mi] for b in B]; name = song.numbers[mi]
        if len([r for r in rows if any(not e.rest for e in r)]) and any(all(e.rest for e in r) for r in rows) and not f"{st['id']}|{name}" in song.c.get('both_rest', []):      # one part silent all bar: only the others are printed
            rows = [r if any(not e.rest for e in r) else [] for r in rows]
        at = {}
        for k, r in enumerate(rows):
            for g in groups(r): at.setdefault(g[0].pos, []).append((k, g))
        taken = set()
        for p in sorted(at):
            for k, g in at[p]:
                if id(g[0]) in taken: continue
                mates = [(k, g)]
                for j, h in at[p]:
                    if j > k and len(h) == len(g) and all(same(a, b) for a, b in zip(g, h)) and id(h[0]) not in taken: mates.append((j, h))
                apart = any(f"{st['id']}|{name}|{e.pos}" in split for e in g) and not any(f"{st['id']}|{name}|{e.pos}" in joined for e in g) and (not all(e.rest for e in g) or f"{st['id']}|{name}|{g[0].pos}" in song.c.get('split', []))      # two rests printed for two voices: only where the config says so
                lots = [[m] for m in mates] if apart else [mates]
                for lot in lots:
                    for n in range(len(g)):
                        es = [h[n] for _, h in lot]; e = chord(es) if not es[0].rest else copy.copy(es[0]); e.parts = [j for j, _ in lot]; e.raw = es
                        if e.rest: e.hidden = all(x.hidden for x in es)
                        vs[lot[0][0]][mi].append(e)
                        for x in es: made[id(x)] = (lot[0][0], e)
                    for _, h in lot: taken.add(id(h[0]))
    def ghost(e, low):
        """the unprinted note for raw note e in voice `low`"""
        g = next((x for x in vs[low][e.bar] if getattr(x, 'ghost', None) is e), None)
        if g is None: g = copy.copy(e); g.ghost = e; g.pitches = [dict(p, tie=False, acc=None, paren=False) for p in e.pitches]; g.arts, g.slurs, g.tuplet, g.gliss, g.lyrics, g.beam, g.beams, g.arp, g.trem = [], [], [], [], {}, None, [], False, 0; vs[low][e.bar].append(g)
        return g
    # slurs, ties and held words, part by part
    n = 0; seen = {}
    for j, b in enumerate(B):
        row = [e for bar in b for e in bar]; op = {}
        for i, e in enumerate(row):
            for t in sorted(e.slurs, key=lambda s: s[0] != 'stop'):
                if t[0] == 'start': op.setdefault(t[1], []).append((e, t))
                elif t[0] == 'stop' and op.get(t[1]):
                    a, u = op[t[1]].pop(0); x, y = made.get(id(a)), made.get(id(e))
                    if x is None or y is None: continue
                    key = (id(x[1]), id(y[1]), u[3] if str(t[1]).startswith('c') else None)      # a second curve the print draws on the other side ("slurs") is its own
                    if key in seen: continue
                    n += 1; seen[key] = n; num = f'm{n}'; low = max(x[0], y[0])
                    if x[0] != y[0]: x, y = ((low, ghost(a, low)), y) if x[0] != low else (x, (low, ghost(e, low))); u = (*u[:3], 'below')
                    x[1].slurs.append(('start', num, u[2], u[3])); y[1].slurs.append(('stop', num, None, None))
        for a, e in zip(row, row[1:]):
            x, y = made.get(id(a)), made.get(id(e)); t = [p for p in a.pitches if p['tie']]
            if not t or x is None or y is None or x[0] == y[0]: continue
            low = max(x[0], y[0])
            if x[0] == low: ghost(e, low); continue
            g = ghost(a, low)
            for p in t:
                for q in g.pitches:
                    if (q['step'], q['octave']) == (p['step'], p['octave']): q.update(tie=True, tie_side='below')
                if not any((p['step'], p['octave']) == (q['step'], q['octave']) and q['tie'] for r in x[1].raw if r is not a for q in r.pitches):
                    for q in x[1].pitches:
                        if (q['step'], q['octave']) == (p['step'], p['octave']): q['tie'] = False
        for i, e in enumerate(row):
            if e.lyrics and not e.rest and id(e) in made:
                z = i
                while z + 1 < len(row) and not row[z + 1].rest and not row[z + 1].lyrics and not row[z + 1].grace and (row[z + 1].bar, row[z + 1].pos) in ((row[z].bar, row[z].end), (row[z].bar + 1, 0)): z += 1
                top = next((made[id(x)][1] for x in B[0][e.bar] if x.pos == e.pos and not x.grace and id(x) in made), None); m = made[id(e)][1]
                for tgt in {id(x): x for x in (top, m) if x is not None and x.lyrics}.values():
                    if {t[0] for t in tgt.lyrics.values()} & {t[0] for t in e.lyrics.values()}:
                        if getattr(tgt, 'hold', None) is None or (row[z].bar, row[z].pos) > (tgt.hold.bar, tgt.hold.pos): tgt.hold = row[z]
                        if any(t[2] for t in e.lyrics.values()): tgt.lyrics = {k: (t[0], t[1], True) for k, t in tgt.lyrics.items()}
    pid, s, v = src[0]; st['voices'] = []
    for k, bars in enumerate(vs):
        if k and not any(bars): continue
        for b in bars: b.sort(key=lambda e: (e.pos, not e.grace))
        key = (s, f"{v}+{st['id']}.{k}"); song.parts[pid]['voices'][key] = bars; st['voices'].append([pid, s, key[1]])


def print_order(song, st):
    """every note of the parts as (part, bar, pos, dur, pitch): what must be on the staff (check.py)"""
    return [(v[0], e.bar, e.pos, e.dur, p) for v in st['src'] for b in song.bars_of(v) for e in b if not e.grace for p in e.pitches]
