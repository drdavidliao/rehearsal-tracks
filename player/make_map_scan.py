#!/usr/bin/env python3
"""The player's map for a song whose score is a scan: bars and heads read from the pixels through scanproof, times from the
tempo marks and hand-measured anchors (see README.md here).

    python3 player/make_map_scan.py "song folder" --score scan.pdf --xml open.musicxml --systems systems.json
        --proofs proofA proofB ... --stems "T1=...wav" "T2=...wav" "Bar=...wav" "B=...wav" "Solo=...wav" "I=...mp3"
        --part-stems "Solo=Solo" "Tenor 1=T1" "Tenor 2=T2" "Baritone=Bar" "Bass=B"
        --staff "Tenor 1=TT" "Tenor 2=TT" "Baritone=BB" "Bass=BB" "Solo=S,S2,S3" --anchor 0=1.05 --anchor 9=19.05 --swing 0.62 --swing-above 140 --tempo 156

--stems names each stem by any key, I being the instrumental one (leave it out for none). --part-stems says which stem sings
each MusicXML part, top to bottom as in the score; the map's voices follow that order, and two parts on one stem are one
voice, named for both.

Repeats, endings, D.S. and D.C. (al Coda, al Fine) are followed as make_map.play_order reads them from the MusicXML: the
notes are timed on a copy of it in the sung order, each bar is laid out from the scan by its printed number and listed in
the map every time it's sung, and the notes of a bar's later passes are timed too, their ids ending in ' (one per pass).
--anchor counts bars from 0 in that order; --pin and a --guide name a bar by its printed number, with ' for a later pass
("57'.1=96.3").

--swing F puts an offbeat eighth at F of the beat (0.62, 0.667 for triplet swing) at any tempo; --swing-above BPM keeps
it to bars at that tempo or faster, for a song that swings only its fast sections. With --warp the voices' attacks are
fitted where they're swung.

systems.json: for each system image a scanproof project names, {"file": "s01a.png", "page": 0, "sys": 0, "y0": 0}: its PDF page counted
from 0, its index on the page, and the row of the page image it was cut from. A project of whole-page images gives
{"file": "p-1.png", "page": 0, "y0": 0} per page, with no "sys": each bar's system is the one the proof's bar table gives. Without a vector PDF there is no dark copy: the app's
page filter does Dark.
"""
import argparse, atexit, json, os, shutil, sys, tempfile
from fractions import Fraction as F
import numpy as np
import pdfplumber
from PIL import Image
from scipy.signal import oaconvolve
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import make_map as mm
from scanproof.project import Project, STEPS
from scanproof import compare, expected, geom


def runs(order):
    """the order as runs of consecutive bars"""
    out = [[order[0]]]
    for i in order[1:]:
        if i == out[-1][-1] + 1: out[-1].append(i)
        else: out.append([i])
    return out


def head_shape(sp, kind):
    """a notehead's picture (ink 1, paper 0) at this staff space: an ellipse leaning up to the right, open for half and
    whole notes, with a margin of paper at its left and right"""
    h, w = int(round(sp * 0.6)), int(round(sp * 1.0))
    yy, xx = np.mgrid[-h:h + 1, -w:w + 1] / sp
    t = np.radians(20); u = xx * np.cos(t) - yy * np.sin(t); v = xx * np.sin(t) + yy * np.cos(t)
    e = (u / 0.66) ** 2 + (v / 0.44) ** 2 <= 1
    if kind != 'filled': e &= (u / 0.52) ** 2 + (v / 0.2) ** 2 > 1
    return e.astype(float)


def seek_heads(grey, st, evs, pins, lo, hi, least=0.3):
    """Where the heads stand that the reader passed over. evs: one staff's events in a bar, in order, each with its heads'
    staff steps and kind; pins: {event index: [(from x, to x), ...]}: columns that count in an event's favour (the
    place the reader gave it; close to another staff's note of the same onset) without binding it, since the reader can take
    a time signature's digits for heads. All stand between lo and hi, in order and at least a head apart. Each event scores how well a head's picture fits the page (correlation, -1 to 1) at its own steps;
    the places whose scores add up best win. Returns {event index: (x, fit)} for the events whose
    fit is at least `least`; under that the page shows no such head there"""
    sp = st['space']; lo, hi = int(lo), int(hi)
    if hi - lo < sp or not evs: return {}
    xs = np.arange(lo, hi); R, fits = [], {}
    steps = [h['step'] for e in evs for h in e['heads']]
    ys = [geom.y_of_step(st, x, k) for x in (lo, hi) for k in (min(steps), max(steps))]
    y0 = max(0, int(min(ys) - 3 * sp)); x0 = max(0, int(lo - 2 * sp))
    ink = (grey[y0:int(max(ys) + 3 * sp), x0:int(hi + 2 * sp)] < 140).astype(float)
    for kind in {e['kind'] for e in evs}:
        T = head_shape(sp, kind); one = np.ones_like(T); T0 = T - T.mean()
        corr = lambda t: oaconvolve(ink, t[::-1, ::-1], mode='same'); box = corr(one); var = np.maximum(box - box ** 2 / T.size, 1e-9)      # ink is 0 or 1
        fits[kind] = np.where(box > 0.5, corr(T0) / np.sqrt(var * (T0 ** 2).sum()), 0)
    for i, e in enumerate(evs):
        tot = np.zeros(len(xs))
        for head in e['heads']:
            y = np.array([geom.y_of_step(st, x, head['step']) for x in xs]) - y0
            at_y = lambda dy: fits[e['kind']][np.clip(np.round(y + dy * sp).astype(int), 0, len(ink) - 1), xs - x0]
            tot += np.max([at_y(dy) for dy in (-0.2, 0, 0.2)], axis=0)
        R.append(tot / len(e['heads']))
    gap = int(1.1 * sp); V = []; back = []
    for i, r in enumerate(R):
        v = r.copy()
        for x_, y_ in pins.get(i, []): v[(xs >= x_) & (xs <= y_)] += 0.1
        if i:
            run = np.maximum.accumulate(V[-1]); arg = np.maximum.accumulate(np.where(V[-1] == run, np.arange(len(xs)), 0))
            v[:gap] = -1e6; v[gap:] += run[:-gap]; back.append(np.concatenate([np.zeros(gap, int), arg[:-gap]]))
        V.append(v)
    k = int(np.argmax(V[-1])); out = {}
    if V[-1][k] < -1e5: return {}
    for i in range(len(R) - 1, -1, -1):
        if R[i][k] >= least: out[i] = (float(xs[k]), float(R[i][k]))
        if i: k = int(back[i - 1][k])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder'); ap.add_argument('--score', required=True); ap.add_argument('--xml', required=True)
    ap.add_argument('--systems', required=True); ap.add_argument('--proofs', nargs='+', required=True)
    ap.add_argument('--stems', nargs='+', required=True); ap.add_argument('--part-stems', nargs='+', required=True)
    ap.add_argument('--staff', nargs='+', required=True); ap.add_argument('--anchor', action='append', default=[])
    ap.add_argument('--swing', type=float, default=0.5, help='where an offbeat eighth falls in the beat: 0.5 straight')
    ap.add_argument('--swing-above', type=float, default=0, help='swing only bars at this tempo or faster')
    ap.add_argument('--tempo', type=float, help='the tempo the app shows; with --times, the measured one')
    ap.add_argument('--warp', action='store_true', help="time the bars from the voices' stems, as make_map.py --warp does")
    ap.add_argument('--warp-beat', action='store_true'); ap.add_argument('--guide'); ap.add_argument('--pin', nargs='+', default=[])
    ap.add_argument('--offset', type=float, default=0.0, help='with --warp: roughly where bar 1 starts in the stems')
    ap.add_argument('--times', help='a JSON file of measured times for every bar as sung (make_map.read_times), in place of '
                    '--anchor, --warp and --swing; the sung order is the file\'s')
    ap.add_argument('--out', default='player map.json', help='the map to write, in the song folder')
    ap.add_argument('--incomplete-ok', metavar='USER_WROTE',
                    help="the user's own words allowing a map from a MusicXML that has not passed completeness_check.py")
    a = ap.parse_args()
    at = lambda f: os.path.join(a.folder, f)
    # SKILL.md, "A transcription is the whole page": nothing is built from a transcription that has not passed the check
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import completeness_check
    import map_parts
    if not (completeness_check.stamped(at(a.xml)) or map_parts.derived_ok(at(a.xml))):
        if not a.incomplete_ok:
            sys.exit(f'{a.xml}: no passing completeness_check.py stamp for this file as it is now. Run the check '
                     '(SKILL.md, "A transcription is the whole page"), or pass --incomplete-ok with the user\'s words.')
        print(f'map from an unchecked MusicXML; the user wrote: "{a.incomplete_ok}"')
    stems = dict(s.split('=', 1) for s in a.stems)
    stem_of = dict(s.split('=', 1) for s in a.part_stems)
    staves_of = {k: v.split(',') for k, v in (s.split('=', 1) for s in a.staff)}
    anchors = {int(k): float(v) for k, v in (s.split('=', 1) for s in a.anchor)}
    systems = {os.path.basename(s['file']): s for s in json.load(open(at(a.systems)))}
    with pdfplumber.open(at(a.score)) as p:
        sizes = [(float(pg.width), float(pg.height)) for pg in p.pages]

    # the bars in the order they're sung: with repeats or a jump, the notes are read from a copy in that order
    if a.times:
        order, sung_secs, tbars = mm.read_times(at(a.times), len(mm.xml_numbers(at(a.xml))))
    else:
        if a.tempo is None: sys.exit('--tempo is needed without --times')
        order = mm.play_order(at(a.xml))
    numbers = sorted(n for k in a.proofs for n in Project(at(os.path.join(k, 'proof.json'))).bars())
    written = len(mm.xml_numbers(at(a.xml)))
    assert len(numbers) == written, f'the proofs have {len(numbers)} bars, the MusicXML {written}'
    xml = at(a.xml)
    if order != list(range(written)):
        tmp = tempfile.mkdtemp(); atexit.register(shutil.rmtree, tmp, True)
        xml = os.path.join(tmp, 'sung order.musicxml')
        mm.unroll(at(a.xml), xml, order)
        if a.times: mm.pass_words(xml, tbars)
        print(f'sung order: {len(order)} bars,', ' '.join(f'{numbers[r[0]]}-{numbers[r[-1]]}' if len(r) > 1 else f'{numbers[r[0]]}' for r in runs(order)))
    porder = [numbers[w] for w in order]          # the printed number of each bar sung
    labels, passes = [], {}
    for n in porder:
        labels.append(f"{n}{chr(39) * passes.get(n, 0)}"); passes[n] = passes.get(n, 0) + 1
    xbars, _ = mm.read_xml(xml)
    for b_, m_ in zip(xbars, mm.xml_meters(xml)): b_["meter"] = m_
    # score seconds from the tempo marks, each stretch starting at its anchor
    tempo = next(t for b in xbars for _, t in b['tempos'])
    starts = []
    def piece(i, q):
        cur = starts[i][1]; pos = F(0); out = 0.0
        for at_, tp in xbars[i]['tempos']:
            if at_ >= q: break
            out += float(at_ - pos) * 60 / cur; pos = at_; cur = tp
        return out + float(q - pos) * 60 / cur
    t = 0.0 if a.warp or a.times else None
    for i, b in enumerate(xbars):
        if i in anchors: t = anchors[i]
        starts.append((t, tempo))
        t = t + piece(i, b['quarters'])
        if b['tempos']: tempo = b['tempos'][-1][1]
    total = t
    def at_q(i, q):
        """where an attack written q quarters into bar i is sung, with swing"""
        whole = q.numerator // q.denominator
        if a.swing == 0.5 or q - whole != F(1, 2) or starts[i][1] < a.swing_above: return q
        return whole + F(a.swing).limit_denominator(1000)
    index = {}
    for i, n in enumerate(porder): index.setdefault(n, i)
    def secs(i, q):
        return starts[i][0] + piece(i, q)
    if a.warp:
        # human-sung stems stray from the written tempo: the score's seconds are bent to the voices' attacks (and a pitch
        # guide's times, and pins) by make_map.fit_warp
        plain = secs
        vs_ = [(p_, at(stems[stem_of[p_]])) for p_ in stem_of if p_ in staves_of]
        warp_anchors = mm.fit_warp(xml, xbars, plain, total, vs_, a.offset, a.warp_beat,
                                   at(a.guide) if a.guide else None, a.pin, labels, at_q)
        wx, wy = [x for x, _ in warp_anchors], [y for _, y in warp_anchors]
        def secs(i, q):
            return float(np.interp(plain(i, q), wx, wy))
        total = secs(len(xbars) - 1, xbars[-1]['quarters'])
    if a.times:
        bad = [b.get('num') for b, x in zip(tbars, xbars) if abs(b['q'] - float(x['quarters'])) > 1e-6]
        assert not bad, f'--times: bars of another length than the MusicXML\'s: {bad}'
        def secs(i, q):
            return sung_secs(i, q)
        total = secs(len(xbars) - 1, xbars[-1]['quarters'])
        if a.tempo is None: a.tempo = mm.own_tempo(range(len(xbars)), sung_secs, [b['quarters'] for b in xbars])
    def swung(i, q):
        whole = q.numerator // q.denominator
        return float(whole) + a.swing if q - whole == F(1, 2) and starts[i][1] >= a.swing_above else float(q)
    def note_secs(i, q):
        if a.times: return secs(i, q)
        # a swung offbeat, in the tempo of its bar
        f = swung(i, q)
        whole = int(f)
        return secs(i, F(whole)) + (f - whole) * 60 / starts[i][1]

    # what the pixels say: for each bar, onset -> x and staff/onset -> heads
    bars, sysd, found, lay, grey_of, sought, PAGE = [], {}, {}, {}, {}, [], {}
    for k in a.proofs:
        prj = Project(at(os.path.join(k, 'proof.json')))
        E = expected.events(prj)
        B = prj.bars()
        for n in sorted(B):
            b = B[n]
            fname = os.path.basename(prj.page_paths[b['page'] - 1])
            sy = systems[fname]
            w, h = Image.open(prj.page_paths[b['page'] - 1]).size
            pw, ph = sizes[sy['page']]
            sx = pw / w
            # the page images fill the page: rows on the page image scale the same way as columns
            def P(x, y, sx=sx, y0=sy['y0']): return x * sx, (y + y0) * sx
            known, read = {}, []
            for name in prj.names:
                evs = E.get((name, n), []); own = {}
                st = prj.staff(b, name)
                hh, M, st = compare.read_bar(prj, b, name, evs)
                cols = compare.columns(hh, st['space']) if hh else []
                for ci, ei in compare.align(cols, evs):
                    if ci is None or ei is None: continue
                    x = float(np.mean([c['x'] for c in cols[ci]]))
                    known.setdefault(evs[ei]['onset'], []).append((x, name)); own[ei] = x
                    found[(name, n, evs[ei]['onset'])] = (cols[ci], st, prj.bottom(name), P)
                PAGE[name, n] = P
                for ev in evs:      # a whole note's place, when the reader passed over it
                    found.setdefault((name, n, ev['onset']), (None, st, prj.bottom(name), P))
                read.append((name, st, evs, own))
            # a staff is searched where a note has no head, or where one stands well off the other staves' of its onset
            off = {who for v in known.values() if len(v) > 1 for x, who in v
                   if min(abs(x - t) for t, w in v if w != who) > 1.8 * prj.staff(b, who)['space']}
            for name, st, evs, own in read:
                if len(own) == len(evs) and name not in off: continue
                path = prj.page_paths[b['page'] - 1]      # each project numbers its pages from 1
                if grey_of.get('path') != path: grey_of.update(path=path, im=np.asarray(Image.open(path).convert('L')))
                sp = st['space']
                pins = {i: [(v - 2, v + 2)] for i, v in own.items()}
                for i, e in enumerate(evs):      # another staff's note of this onset stands within a head or so of it
                    for v in [v for v, who in known.get(e['onset'], []) if who != name]: pins.setdefault(i, []).append((v - 1.5 * sp, v + 1.5 * sp)); break
                lo = b['x0'] + (b['start_space'] - 4 if b['first_in_system'] else 1) * sp
                got = seek_heads(grey_of['im'], st, evs, pins, lo, b['x1'] - sp * 0.8)
                for i, (v, fit) in got.items():
                    if i in own and abs(v - own[i]) < 1.3 * sp: continue
                    e = evs[i]; known[e['onset']] = [t for t in known.get(e['onset'], []) if t[1] != name] + [(v, name)]
                    sought.append(f"{name} {n}:{float(e['onset']) + 1:g} ({fit:.2f}{', moved' if i in own else ''})")
                    found[(name, n, e['onset'])] = ([dict(x=v, step=h['step']) for h in e['heads']], st, prj.bottom(name), PAGE[name, n])
            x = xbars[index[n]]
            known = {q: float(np.median([t[0] for t in v])) for q, v in known.items() if q < x['quarters']}
            xa, xb = b['x0'], b['x1']
            x0 = known.get(F(0), xa + (st['space'] * (b['start_space'] if b['first_in_system'] else 2)))
            qs = sorted(q for q in known if q > 0)
            px = [0.0] + [float(q) for q in qs] + [float(x['quarters'])]
            py = [x0] + [known[q] for q in qs] + [xb]
            bl = mm.beat_len(x['meter']); nb = max(1, int(x['quarters'] / bl))
            beat_x = [float(np.interp(float(j * bl), px, py)) for j in range(nb)]
            i = index[n]
            first, last = prj.staff(b, prj.names[0]), prj.staff(b, prj.names[-1])
            mid = (xa + xb) / 2
            top = P(0, geom.y_of_step(first, mid, 8))[1]; bot = P(0, geom.y_of_step(last, mid, 0))[1]
            sn = sy.get('sys', b['system'])   # a whole-page image: the system the proof's bar table gives
            s = sysd.setdefault((sy['page'], sn), dict(page=sy['page'], sys=sn, top=top, bottom=bot))
            s['top'] = min(s['top'], top); s['bottom'] = max(s['bottom'], bot)
            lay[n] = dict(num=n, page=sy['page'], sys=sn, xa=round(P(xa, 0)[0], 2), xb=round(P(xb, 0)[0], 2), letter=x['letter'],
                          beat_x=[round(P(v, 0)[0], 2) for v in beat_x])
    if sought: print(f'{len(sought)} heads the reader passed over, found by their shape (staff bar:quarter (fit)): ' + ' '.join(sought))
    # each bar every time it's sung, so the cursor follows a repeat or a jump; a letter marks only its first time
    seen = set()
    for i, n in enumerate(porder):
        bl = mm.beat_len(xbars[i]['meter']); nb = max(1, int(xbars[i]['quarters'] / bl))
        bars.append(dict(lay[n], letter=None if n in seen else lay[n]['letter'],
                         beat_t=[round(secs(i, j * bl), 4) for j in range(nb)], end_t=round(secs(i, xbars[i]['quarters']), 4)))
        seen.add(n)

    parts = [p for p in stem_of if p in staves_of]
    vnotes, _ = mm.read_voice_notes(xml, parts)
    notes, ids = [], set()
    for name in parts:
        stem = stem_of[name]
        env = mm.fine_envelope(at(stems[stem]))
        for n in vnotes[name]:
            bi, q = n['start']; ei, qe = n['end']
            n['start_t'] = note_secs(bi, q)
            n['end_t'] = note_secs(ei, qe) if qe < xbars[ei]['quarters'] else secs(ei, qe)
        moved = mm.snap_notes(vnotes[name], env)
        lost, guessed = 0, []
        for n in vnotes[name]:
            heads = []
            for hb, hq in n['heads']:
                num = porder[hb]
                hit = next((found[(st, num, hq)] for st in staves_of[name] if (st, num, hq) in found), None)
                if hit is None:
                    lost += 1; continue
                cols, st, bottom, P = hit
                # the staff step of this pitch: letters from its MIDI number, sharps as written in a sharp key
                name12 = 'C C D D E F F G G A A B'.split()[n['midi'] % 12]
                oct_ = n['midi'] // 12 - 1
                s = STEPS.index(name12) + 7 * oct_ - bottom
                c = None
                if cols:
                    c = next((h for h in cols if h['step'] == s), None) or min(cols, key=lambda h: abs(h['step'] - s))
                if c is not None:
                    x_, y_ = c['x'], geom.y_of_step(st, c['x'], s)
                else:
                    bar = next(b for b in bars if b['num'] == num)
                    pg_x = bar['beat_x'][min(int(hq / mm.beat_len(xbars[hb]['meter'])), len(bar['beat_x']) - 1)]
                    x_ = pg_x / P(1, 0)[0]; y_ = geom.y_of_step(st, x_, s)
                    guessed.append(f'{num}:{float(hq) + 1:g}')
                X, Y = P(x_, y_)
                pg = next(b for b in bars if b['num'] == num)['page']
                h = dict(page=pg, x=round(X, 2), y=round(Y, 2))
                # a tied note's heads each get the time they're sung from, so the app can fix one of them
                if len(n['heads']) > 1: h['t'] = round(n['start_t'] if (hb, hq) == n['start'] else note_secs(hb, hq), 4)
                heads.append(h)
            if not heads: continue
            bi, q = n['start']
            nid = f'{stem}.{porder[bi]}.{float(q):g}'
            while nid in ids: nid += "'"
            ids.add(nid)
            notes.append(dict(id=nid, part=stem, bar=porder[bi], beat=round(float(q / mm.beat_len(xbars[bi]['meter'])) + 1, 2), midi=n['midi'],
                              word=n['word'], start=round(n['start_t'], 4), end=round(n['end_t'], 4), heads=heads))
        print(f'{name}: {len(vnotes[name])} notes, {moved} starts snapped to the stem, {lost} heads not found'
              + (f', {len(guessed)} put at their beat, unseen on the page (bar:quarter): ' + ' '.join(guessed) if guessed else ''))
    voices = []
    for part, stem in stem_of.items():
        v = next((v for v in voices if v['key'] == stem), None)
        if v: v['name'] += ' and ' + part
        else: voices.append(dict(key=stem, name=part))
    kept = mm.kept_trims(at('player map.json'))
    for v in voices:
        if v['key'] in kept: v['trim'] = kept[v['key']]
    if kept: print('kept trims from player map.json:', {v['name']: v['trim'] for v in voices if 'trim' in v})
    m = dict(voices=voices, notes=notes, score=a.score, stems=stems, offset=round(secs(0, F(0)), 4), page_height=sizes[0][1], pages=len(sizes),
             tempo=a.tempo, music_end=round(total, 4), systems=list(sysd.values()), bars=bars)
    with open(at(a.out), 'w') as f:
        json.dump(m, f, indent=0)
    print('wrote', a.out + ':', len(bars), 'bars, letters', [b['letter'] for b in bars if b['letter']], 'music ends', m['music_end'])


if __name__ == '__main__':
    main()
