#!/usr/bin/env python3
"""A scanned score engraved again as vectors, from its MusicXML, with every system, staff, bar and note where the scan has it.

    python3 engrave/engrave.py "song/_build/engrave/engrave.json" [--trace] [--pages 2-3]

engrave.json names the MusicXML, the layout.json that measure.py made, and the song's type (sizes, texts, names, boxes). LilyPond
draws; nothing is left to its own choice that the print or the file settles: breaks, staff places, note places, stems (where the
file has them), beams, accidentals (printed ones only), melismas. --trace names each movable object in the PDF, for fit.py, which
compares with the scan and writes fit.json; a normal run reads fit.json if it is there. check.py reads the result back."""
import argparse, copy, json, math, os, re, subprocess, sys
from fractions import Fraction as F
from lxml import etree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import merge as G, musicxml as M                                             # noqa: E402

GLYPHS = dict(brace=0xE000, bracketTop=0xE003, bracketBottom=0xE004, **{f'tuplet{i}': 0xE880 + i for i in range(10)}, noteheadDoubleWhole=0xE0A0, noteheadWhole=0xE0A2, noteheadHalf=0xE0A3, noteheadBlack=0xE0A4, noteheadXHalf=0xE0A8, noteheadXBlack=0xE0A9, accidentalFlat=0xE260, accidentalNatural=0xE261,
              accidentalSharp=0xE262, accidentalDoubleSharp=0xE263, accidentalDoubleFlat=0xE264, accidentalParensLeft=0xE26A, accidentalParensRight=0xE26B, gClef=0xE050, gClef8vb=0xE052, fClef=0xE062,
              timeSigCommon=0xE08A, timeSigCutCommon=0xE08B, restDoubleWhole=0xE4E2, restWhole=0xE4E3, restHalf=0xE4E4, restQuarter=0xE4E5, rest8th=0xE4E6, rest16th=0xE4E7, rest32nd=0xE4E8,
              flag8thUp=0xE240, flag8thDown=0xE241, flag16thUp=0xE242, flag16thDown=0xE243, flag32ndUp=0xE244, flag32ndDown=0xE245, augmentationDot=0xE1E7, articAccentAbove=0xE4A0, articAccentBelow=0xE4A1,
              articStaccatoAbove=0xE4A2, articStaccatoBelow=0xE4A3, articTenutoAbove=0xE4A4, articTenutoBelow=0xE4A5, articMarcatoAbove=0xE4AC, articMarcatoBelow=0xE4AD, fermataAbove=0xE4C0, fermataBelow=0xE4C1,
              breathMarkComma=0xE4CE, dynamicPiano=0xE520, dynamicMezzo=0xE521, dynamicForte=0xE522, dynamicRinforzando=0xE523, dynamicSforzando=0xE524, dynamicZ=0xE525, dynamicPPP=0xE52A, dynamicPP=0xE52B,
              dynamicMP=0xE52C, dynamicMF=0xE52D, dynamicFF=0xE52F, dynamicFFF=0xE530, dynamicFortePiano=0xE534, dynamicSforzando1=0xE536, dynamicSforzandoPiano=0xE537, dynamicSforzato=0xE539, dynamicSforzatoFF=0xE53B,
              keyboardPedalPed=0xE650, keyboardPedalUp=0xE655, segno=0xE047, coda=0xE048, metNoteQuarterUp=0xECA5, textBlackNoteShortStem=0xE1F1, textCont8thBeamShortStem=0xE1F7, textTupletBracketStartShortStem=0xE1FE, textTuplet3ShortStem=0xE1FF, textTupletBracketEndShortStem=0xE200, textBlackNoteFrac8thShortStem=0xE1F3, metNoteHalfUp=0xECA3, metNote8thUp=0xECA7, metAugmentationDot=0xECB7,
              **{f'timeSig{i}': 0xE080 + i for i in range(10)})
DYN = {'p', 'pp', 'ppp', 'mp', 'mf', 'f', 'ff', 'fff', 'fp', 'sf', 'sfz', 'sffz', 'sfp'}
ALT = {-2: 'eses', -1: 'es', 0: '', 1: 'is', 2: 'isis'}
DEFAULT = dict(page=[612, 792], space=None, serif='Times', lyric_size=10.8, lyric_base=None, words_size=8.2, barnum_size=9.4, dyn_scale=1.0, dyn_gap=1.6, hang=True, hairpin=0.6666, staff_line=0.091, bar_line=0.1, stem=0.091,
               clef_x=0.75, clef_key=0.9, clef_time=0.4, key_time=0.4, bar_key=0.8, bar_time=0.35, key_end=0.3, time_end=0.0, brace_w=1.5, brace_pad=0.1, bracket_w=0.5, bracket_pad=0.5, thin_line=0.12, extender_line=0.1, ledger_line=0.16, ledger_x=0.35, tuplet_size=0, key_step=1.0, hyphen_period=10, hyphen_line=0, hyphen_length=0.6, lyric_bold=False, chord=dict(size=10, y=6.5, up='', small=.8, rise=.35, acc=.62, acc_rise=.3, track=0, paren=1), extender_restart=0, hide_empty=True, voice_dynamics='up', extra={}, texts=[], names={}, skip_words=[], below=[], move={}, show={}, show_bar_numbers=True)


def q(s): return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
def frac(x): return f'{x.numerator}/{x.denominator}' if x.denominator != 1 else str(x.numerator)
def skip(n, ch='s'): return f'{ch}1*{frac(n / 4)}'


class Song:
    def __init__(self, cfg_path, splitting=True):
        self.splitting = splitting
        self.dir = os.path.dirname(os.path.abspath(cfg_path)); c = json.load(open(cfg_path)); self.c = {**DEFAULT, **c}; self.c['chord'] = {**DEFAULT['chord'], **c.get('chord', {})}
        P = lambda k: os.path.join(self.dir, self.c[k])
        self.root = etree.parse(P('musicxml')).getroot(); self.layout = json.load(open(P('layout')))
        self.parts = {p.get('id'): M.parse(p) for p in self.root.findall('part')}
        ref = next(iter(self.parts.values())); self.lengths, self.numbers = ref['lengths'], ref['numbers']
        if len(self.lengths) > 1 and self.lengths[0] < self.lengths[1]:                 # an upbeat bar's rest in a staff that is shown: an ordinary one, as long as the upbeat
            for p in self.parts.values():
                for e in (e for b in p['voices'].values() for e in b[0]):
                    if e.mrest and not e.hidden and (t := {F(3): ('half', 1), F(2): ('half', 0), F(1): ('quarter', 0), F(1, 2): ('eighth', 0)}.get(e.dur)): e.mrest = False; e.type, e.dots = t
        for key, fix in self.c.get('print_has', {}).items(): self.correct(key, fix)
        for pid, s, v, w, *bars in self.c.get('swap', []):                              # [part, staff, voice, voice, bar, ...]: bars where the file has the print's upper voice as the lower one
            vs = self.parts[pid]['voices']
            for b in map(self.numbers.index, map(str, bars)): vs[(s, v)][b], vs[(s, w)][b] = vs[(s, w)][b], vs[(s, v)][b]
        for a in self.c.get('add_notes', []):                                           # a note the print has and the file hasn't: {part, staff, voice, bar, pos, dur (quarters), type, dots, pitches: [[step, alter, octave], ...]}
            i = self.numbers.index(str(a['bar'])); b = self.parts[a['part']]['voices'][(a['staff'], a['voice'])][i]; e = M.Ev(bar=i, pos=F(str(a['pos'])), dur=F(str(a['dur'])), rest=False, mrest=False, hidden=False, grace=None, type=a['type'], dots=a.get('dots', 0),
                pitches=[dict(step=x, alter=y, octave=z, tie_side=None, tie=False, acc=None, paren=False, head=None) for x, y, z in a['pitches']], stem=a.get('stem'), beam=None, beams=[], tmod=None, cue=False, slurs=[], arts=[], lyrics={}, tuplet=[], gliss=[], trem=0, arp=False, staff=a['staff'], voice=a['voice'])
            b[:] = [x for x in b if not (x.rest and x.hidden and x.pos < e.end and x.end > e.pos)]
            b.append(e); b.sort(key=lambda e: e.pos)
        for d in self.c.get('to_second', []):                                           # notes of a chord that the print gives a stem of their own, for longer or shorter: {part, staff, voice, low (the voice they go to), bar, pos, notes: ["e5", ...], dur (quarters), type, dots}
            i = self.numbers.index(str(d['bar'])); vs = self.parts[d['part']]['voices']; up = vs[(d['staff'], d['voice'])]; lo = vs[(d['staff'], d['low'])]; pos = F(str(d['pos']))
            e = next(e for e in up[i] if e.pos == pos and not e.grace); mine = lambda p: f"{p['step']}{p['octave']}" in d['notes']; n = copy.copy(e); n.pitches = [p for p in e.pitches if mine(p)]; e.pitches = [p for p in e.pitches if not mine(p)]
            if len(n.pitches) != len(d['notes']): raise SystemExit(f"to_second: {d} is not in the file")
            n.voice = d['low']; n.dur = F(str(d['dur'])); n.type = d['type']; n.dots = d.get('dots', 0); n.beam, n.beams, n.arts, n.slurs, n.tuplet, n.lyrics, n.stem = None, [], [], [], [], {}, None
            lo[i] = sorted([x for x in lo[i] if not (x.hidden and x.pos < n.end and x.end > n.pos)] + [n], key=lambda x: x.pos)
            for j in (i, i - 1):                                                        # tied from the chord before: the curve's beginning goes along, on a note that isn't printed
                a = next((x for x in up[j] if not x.grace and not x.rest and x.pos + x.dur + sum(self.lengths[j:i]) == pos), None)
                if a is None: continue
                t = [p for p in a.pitches if p['tie'] and (p['step'], p['octave']) in {(q['step'], q['octave']) for q in n.pitches}]
                if t:
                    g = copy.copy(a); g.ghost = a; g.voice = d['low']; g.pitches = [dict(p, acc=None, paren=False) for p in t]; g.arts, g.slurs, g.tuplet, g.gliss, g.lyrics, g.beam, g.beams, g.arp, g.trem = [], [], [], [], {}, None, [], False, 0
                    for p in t: p['tie'] = False
                    lo[j] = sorted([x for x in lo[j] if not (x.hidden and x.pos < g.end and x.end > g.pos)] + [g], key=lambda x: x.pos)
                break
        for key, (b, p) in self.c.get('slur_from', {}).items():                         # a slur the print begins earlier than the file: "part|staff|voice|bar|pos" -> [bar, pos]
            pid, sn, v, bar, pos = key.split('|'); bs = self.parts[pid]['voices'][(sn, v)]; at = lambda b, p: next(e for e in bs[self.numbers.index(str(b))] if e.pos == F(str(p)) and not e.grace)
            e, to = at(bar, pos), at(b, p); go = [x for x in e.slurs if x[0] == 'start']; e.slurs = [x for x in e.slurs if x[0] != 'start']; to.slurs = to.slurs + go
        for key, side in self.c.get('slur_side', {}).items():                           # the print curves it the other way: "part|staff|voice|bar|pos" -> "above" or "below"
            if key.count('|') < 4: continue                                             # "staff|bar|pos": looked up where the slur is drawn
            pid, sn, v, bar, pos = key.split('|'); e = next(e for e in self.parts[pid]['voices'][(sn, v)][self.numbers.index(bar)] if e.pos == F(pos) and not e.grace); e.slurs = [(x[0], x[1], x[2], side) if x[0] == 'start' else x for x in e.slurs]
        for n, d in enumerate(self.c.get('slurs', [])):                                 # a slur the print has and the file hasn't: {part, staff, voice, from: [bar, pos], to: [bar, pos], side, grace: true when it starts on the grace note there}
            bs = self.parts[d['part']]['voices'][(d.get('staff', '1'), d.get('voice', '1'))]
            for t, (b, p) in (('start', d['from']), ('stop', d['to'])): next(e for e in bs[self.numbers.index(str(b))] if e.pos == F(str(p)) and bool(e.grace) == bool(t == 'start' and d.get('grace'))).slurs.append((t, f'c{n}', None, d.get('side') if t == 'start' else None))
        for key in self.c.get('rest_gone', []):                                         # a rest the file has and the print hasn't: "part|staff|voice|bar|pos"
            pid, sn, v, bar, pos = key.split('|'); next(e for e in self.parts[pid]['voices'][(sn, v)][self.numbers.index(bar)] if e.pos == F(pos) and e.rest).hidden = True
        for key, arts in self.c.get('arts', {}).items():                                # the marks of one part's note as the print has them: "part|staff|voice|bar|pos" -> ["accent", ...]
            pid, sn, v, bar, pos = key.split('|'); next(e for e in self.parts[pid]['voices'][(sn, v)][self.numbers.index(bar)] if e.pos == F(pos) and not e.grace).arts = list(arts)
        for key, text in self.c.get('lyrics', {}).items():                              # a syllable as the print has it, in every part that sings it: "bar|position|verse" -> text; with "|part" for one part alone
            if text is None or isinstance(text, list):                                  # with "|part": null takes a syllable away, [text, 'single' | 'begin' | 'middle' | 'end', held on] puts one where the file has none
                bar, pos, n, pid = key.split('|'); e = next(e for b in self.parts[pid]['voices'].values() for e in b[self.numbers.index(bar)] if e.pos == F(pos) and not e.grace); e.lyrics = {k: v for k, v in e.lyrics.items() if k != n}
                if text: e.lyrics[n] = (text[0], text[1], len(text) > 2 and text[2])
                continue
            bar, pos, n, *only = key.split('|'); hit = [e for pid, p in self.parts.items() if not only or pid == only[0] for b in p['voices'].values() for e in b[self.numbers.index(bar)] if e.pos == F(pos) and n in e.lyrics]
            if not hit: raise SystemExit(f'lyrics: {key} is not in the file')
            for e in hit: e.lyrics[n] = (text, *e.lyrics[n][1:])
        if self.c.get('extend_held'):                                                   # the print draws a line after every word held over a second note; the file marks only some
            for p in self.parts.values():
                for bars in p['voices'].values():
                    ev = [e for b in bars for e in b if not e.grace]
                    for e, nx in zip(ev, ev[1:]):
                        if e.lyrics and not nx.rest and not nx.lyrics and nx.pitches and self.joins(e, nx): e.lyrics = {k: (t[0], t[1], t[2] or t[1] in ('single', 'end')) for k, t in e.lyrics.items()}
        for o in self.c.get('octaves', []):                                             # 8va: {"part", "staff", "from": [bar, pos], "to": [bar, pos] (the last notes), "by": 1 or -1, "text"}; printed an octave off, so drawn and measured there
            a, z = ((self.numbers.index(b), F(str(p))) for b, p in (o['from'], o['to']))
            for (stn, _), bars in self.parts[o['part']]['voices'].items():
                for b in bars if stn == o['staff'] else ():
                    for e in b:
                        if a <= (e.bar, e.pos) <= z:
                            for p in e.pitches: p['octave'] -= o['by']; p['ott'] = o['by']
        for d in self.c.get('add', []):                                                 # words the print has and the file hasn't: {part, bar, pos, staff, text, style, weight, place ('under': below a voice's staff)}
            self.parts[d['part']]['dirs'].append((self.numbers.index(d['bar']), F(str(d.get('pos', 0))), d.get('staff', '1'), d.get('place', 'above'), 'words', (d['text'], d.get('style'), d.get('weight'))))
        for n, sty in self.c.get('barlines', {}).items():                              # a barline the print has and the file hasn't, at the end of the bar
            for p in self.parts.values(): p['ends'].setdefault(self.numbers.index(n), []).append(dict(loc='right', style=sty, repeat=None, ending=None, fermata=False))
        self.start = [sum(self.lengths[:k], F(0)) for k in range(len(self.lengths) + 1)]
        self.index = {n: i for i, n in enumerate(self.numbers)}
        STRAIGHT[0] = self.c.get('straight_apostrophes', False); fp = os.path.join(self.dir, 'fit.json'); self.fit = json.load(open(fp)) if os.path.exists(fp) else {}; self.fit.update(self.c.get('fit_by_hand', {})) if self.fit else None; fp = os.path.join(self.dir, 'stems.json'); self.stems = json.load(open(fp)) if os.path.exists(fp) else {}
        fp = os.path.join(self.dir, 'beam_at.json'); self.beams_at = json.load(open(fp)) if os.path.exists(fp) else {}; self.beams_at.update(self.c.get('beam_at', {}))
        self.ss = self.c['space'] or sorted(s['space'] for p in self.layout['pages'] for s in p['systems'])[0]
        xs = [s['x0'] for p in self.layout['pages'] for s in p['systems']]; self.margin = min(xs); self.loose = max(xs[1:] or xs) - min(xs[1:] or xs) > .4      # .loose: every system gets its own X-offset
        self.staves = self.c.get('staves') or self.default_staves(); fp = os.path.join(self.dir, 'split.json'); split = set(json.load(open(fp)) if os.path.exists(fp) else []) | set(self.c.get('split', []))
        for st in self.staves:
            if st.get('merge'): G.merge(self, st, split if self.splitting else set())
        self.systems = []
        for p in self.layout['pages']:
            for s in p['systems']:
                bars = [self.index[str(b['num'])] for b in s['bars']]
                self.systems.append(dict(s, page=p['page'], first=bars[0], last=bars[-1]))
        for k, s in enumerate(self.systems): s['show'] = self.shown(k, s)
        self.seconds = {}                                                          # two voices a second apart, the upper one's head on the right: LilyPond would put it left
        for s in self.systems:
            for b in s['bars']:
                for m, sid, up, lo, dx in b.get('sec', []):
                    if dx > 0: self.seconds[(sid, up, self.index[str(b['num'])], F(m))] = 1; self.seconds[(sid, lo, self.index[str(b['num'])], F(m))] = 0
        self.share_out(); self.words_once(); self.beam_print()

    def joins(self, a, b):
        """b follows a without a gap (a voice that is away for some bars has one)"""
        return sum(self.lengths[a.bar:b.bar], F(0)) + b.pos <= a.end

    def correct(self, key, fix):
        """where the print and the file differ, the print is engraved: "part|staff|voice|bar|position|pitch" -> what the note has instead"""
        pid, st, v, bar, pos, name = key.split('|'); hit = [p for e in self.parts[pid]['voices'][(st, v)][self.numbers.index(bar)] if e.pos == F(pos) for p in e.pitches if p['step'] + str(p['octave']) == name]
        if fix.get('add') and not hit:                                                  # a note the print's chord has and the file's hasn't: {"add": true, "alter": -1}
            e = next(e for e in self.parts[pid]['voices'][(st, v)][self.numbers.index(bar)] if e.pos == F(pos) and not e.grace and not e.rest); e.pitches = sorted(e.pitches + [dict(step=name[0], alter=fix.get('alter', 0), octave=int(name[1:]), tie_side=None, tie=False, acc=fix.get('acc'), paren=False, head=None)], key=note_height); return
        if len(hit) != 1: raise SystemExit(f'print_has: {key} is not in the file')
        if fix.get('gone'): next(e for e in self.parts[pid]['voices'][(st, v)][self.numbers.index(bar)] if e.pos == F(pos) and hit[0] in e.pitches).pitches.remove(hit[0])      # a note of a chord that the print hasn't
        hit[0].update(fix)

    def default_staves(self):
        out = []
        for pid, p in self.parts.items():
            sts = sorted({st for st, _ in p['voices']} | {st for _, _, k, st, _ in p['attrs'] if k == 'clef'})
            for st in sts:
                out.append(dict(id=pid + (st if len(sts) > 1 else ''), group='piano' if len(sts) > 1 else 'choir', voices=[[pid, st, v] for s, v in sorted(p['voices']) if s == st]))
        return out

    def share_out(self):
        """a part that is on one staff here and another there (two tenors on one staff, then on two) sounds on each only where that staff is
        shown; 'bars' keeps a staff to some bars of its own accord"""
        for st in self.staves:
            st['on'] = None
            if not any(not e.rest for s in self.systems if st['id'] not in s['show'] for v in st['voices'] for mi in range(s['first'], s['last'] + 1) for e in self.bars_of(v)[mi]): continue
            on = {mi for s in self.systems if st['id'] in s['show'] for mi in range(s['first'], s['last'] + 1)}; st['on'] = on
            for i, v in enumerate(st['voices']):
                vs = self.parts[v[0]]['voices']; key = (v[1], f"{v[2]}@{st['id']}"); vs[key] = [b if mi in on else [] for mi, b in enumerate(vs[(v[1], v[2])])]; st['voices'][i] = [v[0], v[1], key[1]]

    def words_once(self):
        """words that the print sets once for two staves (staff key "words_of": the staff that has them) or for two voices of a staff
        ("words_once"), and one rest for two voices that rest together ("one_rest"). The same bar, place and syllable, else it stays.
        Staff key "words_placed": the file says which words belong to the line over the staff (placement="above"); all others are its own and stay"""
        for st in self.staves:                                                          # "words_from": [[staff, first bar, last bar], ...]: words of a staff below, set under this one while it rests
            for n, (low, a, z, *till) in enumerate(st.get('words_from', [])):           # a fourth entry: in the last bar only the words before that place
                till = F(str(till[0])) if till else F(99); a, z = self.index[str(a)], self.index[str(z)]; low = next(s for s in self.staves if s['id'] == low)
                for v in low['voices']:
                    bars = self.bars_of(v)
                    if not any(e.lyrics for b in bars[a:z + 1] for e in b): continue
                    key = (st['voices'][0][1], f"guest{n}.{st['id']}"); self.parts[st['voices'][0][0]]['voices'][key] = [[copy.copy(e) for e in b] if a <= i <= z else [] for i, b in enumerate(bars)]; st.setdefault('guests', []).append([st['voices'][0][0], *key])
                    here = lambda e: e.bar < z or e.pos < till
                    own = {(e.bar, e.pos) for u in st['voices'] if u[1:] != list(key) for b in self.bars_of(u) for e in b if e.lyrics}
                    for b in self.parts[st['voices'][0][0]]['voices'][key]:
                        for e in b:
                            if not here(e) or (e.bar, e.pos) in own: e.lyrics = {}       # the staff sings the same word itself
                    for b in bars[a:z + 1]:
                        for e in b:
                            if e.lyrics and here(e):
                                low = e.raw[-1].lyrics if len(getattr(e, 'parts', [])) > 1 else {}; low = {k: t for k, t in low.items() if getattr(e.raw[-1], 'words_at', None) != 'above' and t[0] not in [x[0] for x in e.lyrics.values()]}; e.lyrics = dict(low); e.shared = not low      # a chord of both voices: the lower one's own word stays
                    break
        for st in self.staves:                                                          # "words_above": [[voice index, first bar, last bar], ...]: words of one voice of the staff, set above it
            for n, (k, a, z, *till) in enumerate(st.get('words_above', [])):                 # a fourth entry: in the last bar only what stands before that place
                a, z = self.index[str(a)], self.index[str(z)]; till = F(str(till[0])) if till else F(99); here = lambda e: e.bar < z or e.pos < till; bars = self.bars_of(st['voices'][k]); key = (st['voices'][k][1], f"above{n}.{st['id']}"); new = [[copy.copy(e) for e in b if here(e)] if a <= i <= z else [] for i, b in enumerate(bars)]
                for b in new:
                    for e in b: e.lyrics = {'above': t for t in e.lyrics.values()}
                for e in [e for b in new for e in b if e.lyrics][:-1]: e.hold = None       # how long the lower voice holds the same word says nothing here; only the last word may run on past these bars
                for b in bars[a:z + 1]:
                    for e in b:
                        if e.lyrics and here(e):                                                  # a chord of both voices: the lower one's word stays below
                            low = e.raw[-1].lyrics if len(getattr(e, 'parts', [])) > 1 else {}; e.lyrics = dict(low); e.shared = not low
                self.parts[st['voices'][k][0]]['voices'][key] = new; st.setdefault('guests', []).append([st['voices'][k][0], *key])
        has = lambda v: {(e.bar, e.pos, t[0]) for b in self.bars_of(v) for e in b for t in e.lyrics.values()}; keep = set(self.c.get('keep_words', []))
        for st in self.staves:
            up = [has(v) for s in self.staves if s['id'] == st.get('words_of') for v in s['voices']]
            for k, v in enumerate(st['voices']):
                seen = set().union(*up, *([has(u) for u in st['voices'][:k]] if self.c.get('words_once') else []))
                for b in self.bars_of(v):
                    for e in b:
                        d = [n for n, t in e.lyrics.items() if (e.bar, e.pos, t[0]) in seen and not {x := f"{st['id']}|{self.numbers[e.bar]}", f"{x}|v{k}", f"{x}|@{frac(e.pos)}"} & keep and not (st.get('words_placed') and getattr(e, 'words_at', None) != 'above')]
                        for n in d: del e.lyrics[n]; e.shared = True
                if k and self.c.get('one_rest'):
                    r = {(e.bar, e.pos, e.dur) for u in st['voices'][:k] for b in self.bars_of(u) for e in b if e.rest and not e.hidden}
                    for b in self.bars_of(v):
                        for e in b:
                            if e.rest and (e.bar, e.pos, e.dur) in r: e.hidden = True
        for key, groups in self.c.get('beams', {}).items():                       # the print's beams: "part|staff|voice|bar" -> [[first place, last place], ...]
            pid, s, v, bar = key.split('|'); evs = self.parts[pid]['voices'][(s, v)][self.numbers.index(bar)]
            for a, z in groups:
                g = [e for e in evs if F(a) <= e.pos <= F(z) and not e.rest and not e.grace]
                for i, e in enumerate(g): e.beam = 'begin' if not i else 'end' if i == len(g) - 1 else 'continue'; e.beams = [e.beam]

    def boxed(self, mi): return self.c.get('barnum_box_only') and any(d[4] == 'mark' and (d[0], d[1]) == (mi, 0) for p in self.parts.values() for d in p['dirs'])      # a line whose number stands only in its box

    def unseen(self, st, mi): return not mi and len(self.lengths) > 1 and self.lengths[0] < self.lengths[1] and st['id'] not in self.systems[0]['show']      # a rest in an upbeat bar whose staff isn't shown: LilyPond has no R there

    def beam_print(self):
        """beams.json (stems.py): where the print beams two notes that the file parts, or parts two that it beams"""
        fp = os.path.join(self.dir, 'beams.json'); ch = json.load(open(fp)) if os.path.exists(fp) and self.splitting else {}; ch.update(self.c.get('beam_links', {}))
        for st in self.staves:
            for k, v in enumerate(st['voices']):
                for mi, b in enumerate(self.bars_of(v)):
                    evs = [e for e in b if not e.grace and not getattr(e, 'ghost', None)]; key = lambda e: f"{st['id']}|{k}|{self.numbers[mi]}|{frac(e.pos)}"
                    if not any(key(e) in ch for e in evs): continue
                    on = []
                    for i, e in enumerate(evs):                                              # a rest inside a beam passes it on
                        n = next((x for x in evs[i + 1:] if not x.rest), None); on.append(False if n is None else (on[-1] if on else False) if e.rest else ch.get(key(e), e.beam in ('begin', 'continue') and n.beam in ('continue', 'end')))
                    for i, e in enumerate(evs):
                        l, r = i > 0 and on[i - 1], on[i]
                        if e.rest and not e.beam: continue
                        e.beam = 'continue' if l and r else 'begin' if r else 'end' if l else None; e.beams = ([e.beam] + e.beams[1:]) if e.beam else []

    def in_small(self, sid, mi, pos, key='small'):
        """is this place in a passage of small notes (or, small_words, words): [[staves], from bar, to bar], or "bar|pos" for a place inside one (to: no longer small there)"""
        def at(x, last): b, _, p = str(x).partition('|'); i = self.numbers.index(b); return (i, F(p)) if p else (i + last, F(0))
        return any(sid in s and at(a, 0) <= (mi, pos) < at(z, 1) for s, a, z in self.c.get(key, []))

    def bars_of(self, v): return self.parts[v[0]]['voices'][(v[1], v[2])]

    def clef_at(self, v, mi, pos):
        c = [a[4] for a in self.parts[v[0]]['attrs'] if a[2] == 'clef' and a[3] == v[1] and (a[0], a[1]) <= (mi, pos)]; return c[-1] if c else None

    def shown(self, k, s):
        """the staves on this system: the ones the config names, else every staff with something to play or sing, the piano always"""
        if str(k) in self.c['show']: ids = self.c['show'][str(k)]
        else:
            ids = [t['id'] for t in self.staves]
            if len(ids) != len(s['staves']):
                ids = [t['id'] for t in self.staves if t['group'] == 'piano' or any(not e.rest for v in t['voices'] for mi in range(s['first'], s['last'] + 1) for e in self.bars_of(v)[mi])]
        if len(ids) != len(s['staves']): raise SystemExit(f"system {k} (bar {self.numbers[s['first']]}): the page has {len(s['staves'])} staves, the file gives {ids}: name them in \"show\"")
        return ids


# ---- one voice ------------------------------------------------------------------------------------------------------
def pitch_ly(p):
    o = p['octave'] + p.get('ott', 0); s = p['step'] + ALT[p['alter']] + ("'" * (o - 3) if o >= 3 else ',' * (3 - o))
    return s + (('?' if p['paren'] else '!') if p['acc'] else '')


def tie(p): return {'over': '^~', 'under': '_~', 'above': '^~', 'below': '_~'}.get(p['tie_side'], '~') if p['tie'] else ''


def dur_ly(e): return str(M.TYPES[e.type]) + '.' * e.dots


def note_height(p): return p['octave'] * 7 + 'cdefgab'.index(p['step'])


def span(e):
    """half spaces from a chord's bottom head to its top: LilyPond counts a stem's length from the head farthest from its end"""
    h = [p['octave'] * 7 + 'cdefgab'.index(p['step']) for p in e.pitches]; return max(h) - min(h)


def merged_dots(e):
    """the notes of a dotted chord that print no dot of their own: on a line, with a note in the space above and one in the space below"""
    if not e.dots or e.clef is None: return set()
    h = {p['octave'] * 7 + 'cdefgab'.index(p['step']) - M.MIDLINE[e.clef]: k for k, p in enumerate(e.pitches)}
    return {k for y, k in h.items() if y % 2 == 0 and y - 1 in h and y + 1 in h}


ARTS = {'staccato': '-.', 'accent': '->', 'tenuto': '--', 'strong-accent': '-^', 'fermata': '\\fermata', 'staccatissimo': '-!', 'detached-legato': '-_'}


def chain_end(bars, e):
    """the last note of the tie that e starts: a slur takes in the whole tied note"""
    row = [x for b in bars for x in b if not x.grace]; i = next((k for k, x in enumerate(row) if x is e), None)
    while i is not None and i + 1 < len(row) and any(p['tie'] for p in row[i].pitches) and not row[i + 1].rest and {(p['step'], p['octave']) for p in row[i + 1].pitches} & {(p['step'], p['octave']) for p in row[i].pitches if p['tie']}: i += 1; e = row[i]
    return e


def pair_slurs(bars):
    """the slurs of a voice as (start event, stop event, dashed, placement), matched by number; one left open is dropped and reported"""
    op, out, lost = {}, [], []
    for b in bars:
        for e in b:
            for t, n, lt, pl in sorted(e.slurs, key=lambda s: s[0] != 'stop'):
                if t == 'start': op.setdefault(n, []).append((e, lt, pl))
                elif t == 'stop':
                    if op.get(n): a, l, p = op[n].pop(0); out.append((a, e if a.grace else chain_end(bars, e), l == 'dashed', p))
                    else: lost.append(e)
    return out, lost + [x[0] for v in op.values() for x in v]


def slur_at_tips(song, st, k, a, b, up):
    """in a bar with two voices a slur goes on its voice's own side; with both stems on that side it runs from stem end to stem end"""
    m = [song.stems.get(f"{st['id']}|{k}|{song.numbers[x.bar]}|{frac(x.pos)}") for x in (a, b)]; want = 'up' if up else 'down'
    if a.beam or b.beam or not all(m) or any(x[0] != want for x in m): return ''
    return f"\\once \\override Slur.positions = #'({m[0][2]:.2f} . {m[1][2]:.2f})"


def number_at(song, s):
    """the bars of a system whose number is printed at their beginning"""
    if not song.c['show_bar_numbers']: return []
    if song.c.get('barnum_every'): return [mi for mi in range(s['first'], s['last'] + 1) if not song.boxed(mi)]
    return [s['first']] if s['first'] and not song.boxed(s['first']) else []


def number_x(song, s, mi):
    if mi == s['first'] or not song.c.get('barnum_every'): return s['x0'] + song.c.get('barnum_dx', 0)
    return next(b for b in s['bars'] if song.index[str(b['num'])] == mi)['xa'] - .25 * song.c['barnum_size'] * len(song.numbers[mi])


def breath_above(song, st, k, e):
    """another voice of the staff, higher up, breathes at the same moment: one comma serves both"""
    return any('breath-mark' in x.arts and x.end == e.end for j in range(k) for x in song.bars_of(st['voices'][j])[e.bar])


def voice_ly(song, st, k, warn):
    """the k-th voice of a staff; in a bar where another voice of the staff has something printed, upper stems up, lower down"""
    v = st['voices'][k]; bars = song.bars_of(v); out = []; N = len(st['voices'])
    slurs, lost = pair_slurs(bars); warn += [f"{st['id']} bar {song.numbers[e.bar]}: slur without its other end" for e in lost]
    opens, closes = {}, {}
    for i, (a, b, d, pl) in enumerate(slurs): opens.setdefault(id(a), []).append((i % 90 + 1, d, pl)); closes.setdefault(id(b), []).append(i % 90 + 1)
    for mi, evs in enumerate(bars):
        L = song.lengths[mi]; seen = [j for j in range(N) if any(not e.hidden and not getattr(e, 'ghost', None) for e in song.bars_of(st['voices'][j])[mi])]; two = len(seen) > 1 and k in seen
        toks, pos, stem, i = [], F(0), None, 0; whole = two; side = '\\voiceOne' if two and seen.index(k) % 2 == 0 else '\\voiceTwo'; now = two
        near = lambda e: whole and any(not o.hidden and not getattr(o, 'ghost', None) and (o.pos < e.end and o.end > e.pos or o.pos == e.pos) for j in seen if j != k for o in song.bars_of(st['voices'][j])[mi])      # on a merged staff: is another voice there at this moment
        little = song.in_small(st['id'], mi, F(0)); toks.append(f"\\set fontSize = #{song.c.get('small_size', -2.5)}" if little else '\\unset fontSize' if mi and song.c.get('small') else '')      # notes of small size
        if N > 1: toks.append(('\\voiceOne' if seen.index(k) % 2 == 0 else '\\voiceTwo') if two else '\\oneVoice')
        toks.append('\\stemNeutral' if not two else '')
        grace = []; meas = [song.stems.get(f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}") if not e.grace else None for e in evs]
        for n, (e, m) in enumerate(zip(evs, meas)):
            other = [(song.stems.get(f"{st['id']}|{j}|{song.numbers[mi]}|{frac(x.pos)}"), x) for j in seen if j != k for x in song.bars_of(st['voices'][j])[mi] if x.pos == e.pos and not x.rest and not x.grace and x.pitches and not getattr(x, 'ghost', None)] if two and not e.rest and not e.grace else []
            one = f"{st['id']}|{song.numbers[mi]}|{frac(e.pos)}" in song.c.get('one_stem', [])
            if one and other and (m or any(o for o, _ in other)):                         # two voices that the print puts on one stem: the upper voice's as measured, for both
                song.seconds[(st['id'], k, mi, e.pos)] = 0; top = m if k == min(seen) and m else next((o for o, _ in other if o), m); mid = M.MIDLINE[song.clef_at(v, mi, e.pos)]; h = (max if top[0] == 'up' else min)(note_height(p) - mid for p in e.pitches) / 2
                m = meas[n] = [top[0], abs(top[2] - h), top[2], None]
            elif any((o and m and o[0] == m[0]) or {(p['step'], p['octave']) for p in x.pitches} & {(p['step'], p['octave']) for p in e.pitches} for o, x in other) or any((x.type, x.dots) != (e.type, e.dots) for _, x in other):      # two notes at once have a stem each way, also on one head
                w = 'up' if seen.index(k) % 2 == 0 else 'down'; m = meas[n] = m if m and m[0] == w else None; e.stem = w
            if m: e.stem = m[0]
            hand = song.c.get('stem_side', {}).get(f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}")
            if hand: e.stem = hand; meas[n] = None
        for a, e in enumerate(evs):                                                  # one beam, one direction: the longest agreement of its stems
            if e.beam == 'begin':
                z = next((b for b in range(a + 1, len(evs)) if evs[b].beam == 'end'), a); g = [evs[b] for b in range(a, z + 1) if not evs[b].rest and evs[b].stem]
                if meas[a] and meas[z] and len({x.stem for x in g}) == 1: e.beam_at = (meas[a][2], meas[z][2]) if abs(meas[a][2] - meas[z][2]) < 2.2 else None
                if getattr(e, 'beam_at', None) and len({(min if x.stem == 'down' else max)(map(note_height, x.pitches)) for x in g}) == 1:      # the same note throughout: a level beam
                    y = (min if e.stem == 'down' else max)(e.beam_at); e.beam_at = (y, y)
        for e in evs:
            y = song.beams_at.get(f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}") if e.beam == 'begin' and not e.grace else None      # beams.py
            if y: e.beam_at = (y[0], y[1], 0)
        while i < len(evs):
            e = evs[i]; i += 1
            if e.pos > pos: toks.append(skip(e.pos - pos)); pos = e.pos
            if song.in_small(st['id'], mi, e.pos) != little: little = not little; toks.append(f"\\set fontSize = #{song.c.get('small_size', -2.5)}" if little else '\\unset fontSize')
            if st.get('merge') and whole:
                two = near(e)
                if two != now: toks.append(side if two else '\\oneVoice \\stemNeutral'); now = two; stem = None
            if getattr(e, 'ghost', None): e.stem = 'down'; toks.append('\\once \\override NoteHead.transparent = ##t \\once \\override NoteHead.no-ledgers = ##t \\once \\omit Stem \\once \\omit Flag \\once \\omit Dots \\once \\override NoteColumn.ignore-collision = ##t')
            if e.mrest: t = skip(L, 's' if e.hidden or song.unseen(st, mi) else 'R')
            elif e.rest:
                t = ('s' if e.hidden else 'r') + dur_ly(e)
                ra = song.c.get('rest_at', {}).get(f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}")
                if ra is not None: t = f'\\once \\override Rest.staff-position = #{ra} ' + t
                elif two and not e.hidden and not any(o.pos < e.end and o.end > e.pos and not o.hidden for j in seen if j != k for o in song.bars_of(st['voices'][j])[mi]): t = '\\once \\override Rest.staff-position = #0 ' + t
            else:
                ms = meas[i - 1]; inner = e.beam is not None
                if getattr(e, 'beam_at', None):
                    o = 0 if len(e.beam_at) > 2 else -.25 if e.stem == 'up' else .25; toks.append(f"\\once \\override Beam.positions = #'({e.beam_at[0] + o:.2f} . {e.beam_at[1] + o:.2f})")
                elif ms and not inner and 2.3 < ms[1] < 5.5: toks.append(f'\\once \\override Stem.length = #{2 * ms[1] + span(e):.2f}')
                if len(e.beams) > 1: toks.append('\\set stemLeftBeamCount = #%d \\set stemRightBeamCount = #%d' % (sum(b in ('continue', 'end', 'backward hook') for b in e.beams), sum(b in ('continue', 'begin', 'forward hook') for b in e.beams)))
                hs = song.c.get('hshift', {}).get(f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}")
                if hs is None and two: hs = song.seconds.get((st['id'], k, mi, e.pos))
                if hs is not None: toks.append(f'\\once \\override NoteColumn.force-hshift = #{hs}')
                if two and e.dots and ms and seen.index(k) % 2 and e.stem == 'up': toks.append('\\once \\override Dots.direction = #UP')      # alone at its moment: dots as on one voice
                if f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}" in song.c.get('shared_dots', []): toks.append('\\once \\override Dots.before-line-breaking = #ly:grob-suicide!')      # one dot for two notes, the other voice's
                if two and id(e) in opens: toks.append(slur_at_tips(song, st, k, e, next(b for a, b, *_ in slurs if a is e), seen.index(k) % 2 == 0))
                if e.grace and song.c.get('grace') and id(e) in opens:                    # a grace note's slur lies at the heads, not round the next note's stem
                    b, pl = next((b, pl) for a, b, _, pl in slurs if a is e); pl = song.c.get('slur_side', {}).get(f"{st['id']}|{song.numbers[mi]}|{frac(e.pos)}", pl); mid = M.MIDLINE[song.clef_at(v, mi, e.pos)]
                    o = song.c['grace'].get('slur_offset')
                    if o: toks.append(f"\\once \\override Slur.extra-offset = #'({o[0]} . {o[1]})")
                    if pl != 'above': toks.append("\\once \\override Slur.positions = #'({:.2f} . {:.2f})".format(*((min(map(note_height, x.pitches)) - mid) / 2 - song.c['grace'].get('slur', .9) for x in (e, b))))
                want = {'up': '\\stemUp', 'down': '\\stemDown'}.get(e.stem)
                if want and want != stem: toks.append(want); stem = want
                elif not want and stem and not two: toks.append('\\stemNeutral'); stem = None
                if song.c.get('tie_by_stem') and not two and e.stem and len(e.pitches) == 1 and e.pitches[0]['tie'] and not e.pitches[0]['tie_side']: e.pitches[0]['tie_side'] = 'below' if e.stem == 'up' else 'above'
                ps = e.pitches; e.clef = song.clef_at(v, mi, e.pos); lone = merged_dots(e)
                one = lambda p: ('\\tweak font-size #-2.5 ' if p.get('small') and not e.cue else '') + ('\\tweak Dots.before-line-breaking #ly:grob-suicide! ' if ps.index(p) in lone else '') + ('\\parenthesize ' if p['paren'] and not p['acc'] else '') + ('\\tweak style #\'cross ' if p['head'] == 'x' else '') + ('\\tweak stencil #g-head-fall ' if 'falloff' in e.arts and len(ps) > 1 else '') + pitch_ly(p) + tie(p)
                t = (pitch_ly(ps[0]) + dur_ly(e) + tie(ps[0]) if len(ps) == 1 and not ps[0]['head'] and not ps[0]['paren'] and (e.cue or not ps[0].get('small')) else '<' + ' '.join(one(p) for p in ps) + '>' + dur_ly(e))
                if e.trem and e.trem[0] == 'single': t += f':{8 * 2 ** (e.trem[1] - 1) * (2 ** max(0, M.TYPES[e.type].bit_length() - 3)) if M.TYPES[e.type] > 4 else 8 * 2 ** (e.trem[1] - 1)}'
                if e.cue: t = '\\tweak font-size #-3 ' + t if t[0] == '<' else '\\once \\override NoteHead.font-size = #-3 ' + t
            if not (e.hidden and e.rest):
                for a in e.arts:
                    if a in ARTS:
                        side = '^' if a == 'strong-accent' and song.c.get('marcato_up') else {'above': '^', 'below': '_'}.get(song.c.get('art_side', {}).get(f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}"), '-'); sign = side + (ARTS[a][1:] if ARTS[a][0] == '-' else ARTS[a])
                        n = oid('art', st['id'], song, mi, e.pos, a + str(k)); t += f'-\\tweak details.id {tag(n)} ' + ('-' + shift(song, n) if shift(song, n) else '') + sign
                    elif a == 'falloff': t += '\\bendAfter #-4'
                if e.arp:                                                             # the wave also takes in the staff's other voice
                    o = [note_height(p) for j in range(N) if j != k for x in song.bars_of(st['voices'][j])[mi] if x.pos == e.pos and not x.rest for p in x.pitches]; r = max([0] + [h - max(map(note_height, e.pitches)) for h in o]) / 2
                    led = st['id'].endswith('2') and song.clef_at(v, mi, e.pos) and any(abs(note_height(p) - M.MIDLINE[song.clef_at(v, mi, e.pos)]) > 5 for p in e.pitches) and not any(x.arp and x.pos == e.pos for s2 in song.staves if s2 is not st and s2['voices'][0][0] == v[0] for w in s2['voices'] for x in song.bars_of(w)[mi])      # clear of its ledger lines
                    t += ('-\\tweak details.arrow #-1 ' if e.arp == 'down' else '-\\tweak details.arrow #1 ' if e.arp == 'up' else '') + (f"-\\tweak details.up #{r} " if r else '') + ('-\\tweak padding #0.8 ' if led else '') + '\\arpeggio'
                if e.beam == 'begin': t += '['
                elif e.beam == 'end': t += ']'
                for n in closes.get(id(e), []): t += f'\\={n})'
                for n, dashed, pl in opens.get(id(e), []):
                    pl = song.c.get('slur_side', {}).get(f"{st['id']}|{song.numbers[mi]}|{frac(e.pos)}", pl)
                    t += ("-\\tweak dash-definition #'((0 1 0.4 0.75)) " if dashed else '') + slur_shape(song.c.get('slur_shape', {}).get(f"{st['id']}|{song.numbers[mi]}|{frac(e.pos)}")) + {'above': '^', 'below': '_'}.get(pl, '') + f'\\={n}('
                if 'breath-mark' in e.arts and not breath_above(song, st, k, e): bi = oid('breath', st['id'], song, mi, e.end, ''); bf = song.fit.get(bi); t += f" \\once \\override BreathingSign.details.id = {tag(bi)} " + (f"\\once \\override BreathingSign.extra-offset = #'({bf[0] / song.ss:.3f} . {-bf[1] / song.ss:.3f}) " if bf else '') + '\\breathe'
            for ty, br, num, pl in e.tuplet:
                if ty == 'start':
                    a, n = e.tmod; key = f"{st['id']}|{k}|{song.numbers[mi]}|{frac(e.pos)}"; pl = song.c.get('tuplet_side', {}).get(key, pl); tf = song.fit.get('tup|' + key); auto = song.c.get('tuplet_bracket')
                    if tf: pl = 'above' if tf[0] + tf[1] > 0 else 'below'
                    if key in song.c.get('tuplet_hide', []): br, num, tf, auto = 'no', 'none', None, None      # two voices, one bracket in print
                    toks.append((f"\\once \\override TupletBracket.bracket-visibility = #'{auto} " if auto else f'\\once \\override TupletBracket.bracket-visibility = ##{"t" if br == "yes" else "f"} ' if br else '') + ('\\once \\override TupletBracket.avoid-scripts = ##f ' if br != 'yes' else '') + ('\\once \\omit TupletNumber ' if num == 'none' else '') +
                                (f"\\once \\override TupletBracket.positions = #'({tf[0]:.2f} . {tf[1]:.2f}) " if tf else '') + ({'above': '\\tupletUp ', 'below': '\\tupletDown '}.get(pl) or ('\\tupletNeutral ' if two or st['group'] == 'piano' else '\\tupletUp ')) + f'\\tuplet {a}/{n} {{')
            if e.grace and song.c.get('grace') and e.pitches: t = f"\\set fontSize = #{song.c['grace'].get('size', -4.5)} \\once \\stemUp \\once \\override Stem.length = #{song.c['grace'].get('stem', 4.5)} " + t
            if e.grace:
                toks.append(('\\slashedGrace { ' if e.grace == 'slash' and not (i < len(evs) and evs[i].grace) else '\\grace { ') + t + ' }' if not grace else t)
            else: toks.append(t)
            if e.grace and song.c.get('grace') and not song.c.get('small') and not (i < len(evs) and evs[i].grace): toks.append('\\unset fontSize')
            for ty, *_ in e.tuplet:
                if ty == 'stop': toks.append('}')
            pos = max(pos, e.end)
        if pos < L: toks.append(skip(L - pos))
        out.append('  ' + ' '.join(x for x in toks if x) + f' | % {song.numbers[mi]}')
    return '\n'.join(out)


# ---- words under the notes ---------------------------------------------------------------------------------------------
def sung_by(st): return st['voices'] + st.get('guests', [])


def lyric_lines(song, st):
    """[(verse, voice index)]: the lines of words a staff has; parts that share a staff and sing the same words share a line (st['with'])"""
    out, texts = [], []; st['with'] = {}
    for k, v in enumerate(sung_by(st)):
        bars = song.bars_of(v)
        for verse in sorted({n for b in bars for e in b for n in e.lyrics}):
            t = [(e.bar, e.pos, e.lyrics[verse][0]) for b in bars for e in b if verse in e.lyrics]
            if t in texts: st['with'].setdefault(out[texts.index(t)], []).append((verse, k)); continue
            texts.append(t); out.append((verse, k))
    return out


def held(song, st, line, e):
    """the notes another voice of the staff sings on the syllable that starts with e, that voice's first note, whether it has a held line"""
    verse, k = line; notes = [x for b in song.bars_of(sung_by(st)[k]) for x in b if not x.grace]; i = next(i for i, x in enumerate(notes) if (x.bar, x.pos) == (e.bar, e.pos) and not x.rest); run = [notes[i]]
    for x in notes[i + 1:]:
        if x.rest or x.sung: break
        run.append(x)
    return run, notes[i], notes[i].lyrics[verse][2]


def lyric_ly(song, st, verse, k):
    """(aligner notes, syllables): the aligner has a note only where a syllable starts or is held"""
    bars = song.bars_of(sung_by(st)[k]); notes = [e for b in bars for e in b if not e.grace]; al, sy = {}, []
    i = 0
    while i < len(notes):
        e = notes[i]; i += 1
        if e.rest or verse not in e.lyrics: continue
        text, syl, ext = e.lyrics[verse]; run = [e]
        while i < len(notes) and not notes[i].rest and not notes[i].sung and song.joins(run[-1], notes[i]): run.append(notes[i]); i += 1      # a voice that is away for a while holds no word over the gap
        for other in st['with'].get((verse, k), []):                          # the part that moves on the syllable says how long it is held
            r2, e2, x2 = held(song, st, other, e); ext = ext or x2
            if (r2[-1].bar, r2[-1].pos) > (run[-1].bar, run[-1].pos): run = r2
        ext = ext and f"{st['id']}|{song.numbers[e.bar]}|{frac(e.pos)}" not in song.c.get('no_extender', [])
        h = getattr(e, 'hold', None)
        if h is not None and (h.bar, h.pos) > (run[-1].bar, run[-1].pos): run.append(h)
        to = song.c.get('hold_to', {}).get(f"{st['id']}|{song.numbers[e.bar]}|{frac(e.pos)}" + ('|' + text if k else ''))      # "staff|bar|pos" -> [bar, pos]: the line after the word stops at this note, where the print ends it sooner
        if to and len(to) > 2:                                                          # a third entry names the staff whose note moves on the syllable: the line runs on to it
            run = [e, next(x for j in range(len(next(o for o in song.staves if o['id'] == to[2])['voices'])) for x in song.bars_of(next(o for o in song.staves if o['id'] == to[2])['voices'][j])[song.numbers.index(str(to[0]))] if x.pos == F(str(to[1])) and not x.rest and not x.grace)]; ext = True
        elif to: run = [x for x in run if (x.bar, x.pos) <= (song.numbers.index(str(to[0])), F(str(to[1])))]
        for r in run: al[(r.bar, r.pos)] = (r, '')
        if ext and len(run) == 1: song.unheld.append(f"{st['id']} {verse} bar {song.numbers[e.bar]} at {frac(e.pos)}: {text} has a line in the file and no second note to run to")
        if len(run) > 1: al[(e.bar, e.pos)] = (run[0], '\\melisma'); z = run[-1]; al[(z.bar, z.pos)] = (z, '\\melismaEnd')
        nid = oid('lyr', st['id'] + verse, song, e.bar, e.pos, ''); nud = song.fit.get(nid)
        low = song.c.get('fit_by_hand', {}).get(nid, [0, 0])[1]; low = f"\\tweak extra-offset #'(0 . {-low / song.ss:.3f}) " if low else ''      # a word, with its line, set lower by hand
        sy.append(("\\tweak font-shape #'italic " if verse in song.c.get('verse_italic', []) or text in song.c.get('italic_words', []) else '') + (f'\\tweak details.id {tag(nid)} ' if song.trace else '') + (f'\\tweak details.nudge #{nud[0] / song.ss:.3f} ' if nud else '') + low + (f"\\tweak font-size #{6 * math.log2(song.c['lyric_size'] * song.c.get('small_word', .82) * 72.27 / 72 / (11 * (4 * song.ss * 72.27 / 72) / 20)):.3f} " if song.in_small(st['id'], e.bar, e.pos, 'small_words') else '') + q(sung_text(text)) + (' --' if syl in ('begin', 'middle') else '') + (f' {low}__' if ext and syl not in ('begin', 'middle') else ''))
    out = []
    for mi, L in enumerate(song.lengths):
        toks, pos = [], F(0)
        for _, at in sorted(x for x in al if x[0] == mi):
            e, m = al[(mi, at)]; nx = min([a for b, a in al if b == mi and a > at] + [e.end]); d = min(e.dur, nx - at)
            if at > pos: toks.append(skip(at - pos))
            toks.append(f"c'{dur_ly(e)}*{frac(d * M.TYPES[e.type] / 4 / (2 - F(1, 2 ** e.dots)))}{m}"); pos = at + d
        if pos < L: toks.append(skip(L - pos))
        out.append('  ' + ' '.join(toks) + f' | % {song.numbers[mi]}')
    return '\n'.join(out), '\n '.join(' '.join(sy[j:j + 12]) for j in range(0, len(sy), 12))


# ---- dynamics, hairpins, words ------------------------------------------------------------------------------------------
def oid(kind, staff, song, mi, pos, what): return f'{kind}|{staff}|{song.numbers[mi]}|{frac(pos)}|{what}'


def tag(i):
    from urllib.parse import quote
    return q(quote(i, safe='|/*-'))                 # a name a PDF link can hold


def shift(song, i):
    f = song.fit.get(i)
    return f"\\tweak extra-offset #'({f[0] / song.ss:.3f} . {-f[1] / song.ss:.3f}) " if f else ''


def chord_spec(song, el):
    """a chord symbol as the print writes it: ♭ ♯ as signs, ^ before and after what stands raised (the config's chord.up says which pieces)"""
    S = {'-1': '♭', '1': '♯', '-2': '♭♭', '2': '♯♯'}; g = lambda k: (el.findtext(f'{k}/{k}-step') or '') + S.get(str(int(float(el.findtext(f'{k}/{k}-alter') or 0))), ''); k = el.find('kind'); t = k.get('text')
    if t is None: raise SystemExit(f'chord symbol without its printed text: {k.text}')
    if k.text == 'none': return t or 'N.C.'
    t = re.sub(r'(?<![a-z])b(?=\d)', '♭', t).replace('#', '♯'); t = re.sub(r'(?<=m7|\D[79])b(?=\d)', '♭', t)
    if song.c['chord'].get('stack'): t = re.sub(song.c['chord']['stack'], lambda m: '¦' + (m[1] + m[2] if len(m[1] + m[2]) == 2 else '{%s/%s}' % m.groups()), t)                 # two figures one over the other: ¦ and the two
    up = song.c['chord'].get('up') or ''
    if up: t = re.sub(up, lambda m: f'^{m[0]}^' if m[0] else '', t)
    b = g('bass'); return g('root') + t.replace('^^', '') + ('/' + b if b else '')


def directions(song, st):
    """the staff's own directions, one of each even when two parts on the staff both carry them; moved where the config says"""
    out = []
    for pid, xs in dict.fromkeys((v[0], v[1]) for v in st.get('src') or st['voices']):
        for mi, at, s, pl, kind, pay in song.parts[pid]['dirs']:
            if s != xs or kind not in ('dyn', 'wedge', 'words', 'pedal', 'chord'): continue
            if kind == 'chord': pay = (chord_spec(song, pay),)
            if st.get('on') is not None:
                if kind == 'wedge' and pay[0] == 'stop' and at == 0 and mi and mi not in (st['on'] if mi - 1 not in st['on'] else ()): mi, at = mi - 1, song.lengths[mi - 1]
                if mi not in st['on'] or (kind == 'wedge' and pay[0] == 'stop' and at == 0 and mi - 1 not in st['on']): continue
            if kind == 'words' and any(re.search(r, pay[0]) for r in song.c['skip_words']): continue
            mv = song.c['move'].get(f"{st['id']}|{song.numbers[mi]}|{frac(at)}|{pay if kind == 'dyn' else pay[0]}")
            if mv is not None: at = F(str(mv))
            if at >= song.lengths[mi] and mi + 1 < len(song.lengths) and not (kind == 'wedge' and pay[0] == 'stop'): at -= song.lengths[mi]; mi += 1
            if kind == 'words': pl = next((v for r, v in song.c.get('place', {}).items() if re.search(r, f"{st['id']}:{pay[0]}") or re.search(r, pay[0])), pl)      # a side the print settles: above, below, under (below a voice's staff)
            d = (mi, at, kind, pay, pl)
            if d not in out: out.append(d)
    return out


def marks_ly(song, st, dirs, up):
    by = {}
    for d in dirs: by.setdefault((d[0], d[1]), []).append(d)
    out, c = [], song.c
    for mi, L in enumerate(song.lengths):
        toks, pos = [], F(0); ats = sorted(a for m, a in by if m == mi and a < L)
        for n, at in enumerate(ats):
            if at > pos: toks.append(skip(at - pos))
            nx = ats[n + 1] if n + 1 < len(ats) else L; t = skip(nx - at)
            here = sorted(by[(mi, at)], key=lambda d: not (d[2] == 'wedge' and d[3][0] == 'stop'))
            for _, _, kind, pay, pl in here:
                if kind == 'dyn':
                    i = oid('dyn', st['id'], song, mi, at, pay); t += f'-\\tweak details.id {tag(i)} ' + (f"-\\tweak details.scale #{song.c.get('small_word', .82)} " if song.in_small(st['id'], mi, at, 'small_dyn') else '') + ('-' + shift(song, i) if shift(song, i) else '') + (f'\\{pay}' if pay in DYN else f'#(make-dynamic-script {q(pay)})')
                elif kind == 'wedge':
                    if pay[0] == 'stop': t += '\\!'
                    else:
                        i = oid('wedge', st['id'], song, mi, at, pay[0]); f = song.fit.get(i)
                        t += f'-\\tweak details.id {tag(i)} ' + wedge_fit(song, f) + {'crescendo': '\\<', 'diminuendo': '\\>'}[pay[0]]
                elif kind == 'chord':
                    i = oid('chord', st['id'], song, mi, at, pay[0]); h = song.c['chord']; f = song.fit.get(i)
                    t += f'-\\tweak details.id {tag(i)} -\\tweak outside-staff-priority ##f -\\tweak Y-offset #{h["y"] - (f[1] / song.ss if f else 0):.3f} ' + (f'-\\tweak extra-offset #\'({f[0] / song.ss:.3f} . 0) ' if f else '') + f'^\\markup \\chordname #{h["size"]} #{h["small"]} #{h["rise"]} #{h["acc"]} #{h["acc_rise"]} #{h["track"]} #{h["paren"]} #{h.get("sharp", h["acc"])} #{h.get("sharp_rise", h["acc_rise"])} {q(re.sub(r'^([A-G])(?=[m0-9¦])|(maj)(?=[0-9])', lambda m: m[0] + chr(0x200A if m[2] or h['gap'] == 'hair' else 0x2009), pay[0]) if h.get('gap') else pay[0])}'
                elif kind == 'words':
                    i = oid('word', st['id'], song, mi, at, pay[0])
                    m = f'\\bpsize #{next((z for r, z in c.get("word_sizes", {}).items() if re.search(r, pay[0]) or re.search(r, f"{st['id']}:{pay[0]}")), c["words_size"])} ' + ('\\italic ' if pay[1] == 'italic' else '') + ('\\bold ' if pay[2] == 'bold' or any(re.search(r, pay[0]) for r in c.get('bold_words', [])) else '') + mixed(song, typeset(pay[0]))
                    t += f'-\\tweak details.id {tag(i)} ' + ('-' + shift(song, i) if shift(song, i) else '') + ('^' if up and pl != 'under' else '_') + '\\markup ' + m
            toks.append(t); pos = nx
        if pos < L: toks.append(skip(L - pos))
        # a hairpin that ends with the bar ends on the next bar's first moment, short of the barline
        if any(m == mi and a == L and d[2] == 'wedge' for (m, a), l in by.items() for d in l): toks.append('<>\\!')
        out.append('  ' + ' '.join(toks) + f' | % {song.numbers[mi]}')
    return '\n'.join(out)


def mixed(song, text):
    """a direction's words; config "word_text" {pattern: the same words with <b>/<i> inside} for words set in two styles"""
    s = next((t for r, t in song.c.get('word_text', {}).items() if re.search(r, text)), text)
    return q(s) if s == plain(s) else '\\override #\'(font-shape . upright) \\concat { ' + ' '.join(('\\bold ' if b else '') + ('\\italic ' if i else '') + q(x) for x, b, i in runs(s)) + ' }'


def wedge_fit(song, f):
    """the pieces of a hairpin (one per line it runs over): ends moved in, down, half openings at both ends, in spaces"""
    if not f: return ''
    return "-\\tweak details.pieces #'(" + ' '.join('(' + ' '.join(f'{v / song.ss:.3f}' for v in (p[0], p[1], p[2], p[4] / 2, p[5] / 2)) + ')' for p in f) + ') '


STRAIGHT = [False]                              # config "straight_apostrophes": the print has ' where others have ’


def sung_text(s): return s if STRAIGHT[0] else re.sub(r'"$', '”', re.sub(r'^"', '“', s.replace("'", '’')))


def typeset(s):
    s = re.sub(r"(?<=\w)'", '’', s); s = re.sub(r"(^|(?<=[\s(“]))'", '‘', s).replace("'", '’')
    return re.sub(r'"([^"]*)"', r'“\1”', s)


def first_graces(song):
    """bars that open with a grace note: every staff needs the same moment there, or the line breaks after the grace"""
    return {i for p in song.parts.values() for bs in p['voices'].values() for i, b in enumerate(bs) for e in b if e.grace and e.pos == 0}


# ---- time, keys, barlines, breaks -----------------------------------------------------------------------------------------
def global_ly(song, st_attrs, ends):
    out, firsts = [], {s['first']: k for k, s in enumerate(song.systems)}; time = None
    for mi, L in enumerate(song.lengths):
        t = []
        if mi in firsts:
            k = firsts[mi]; s = song.systems[k]
            if not mi: t.append('\\autoPageBreaksOff')                                    # pages turn only where the print's do
            if mi: t.append('\\pageBreak' if song.systems[k - 1]['page'] != s['page'] else '\\break')
        elif mi: t.append('\\noBreak')
        for m, pos, kind, stn, val in st_attrs:
            if m == mi and kind == 'key': t.append(f"\\key {KEYS[val]} \\major")
            if m == mi and kind == 'time':
                t.append(('\\defaultTimeSignature ' if val[2] in ('common', 'cut') else '') + f'\\time {val[0]}/{val[1]}'); time = F(4 * int(val[0]), int(val[1]))
        if time and L != time: t.append(f'\\partial 1*{frac(L / 4)}')
        if mi in first_graces(song): t.append('\\grace s8')
        t.append(skip(L))
        rs = [e for e in ends.get(mi, []) if e['loc'] == 'right']; nx = [e for e in ends.get(mi + 1, []) if e['loc'] == 'left']
        back, fwd = any(e['repeat'] == 'backward' for e in rs), any(e['repeat'] == 'forward' for e in nx); style = next((e['style'] for e in rs if e['style']), None)
        b = ':..:' if back and fwd else ':|.' if back else ('.|:-|' if mi + 1 in firsts else '.|:') if fwd else {'light-light': '||', 'light-heavy': '|.', 'dashed': '!', 'none': ''}.get(style)
        if b is not None: t.append(f'\\bar "{b}"')
        out.append('  ' + ' '.join(t) + f' | % {song.numbers[mi]}')
    return '\n'.join(out)


KEYS = {-7: 'ces', -6: 'ges', -5: 'des', -4: 'aes', -3: 'ees', -2: 'bes', -1: 'f', 0: 'c', 1: 'g', 2: 'd', 3: 'a', 4: 'e', 5: 'b', 6: 'fis', 7: 'cis'}


def slur_shape(pieces):
    """"slur_shape": {"staff|bar|pos": [[l1, l2, l3, l4], ...]}: how far each piece of a curve (one a system) is lifted at its four points, in staff spaces"""
    return "-\\shape #'(" + ' '.join('(' + ' '.join(f'(0 . {y})' for y in p) + ')' for p in pieces) + ') ' if pieces else ''


def glyph_table():
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.ttLib import TTFont
    f = TTFont('/Library/Fonts/FinaleMaestro.otf'); cm, gs, out = f.getBestCmap(), f.getGlyphSet(), []
    for n, cp in GLYPHS.items():
        if cp not in cm: continue
        p = BoundsPen(gs); gs[cm[cp]].draw(p); b = p.bounds or (0, 0, 0, 0)
        out.append(f'({q(n)} {q(chr(cp))} ' + ' '.join(f'{v / 250:.4f}' for v in b[:1] + b[2:3] + b[1:2] + b[3:4]) + f' {gs[cm[cp]].width / 250:.4f})')
    return ' '.join(out)


# ---- where columns and lines go ----------------------------------------------------------------------------------------------
def outline(name):
    """a glyph of the music font as path commands, its box made 1 by 1"""
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.ttLib import TTFont
    f = TTFont('/Library/Fonts/FinaleMaestro.otf'); gs = f.getGlyphSet(); g = gs[f.getBestCmap()[GLYPHS[name]]]; b, r = BoundsPen(gs), RecordingPen(); g.draw(b); g.draw(r); x0, y0, x1, y1 = b.bounds
    return ' '.join('(' + {'moveTo': 'm', 'lineTo': 'l', 'curveTo': 'c', 'closePath': 'z'}[k] + ''.join(f' {(x - x0) / (x1 - x0):.4f} {(y - y0) / (y1 - y0):.4f}' for x, y in pts) + ')' for k, pts in r.value)


def lettering(t):
    """a title as shapes: a font file's letters slanted ("shear"), widened ("stretch") and set apart ("track", points)"""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    f = TTFont(os.path.expanduser(t['file']), fontNumber=t.get('index', 0)); cm, gs, k = f.getBestCmap(), f.getGlyphSet(), t['size'] / f['head'].unitsPerEm; x0, out, w = 0, [], t.get('stretch', 1)
    for ch in t['text']:
        g = gs[cm[ord(ch)]]; pen = DecomposingRecordingPen(gs); g.draw(pen); at = None
        P = lambda p: ((p[0] + t['shear'] * p[1]) * k * w + x0, p[1] * k)
        for op, pts in pen.value:
            if op == 'closePath': out.append('closepath')
            elif op in ('moveTo', 'lineTo'): at = pts[0]; out.append(f"{'moveto' if op == 'moveTo' else 'lineto'} " + ' '.join(f'{v:.2f}' for v in P(at)))
            elif op == 'curveTo': out.append('curveto ' + ' '.join(f'{v:.2f}' for p in pts for v in P(p))); at = pts[-1]
            elif op == 'qCurveTo':
                q_ = list(pts)
                for i in range(len(q_) - 1):
                    c = q_[i]; e = q_[-1] if i == len(q_) - 2 else ((c[0] + q_[i + 1][0]) / 2, (c[1] + q_[i + 1][1]) / 2)
                    a, b = [(at[n] + 2 * (c[n] - at[n]) / 3) for n in (0, 1)], [(e[n] + 2 * (c[n] - e[n]) / 3) for n in (0, 1)]; out.append('curveto ' + ' '.join(f'{v:.2f}' for p in (a, b, e) for v in P(p))); at = e
        x0 += g.width * k * w + t.get('track', 0)
    return f"\\letters #{x0 - t.get('track', 0):.2f} #{t['size'] * .75:.2f} #'(" + ' '.join(out) + ')'


def midi_of(p): return 12 * (p['octave'] + 1 + p.get('ott', 0)) + {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}[p['step']] + p['alter']


def left_of(song, s):
    """the x a system's own coordinates count from: the margin, or its own left edge where the scanner set each page down elsewhere"""
    return s['x0'] - (song.systems[0]['x0'] - song.margin if s is song.systems[0] else 0) if song.loose else song.margin


def places(song):
    """{moment in whole notes: x of the notes' left edge}, {moment: x of the barline's middle}, in spaces from the left margin"""
    notes, bars = {}, {}
    for s in song.systems:
        x0 = left_of(song, s)
        for b in s['bars']:
            mi = song.index[str(b['num'])]; bars[(song.start[mi] + song.lengths[mi]) / 4] = (b['xb'] - x0) / song.ss
            if b.get('at'):                                                       # columns.py found every note and rest on the scan
                for p, x, like in b['at']: notes[(song.start[mi] + F(p)) / 4] = (x - x0) / song.ss
                continue
            at = {}
            for p, x, midi in b.get('cols', []):
                p = F(round(p * 48), 48); e = next((e for st in song.staves if st['group'] != 'piano' for v in st['voices'] for e in song.bars_of(v)[mi] if e.pos == p and not e.rest and any(midi_of(h) == midi for h in e.pitches)), None)
                if e is None: continue
                w = {1: 1.68, 2: 1.312}.get(M.TYPES[e.type], 1.272) if not e.cue else 0.9; at.setdefault(p, []).append((x - x0) / song.ss - w / 2)
            for n, x in enumerate(b['beat_x']):                                       # a beat with no sung note: the map's place for it
                p = F(str(song.c.get('beat', 1))) * n
                if p not in at and p < song.lengths[mi] and (not n or x > b['beat_x'][n - 1] + 2): at[p] = [(x - x0) / song.ss - 0.636]
            for p, xs in at.items(): notes[(song.start[mi] + p) / 4] = sorted(xs)[len(xs) // 2]
    return notes, bars


def runs(text):
    """a page text with <b> and <i> inside it, as [(piece, bold, italic)]"""
    out, b, i = [], False, False
    for x in re.split(r'(</?[bi]>)', text):
        if re.fullmatch(r'</?[bi]>', x): v = x[1] != '/'; b, i = (v, i) if x[-2] == 'b' else (b, v)
        elif x: out.append((x, b, i))
    return out


def plain(text): return re.sub(r'</?[bi]>', '', text)


def furniture(song):
    """the page texts: the config's own, then names, bar numbers, boxes and the tempo at each system"""
    c, ss = song.c, song.ss; x0 = min(s['x0'] for s in song.systems); pages = {}
    def put(pg, x, y, al, m): pages.setdefault(pg, []).append(f'\\at #{x - x0:.2f} #{y:.2f} #{al} {m}')
    AL = dict(l=-1, c=0, r=1); last = max(s['page'] for s in song.systems) + 1
    for tn, t in enumerate(c['texts']):
        for pg in range(1, last + 1):
            if not (t.get('page') == pg or (t.get('from', 99) <= pg and t.get('side') in (None, 'odd' if pg % 2 else 'even'))): continue
            m = f'\\bpsize #{t["size"]} ' + (f'\\override #\'(font-name . {q(t["font"])}) ' if t.get('font') else '') + ('\\bold ' if t.get('bold') else '') + ('\\italic ' if t.get('italic') else '')
            tl = f"{'far' if t.get('far') else 'text'}|{pg}|{tn}|{re.sub('[^A-Za-z0-9 ]', '', plain(t.get('text', '')))[:24]}"; tl = None if t.get('mark') else tl; f = song.fit.get(tl, [0, 0]); put(pg, t['x'] + f[0], t['y'] + f[1], AL[t.get('align', 'l')], link(song, tl, '') + t['markup'] if t.get('markup') else link(song, tl, '') + lettering(t) if t.get('shear') else link(song, tl, '') + m + q(t['text'].replace('#', str(pg + c.get('page_offset', 0)))) if '<' not in t['text'] else
                link(song, tl, '') + m + '\\override #\'(word-space . 0) \\concat { ' + ' '.join(('\\bold ' if b else '') + ('\\italic ' if i else '') + q(x) for x, b, i in runs(t['text'])) + ' }')
    for l in c.get('lines', []):                                                            # endings, scoops, long glissandos: {"page", "pts": [[x, y], ...], "th", "wavy"} in points of the page
        (ax, ay), pts = l['pts'][0], l['pts']
        if l.get('wavy'):                                                                   # a row of little arcs along the line
            (bx_, by_) = pts[-1]; D = ((bx_ - ax) ** 2 + (by_ - ay) ** 2) ** .5; n = max(2, round(D / l.get('wave', 3))); ux, uy = (bx_ - ax) / D, (by_ - ay) / D; h = l.get('high', .75); d = 'moveto 0 0 ' + ' '.join(f"curveto {' '.join(f'{(t * ux - v * h * uy):.2f} {-(t * uy + v * h * ux):.2f}' for t, v in (((i + .35) * D / n, 1.3 * (-1) ** i), ((i + .65) * D / n, 1.3 * (-1) ** i), ((i + 1) * D / n, 0)))}" for i in range(n))
        else: d = ' '.join(f"{'lineto' if i else 'moveto'} {x - ax:.2f} {ay - y:.2f}" for i, (x, y) in enumerate(pts))
        put(l['page'], ax, ay, -1, f"\\pathmark #{l.get('th', .6)} #'({d})")
        if l.get('head'):                                                                   # an arrowhead at the last point: [length, half width]
            (px, py), (qx, qy) = pts[-2], pts[-1]; D = ((qx - px) ** 2 + (qy - py) ** 2) ** .5; ux, uy = (qx - px) / D, (qy - py) / D; n, w = l['head']; tri = ' '.join(f"{'lineto' if i else 'moveto'} {x:.2f} {-y:.2f}" for i, (x, y) in enumerate([(0, 0), (-n * ux - w * uy, -n * uy + w * ux), (-n * ux + w * uy, -n * uy - w * ux)]))
            put(l['page'], qx, qy, -1, f"\\pathfill #'({tri} closepath)")
    bx = c.get('box', {}); marks = {}
    for p in song.parts.values():
        for mi, at, st, pl, kind, pay in p['dirs']:
            if kind == 'mark': marks.setdefault((mi, at), pay)
    for k, s in enumerate(song.systems):
        pg = s['page'] + 1; top = s['staves'][0][0]
        for sid, nm in c['names'].get(str(k), {}).items():
            i = s['show'].index(sid); y = sum(s['staves'][i]) / 2 if not sid.startswith('P') else (s['staves'][i][0] + s['staves'][i + 1][1]) / 2
            j = f'name|{k}|{sid}'; f = song.fit.get(j, [0, 0]); left = c.get('name_left', {}).get(str(k)); put(pg, (s['x0'] - c.get('name_gap', 9) if left is None else left) + f[0], y + c.get('name_size', 10) * .33 + f[1], 1 if left is None else -1, link(song, j, ('' if k in c.get('names_plain', []) else '\\bold ') + f'\\bpsize #{c.get("name_size", 10)} {q(nm)}'))
        for mi in number_at(song, s):                                                        # "barnum_every": every bar's number under (or over) its barline, not only the line's first
            i = f'num|{song.numbers[mi]}'; f = song.fit.get(i, [0, 0]); below = c.get('barnum_below'); x = number_x(song, s, mi)
            put(pg, x + f[0], (s['staves'][-1][1] + below if below else top - c.get('barnum_dy', 11)) + f[1], -1, link(song, i, ('' if c.get('barnum_upright') else '\\italic ') + (f'\\override #\'(font-name . {q(c["barnum_font"])}) ' if c.get('barnum_font') else '') + f'\\bpsize #{c["barnum_size"]} {q(song.numbers[mi])}'))
        for (mi, at), name in marks.items():
            if s['first'] <= mi <= s['last']:
                bar = next(b for b in s['bars'] if song.index[str(b['num'])] == mi); x = s['x0'] + bx.get('start_dx', 25) if mi == s['first'] else bar['xa'] + bx.get('dx', 0)
                i = f'box|{song.numbers[mi]}'; f = song.fit.get(i, [0, 0]); w = (f[3] if len(f) > 3 else 0) or bx.get('w') or text_width(name, bx.get('size', 16), 'Bold') + 2 * bx.get('pad', 3)
                put(pg, x + f[0], top - bx.get('dy', 3) + f[1], -1, link(song, i, f'\\framed #{w:.2f} #{bx.get("h", 20)} #{bx.get("line", .5)} #{bx.get("up", 0)} \\bold \\bpsize #{bx.get("size", 16)} {q(name)}'))
                for sid, l in bx.get('also', {}).items():                                   # the same box again over another staff
                    if song.numbers[mi] in l: i = f'box|{song.numbers[mi]}|{sid}'; f = song.fit.get(i, [0, 0]); put(pg, x + f[0], s['staves'][s['show'].index(sid)][0] - bx.get('also_dy', bx.get('dy', 3)) + f[1], -1, link(song, i, f'\\framed #{w:.2f} #{bx.get("h", 20)} #{bx.get("line", .5)} #{bx.get("up", 0)} \\bold \\bpsize #{bx.get("size", 16)} {q(name)}'))
    return pages


def text_width(s, size, face='Regular', _f={}):
    from PIL import ImageFont
    i = {'Regular': 0, 'Bold': 1, 'Italic': 2, 'Bold Italic': 3}[face]
    if face not in _f:
        fs = [ImageFont.truetype('/System/Library/Fonts/Times.ttc', 1000, index=k) for k in range(4)]; _f.update({f.getname()[1]: f for f in fs})
    return _f[face].getlength(s) * size / 1000


def link(song, i, m): return f'\\with-url {tag(i)} {m}' if song.trace and i else m


def system_details(song, lines):
    """for each system's first bar: how far down the page it starts and the distances from line to line (staves, and their words)"""
    out = {}; base = song.c['lyric_base']
    for s in song.systems:
        ys = []
        for sid, (top, bot) in zip(s['show'], s['staves']):
            for verse, alive in lines[sid]:
                if verse == 'above' and any(a <= s['last'] and b >= s['first'] for a, b in alive): ys.append(top - song.c.get('above_base', 12) + song.fit.get(f"line|{song.numbers[s['first']]}|{sid}{verse}", [0])[0])
            ys.append((top + bot) / 2); rows = []
            own = len(lines[sid]) - sum(1 for _ in next(t for t in song.staves if t['id'] == sid).get('guests', []))      # a guest line stands where the first line would
            for i, n, (verse, alive) in ((i, i if i < own else i - own, l) for i, l in enumerate(lines[sid])):
                here = {j for a, b in alive for j in range(max(a, s['first']), min(b, s['last']) + 1)}
                if verse == 'above' or not here: continue
                if f"{song.numbers[s['first']]}|{sid}" in song.c.get('one_row_at', []): n = 0      # here the print has both voices' words on one height though they share a bar
                elif i >= own: n = 0                                                      # a guest's words run on in the first line
                elif song.c.get('one_row'): n = next((i for i, r in enumerate(rows) if not r & here), len(rows)); rows += [set()] * (n == len(rows)); rows[n] = rows[n] | here      # lines that never sound in one bar stand on one height
                ys.append(bot + next((t['lyric_base'] for t in song.staves if t['id'] == sid and t.get('lyric_base')), base) + n * song.c.get('verse_gap', 11) + s.get('lyric_dy', 0) + song.fit.get(f"line|{song.numbers[s['first']]}|{sid}{verse}", [0])[0])
        out[s['first']] = (ys[0], [b - a for a, b in zip(ys, ys[1:])])
    return out


def build(song, trace=False):
    c, ss, warn = song.c, song.ss, []; song.trace = trace; song.unheld = []; defs, lines, body = [], {}, []
    N = lambda i: ''.join(chr(97 + int(ch)) if ch.isdigit() else ch for ch in i)
    for st in song.staves:
        n = N(st['id']); lines[st['id']] = []
        for k in range(len(st['voices'])): defs.append(f'music{n}{chr(65 + k)} = {{\n{voice_ly(song, st, k, warn)}\n}}\n')
        for j, (verse, k) in enumerate(lyric_lines(song, st)):
            al, sy = lyric_ly(song, st, verse, k); defs.append(f'align{n}{chr(65 + j)} = {{\n{al}\n}}\nwords{n}{chr(65 + j)} = \\lyricmode {{\n {sy}\n}}\n')
            bars = song.bars_of(sung_by(st)[k]); notes = [e for b in bars for e in b if not e.grace]; alive = []
            for i, e in enumerate(notes):
                if verse in e.lyrics and not e.rest:
                    z = i
                    while z + 1 < len(notes) and not notes[z + 1].rest and not notes[z + 1].sung and song.joins(notes[z], notes[z + 1]): z += 1
                    alive.append((e.bar, max(notes[z].bar, getattr(e, 'hold', None).bar if getattr(e, 'hold', None) else 0) if e.lyrics[verse][2] or e.lyrics[verse][1] in ('begin', 'middle') else e.bar))
                    to = c.get('hold_to', {}).get(f"{st['id']}|{song.numbers[e.bar]}|{frac(e.pos)}" + ('|' + e.lyrics[verse][0] if k else ''))
                    if to: alive[-1] = (e.bar, (max if len(to) > 2 else min)(alive[-1][1], song.numbers.index(str(to[0]))))
            lines[st['id']].append((verse, alive))
    det = system_details(song, lines)
    for k, st in enumerate(song.staves):
        pid, xs = st['voices'][0][0], st['voices'][0][1]; at = [a for a in song.parts[pid]['attrs'] if a[2] != 'clef']; clefs = [a for a in song.parts[pid]['attrs'] if a[2] == 'clef' and a[3] == xs]
        n = N(st['id']); g = []
        for mi, L in enumerate(song.lengths):                          # clefs, hidden staves, and (top staff) the systems' places
            t, pos = [], F(0); s = next((s for s in song.systems if s['first'] == mi), None)
            if s: t.append("\\set Staff.keepAliveInterfaces = #'(note-head-interface rest-interface multi-measure-interface)" if st['id'] in s['show'] else "\\set Staff.keepAliveInterfaces = #'()")
            if s and not k:
                y, d = det[mi]; t.append(f"\\once \\override Score.NonMusicalPaperColumn.line-break-system-details = #'(({f'X-offset . {(left_of(song, s) - song.margin) / ss:.4f}) (' if song.loose else ''}Y-offset . {(y + song.yfix.get(mi, 0)) / ss:.4f}) (alignment-distances . ({' '.join(f'{v / ss:.4f}' for v in d)})))")
            if mi in first_graces(song): t.append('\\grace s8')
            for m, p, _, _, name in clefs:
                if m == mi:
                    if p > pos: t.append(skip(p - pos)); pos = p
                    t.append(f'\\clef "{name}"')
            if pos < L: t.append(skip(L - pos))
            g.append('  ' + ' '.join(t) + f' | % {song.numbers[mi]}')
        defs.append(f'global{n} = {{\n{global_ly(song, at, song.parts[pid]["ends"])}\n}}\nframe{n} = {{\n' + '\n'.join(g) + '\n}\n')
    def staff(st, extra='', also=''):
        n = N(st['id']); oct8 = st['id'] not in song.c.get('plain_clef', []) and any(a[4] == 'treble_8' for a in song.parts[st['voices'][0][0]]['attrs'] if a[2] == 'clef' and a[3] == st['voices'][0][1])
        s = f'    \\new Staff = "{st["id"]}" \\with {{ {extra}' + (' \\override Clef.details.oct = #-7' if oct8 else '') + f' }} << \\frame{n} \\global{n}\n'
        os = [o for o in c.get('octaves', []) if (o['part'], o['staff']) == tuple(st['voices'][0][:2])]
        if os:
            t, at = [], F(0); go = lambda x: t.append(skip(x - at)) if x > at else None
            for o in os:
                (a, z) = (song.start[song.index[b]] + F(str(p)) for b, p in (o['from'], o['to'])); end = max(song.start[e.bar] + e.end for v in st['voices'] for b in song.bars_of(v) for e in b if song.start[e.bar] + e.pos == z)
                go(a); t.append(f"\\once \\override Staff.OttavaBracket.details.id = {tag(oid('ott', st['id'], song, song.index[o['from'][0]], F(str(o['from'][1])), ''))} \\once \\override Staff.OttavaBracket.direction = #{1 if o['by'] > 0 else -1} \\once \\override Staff.OttavaBracket.staff-padding = #{o.get('off', 2)} \\once \\override Staff.OttavaBracket.shorten-pair = #'({o.get('ends', [0, 0])[0]} . {o.get('ends', [0, 0])[1]}) \\once \\override Staff.OttavaBracket.extra-offset = #'(0 . {o.get('dy', 0)}) \\once \\override Staff.OttavaBracket.dash-fraction = #0.35 \\once \\override Staff.OttavaBracket.dash-period = #0.5 {'' if o.get('line', True) else "\\once \\override Staff.OttavaBracket.style = #'none \\once \\override Staff.OttavaBracket.edge-height = #'(0 . 0) "}\\set Staff.ottavationMarkups = #(list (cons {o['by']} #{{ \\markup \\normal-text \\concat {{ \\bold \\italic \\bpsize #{o.get('size', 1.9 * ss):.1f} {q(o['text'][:-2])} \\raise #.55 \\bold \\italic \\bpsize #{o.get('size', 1.9 * ss) * .68:.1f} {q(o['text'][-2:])} }} #}})) \\ottava #{o['by']}"); t.append(skip(end - a)); t.append('\\ottava #0'); at = end
            go(song.start[-1]); defs.append(f'ott{n} = {{ ' + ' '.join(t) + ' }\n'); s += f'      \\new Voice = "{st["id"]}.ott" \\ott{n}\n'
        for k in range(len(st['voices'])): s += f'      \\new Voice = "{st["id"]}.{k}" \\music{n}{chr(65 + k)}\n'
        if st['group'] != 'piano':
            defs.append(f'marks{n} = {{\n{marks_ly(song, st, directions(song, st), c["voice_dynamics"] == "up")}\n}}\n')
            s += f'      \\new Voice = "{st["id"]}.marks" {{ \\dynamic{"Up" if c["voice_dynamics"] == "up" else "Down"} \\marks{n} }}\n'
        for j in range(len(lines[st['id']])): s += f'      \\new NullVoice = "{st["id"]}.align{j}" \\align{n}{chr(65 + j)}\n'
        s += also + '    >>\n'
        s = ''.join(f'    \\new Lyrics = "{st["id"]}.words{j}" {{ }}\n' for j, (verse, _) in enumerate(lines[st['id']]) if verse == 'above') + s
        for j in range(len(lines[st['id']])): s += f'    \\{"context" if lines[st["id"]][j][0] == "above" else "new"} Lyrics = "{st["id"]}.words{j}" \\lyricsto "{st["id"]}.align{j}" \\words{n}{chr(65 + j)}\n'
        return s
    i = 0
    while i < len(song.staves):
        g = song.staves[i]['group']; j = i
        while j < len(song.staves) and song.staves[j]['group'] == g and (g != 'piano' or song.staves[j]['voices'][0][0] == song.staves[i]['voices'][0][0]): j += 1
        if g == 'piano':
            up, lo = song.staves[i], song.staves[i + 1]; du, dl = directions(song, up), directions(song, lo); below = lambda d: d[2] == 'pedal' or any(re.search(r, str(d[3][0])) for r in c['below'])
            over = lambda d: d[2] == 'chord' or d[2] == 'words' and d[4] == 'above'; top = [d for d in du + dl if over(d)]; above = ''
            if top: defs.append(f'above{N(up["id"])} = {{\n{marks_ly(song, up, sorted(top, key=lambda d: d[:2]), True)}\n}}\n'); above = f'      \\new Voice = "{up["id"]}.top" \\above{N(up["id"])}\n'
            mid = [d for d in du + dl if not below(d) and not over(d)]; un = [d for d in du + dl if below(d)]
            defs.append(f'marks{N(up["id"])} = {{\n{marks_ly(song, up, sorted(mid, key=lambda d: d[:2]), False)}\n}}\n')
            body.append('  \\new PianoStaff \\with { connectArpeggios = ##t } <<\n' + staff(up, also=above) + f'    \\new Dynamics = "{up["id"]}.marks" \\marks{N(up["id"])}\n' + staff(lo) + '  >>\n')
            if un:
                defs.append(f'pedal{N(up["id"])} = {{\n{pedal_ly(song, up, un)}\n}}\n'); body[-1] = body[-1][:-5] + f'    \\new Dynamics = "{up["id"]}.pedal" \\with {{ \\override VerticalAxisGroup.staff-affinity = #UP \\override VerticalAxisGroup.nonstaff-relatedstaff-spacing = #\'((basic-distance . {c.get("pedal_gap", 7)}) (padding . -50)) }} \\pedal{N(up["id"])}\n  >>\n'
        else: body.append('  \\new ChoirStaff <<\n' + ''.join(staff(s) for s in song.staves[i:j]) + '  >>\n' if g != 'solo' else ''.join(staff(s) for s in song.staves[i:j]))
        i = j
    pages = furniture(song); notes, bars = places(song); x0 = min(s['x0'] for s in song.systems); x1 = x0 + max(s['x1'] - left_of(song, s) for s in song.systems)
    texts = [f'furniture{chr(65 + pg // 26)}{chr(65 + pg % 26)} = \\markup \\overlay {{\n  ' + '\n  '.join(m) + '\n}\n' for pg, m in pages.items()]
    fm = lambda d: ' '.join(f'({frac(m)} . {x:.4f})' for m, x in sorted(d.items()))
    sub = dict(SS=f'{ss:.4f}', GLYPHS=glyph_table(), NOTES=fm(notes), BARS=fm(bars), TRACE='#t' if trace else '#f',
               PW=c['page'][0], PH=c['page'][1], SERIF=c['serif'], X0=f'{x0:.2f}', WIDTH=f'{x1 - x0:.2f}', INDENT=f"{song.systems[0]['x0'] - x0:.2f}", FALLLINE='#t' if c.get('fall') == 'line' else '#f', FIRSTPAGE=song.systems[0]['page'] + 1, CLEFX=c['clef_x'], CLEFKEY=c['clef_key'], CLEFTIME=c['clef_time'],
               KEYTIME=c['key_time'], BARKEY=c['bar_key'], BARTIME=c['bar_time'], KEYSTEP=c['key_step'], HANG='#t' if c['hang'] else '#f', STAFFLINE=c['staff_line'], BARLINE=c['bar_line'], STEM=c['stem'], HAIRPIN=c['hairpin'], BRACE=outline('brace'), BRACEW=c['brace_w'], BRACEPAD=c['brace_pad'], BRACKETW=c['bracket_w'], BRACKETPAD=c['bracket_pad'], KEYEND=c['key_end'], TIMEEND=c['time_end'], THIN=c['thin_line'], EXTENDER=c['extender_line'], LEDGER=c['ledger_line'], LEDGERX=c['ledger_x'], DYNSCALE=c['dyn_scale'], FERMATA=c.get('fermata', 1), TUPLETSIZE=c['tuplet_size'], HYPHENS=c['hyphen_period'], HYPHENLEN=c['hyphen_length'], HYPHENLINE=(c['hyphen_line'] or 1.3 * c['staff_line']) / c['staff_line'], RESTART=c['extender_restart'])
    style = re.sub(r'@([A-Z0-9]+)@', lambda m: str(sub[m[1]]), open(os.path.join(HERE, 'style.ily')).read())
    fs = 6 * math.log2(c['lyric_size'] * 72.27 / 72 / (11 * (4 * ss * 72.27 / 72) / 20))
    if trace:                                                             # only the movable objects are inked
        style += '\n\\layout { \\context { \\Score ' + ' '.join(f'\\override {g}.transparent = ##t' for g in 'NoteHead Stem Flag Beam Dots Rest MultiMeasureRest Accidental Slur Tie StaffSymbol LedgerLineSpanner BarLine SpanBar Clef KeySignature TimeSignature SystemStartBar SystemStartBracket SystemStartBrace LyricExtender LyricHyphen TupletBracket TupletNumber Arpeggio BendAfter StemTremolo'.split()) + ' } }\n'
    style += f'\n\\layout {{ \\context {{ \\Lyrics \\override LyricText.font-size = #{fs:.4f}{' \\override LyricText.font-series = #(quote bold)' if c['lyric_bold'] else ''} }} }}\n' + ''.join(f'\\layout {{ {v} }}\n' for v in ([c['extra']] if isinstance(c['extra'], str) else []))
    ly = '\\version "2.26.0"\n' + style + open(os.path.join(HERE, 'readback.ily')).read() + '\n' + ''.join(texts) + '#(set! page-texts (list ' + ' '.join(f'(cons {pg} furniture{chr(65 + pg // 26)}{chr(65 + pg % 26)})' for pg in pages) + '))\n' + '\n'.join(defs) + '\n\\score {\n <<\n' + ''.join(body) + ' >>\n \\layout { }\n}\n'
    return ly, warn


def pedal_ly(song, st, dirs):
    out = []; by = {}
    for d in dirs: by.setdefault((d[0], d[1]), []).append(d)
    for mi, L in enumerate(song.lengths):
        toks, pos = [], F(0)
        for at in sorted(a for m, a in by if m == mi):
            if at > pos: toks.append(skip(at - pos)); pos = at
            for _, _, kind, pay, _ in by[(mi, at)]:
                i = oid('ped' if kind == 'pedal' else 'word', st['id'], song, mi, at, pay[0])
                z = song.c.get('pedal_scale', 1); P, U = f'\\smufl "keyboardPedalPed" #{z}', f'\\smufl "keyboardPedalUp" #{z}'
                m = {'start': P, 'stop': U, 'change': P if song.c.get('pedal_change') == 'ped' else f'\\concat {{ \\general-align #X #RIGHT {U} \\hspace #0.3 {P} }}'}[pay[0]] if kind == 'pedal' else f'\\bpsize #{song.c.get("pedal_words", song.c["words_size"])} \\italic {q(typeset(pay[0]))}'
                toks.append(f'<>-\\tweak details.id {tag(i)} ' + ('-' + shift(song, i) if shift(song, i) else '') + f'_\\markup {m}')
        if pos < L: toks.append(skip(L - pos))
        out.append('  ' + ' '.join(toks) + f' | % {song.numbers[mi]}')
    return '\n'.join(out)


def lily(song, out, trace):
    ly, warn = build(song, trace); src = out + '.ly'; open(src, 'w').write(ly)
    r = subprocess.run(['lilypond', '-dno-point-and-click', '-o', out, src], capture_output=True, text=True, cwd=os.path.dirname(out))
    log = r.stdout + r.stderr; open(out + '.log', 'w').write(log)
    return r.returncode, warn, [l for l in log.splitlines() if re.search('warning|rror:', l)]


def staff_tops(pdf, ss):
    """per page, the top line of every staff in the PDF, in points from the top (from LilyPond's staff lines: long level strokes)"""
    import pdfplumber
    out = []
    with pdfplumber.open(pdf) as d:
        for pg in d.pages:
            ys = sorted({round(l['top'], 2) for l in pg.lines + pg.rects if l['width'] > 300 and abs(l['height']) < 1.2})
            tops, i = [], 0                                      # five lines a staff space apart; a hairpin or a held word's line is not a staff
            for y in ys:
                if tops and y < tops[-1] + 4 * ss + .5: continue
                if all(any(abs(y + k * ss - z) < .12 for z in ys) for k in range(1, 5)): tops.append(y)
            out.append(tops)
    return out


def run(song, out, trace=False):
    """engraved until every staff lies on its place on the page (LilyPond counts a system's offset from its highest ink, so it is measured)"""
    if trace:                                                             # placed first with its staves showing, then drawn without them
        r = run(song, os.path.join(os.path.dirname(out), 'score')); return r if r[0] else lily(song, out, True)
    song.yfix = {}
    for turn in range(5):
        code, warn, bad = lily(song, out, False)
        if code: return code, warn, bad
        tops = staff_tops(out + '.pdf', song.ss); worst = 0; p0 = song.systems[0]['page']; seen = {}; short = False
        for s in song.systems:
            pg = s['page'] - p0; i = seen.get(pg, 0); seen[pg] = i + len(s['show']); got = tops[pg][i:i + len(s['show'])]
            if len(got) != len(s['show']) and not turn: short = True; break                     # the first guess ran off the page: again, higher
            if len(got) != len(s['show']): return 1, warn, bad + [f"page {pg + 1}: {len(tops[pg])} staves drawn, {sum(len(x['show']) for x in song.systems if x['page'] == s['page'])} wanted"]
            s['drawn'] = got; d = s['staves'][0][0] - got[0]; worst = max(worst, abs(d)); song.yfix[s['first']] = song.yfix.get(s['first'], 0) + d
        if short: song.yfix = {s['first']: -30 for s in song.systems}; continue
        if worst < 0.06: break
    off = [abs((a[0] - s['staves'][0][0]) - (b - s['drawn'][0])) for s in song.systems for a, b in zip(s['staves'], s['drawn'])]
    print(f'{turn + 1} passes; systems within {worst:.2f} pt of their place, staves within {max(off):.2f} pt')
    print('\n'.join(song.unheld), end='\n' if song.unheld else '')
    return code, warn, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--trace', action='store_true'); a = ap.parse_args()
    s = Song(a.config); os.makedirs(os.path.join(s.dir, 'ly'), exist_ok=True); code, warn, bad = run(s, os.path.join(s.dir, 'ly', 'trace' if a.trace else 'score'), a.trace)
    print(f'lilypond exit {code}; {len(bad)} warnings'); print('\n'.join(warn + bad[:25]))


if __name__ == '__main__': main()
