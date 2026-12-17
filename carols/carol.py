"""A carol's transcription (`carol.txt` in its song folder) read into one model, with the checks a transcription must pass.

The file is chorale score text (chorale/scoretext.py) for the voice blocks [S] [A] [T] [B] (any of them, top to bottom),
words in blocks [V1] [V2] ... and [VR], and @ lines for what is printed around the notes:

    @title A Carol
    @credit words by ...              any number, as printed
    @source PAGES MD5 PATH            the PDF it was read from: its page or pages (1-based, `19` or `19-20`), checksum, path
    @key -2                           fifths, and for a change, the bar it starts at: `@key 17 -3`
    @meter 6/8                        and for a change, the bar it starts at: `@meter 8 2/2`
    @staves G:S G:A G F               the staves of a system on the page, top to bottom: clef, and the voices printed
                                      on it (none: a staff not transcribed, as a piano's); default `G:SA F:TB`. A voice
                                      is named by a capital and any digits: `G:S1S2 G:A`
    @show S A                         the voices drawn on the slides' staff (default the melody alone): two are drawn as
                                      one voice where they sing the same, as chords where they move together, else stems
                                      up and down. More staves, top down, with `|`, each with its clef if not treble
                                      (G, G8, F): `@show D | S A`, `@show G8:T1 T2 | F:B1 B2`
    @melody M                         the voice that carries the tune and the [V1] words (default the top voice); it may
                                      be a voice of its own made of other voices' bars (`[M]` with `5: &S1`)
    @direction 9 (Spoken)             words printed in the music, at a bar and quarters into it (`9+3.5`): shown in
                                      italics under the staff, and hidden with the lyrics
    @mark POS KIND [VOICES] [above|below] [-> POS] [TEXT]
                                      a mark printed in the music, at a bar and quarters into it (`9+1.5`), one line
                                      each: `tempo` (its words, metronome mark and all: `@mark 1 tempo Brightly
                                      (♩ = 138)`), `reh` (a rehearsal letter or number: `@mark 9 reh A`), `dyn` (a
                                      dynamic, on the staff of the voices named: `@mark 12+2 dyn T1 T2 mf`), `cresc` and
                                      `dim` (a hairpin, to where it ends: `@mark 20 cresc B1 B2 -> 21+3`; the word
                                      "cresc." is `text`), `text` (staff text in italics: `@mark 40 text rit.`) and
                                      `textup` (upright). Above the staff unless `below`, as printed. Fermatas,
                                      articulations and a cautionary accidental go on the note: `G4q{fermata}`,
                                      `{acc}` `{stacc}` `{ten}` `{marc}`, `{caut}` (the accidental printed, in parentheses);
                                      a dashed slur (a verse holds a syllable there, the others don't) is `{dslur}` on
                                      the note it starts on, with `(` and `)` as for any slur
    @verses 3                         how many verse blocks
    @refrain 9-16                     bars sung after every verse with the same words each time, in [VR] (optional)
    @page-differs 18:2 WHY            a misprint read as meant (bar, staff 1 treble or 2 bass): check_heads reports it
                                      apart, with WHY, rather than as an error
    @sung-not-printed 8, 12           bars where words printed once (under one verse) are written into every verse that
                                      sings them; check_words then asks only that each printed line is part of ours

Bars are numbered as printed in order, every printed bar once: a pickup is bar 0 (its length is what it holds), a
first and second ending are bars of their own, and a bar a double bar splits in two (a verse's last note, then the
pickup into a refrain) is two short bars, each holding what is printed in it. Where a passage repeats, `@verse` and `@refrain` give the bars in the
order they're sung, commas between runs:

    @refrain 9-12, 13, 9-12, 14       the refrain twice, its first ending (13) the first time, its second (14) the second

A bar's second time through is written with a prime (`9'`), its third with two. Without @verse, a verse is every bar
not in the refrain, in order.

Chords printed in the score go in a [CHORDS] block, a bar per line, each symbol as printed with the quarters into the
bar it sounds at (none: the bar's start): `12: G D7@2 Em@3.5`. Without the block, build.py works chords
out from the four-part harmony.

Words: one token per note of the top voice, in order, per bar as sung (`9:`, and `9':` for its second time through
when the words differ; a repeat with the same words may leave the primed bar out and it takes the first time's). `_` is
a note that carries on the syllable before; a syllable ending `-` is joined to the next. A rest takes no token. Words
that are the same in every verse and printed once (a refrain) go in [VR] with `@refrain`; a refrain whose words change
from verse to verse is part of the verse.

Where another voice sings other words or another rhythm, its words go in a block of their own, `[V1 A]`, for the bars
where they differ; elsewhere it sings the top voice's words, which must then fit its notes.

Nothing here knows any carol.
"""
import os, re, sys
from fractions import Fraction as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from chorale import scoretext

VOICES = ['S', 'A', 'T', 'B']
MARK_KINDS = ('tempo', 'reh', 'dyn', 'cresc', 'dim', 'text', 'textup')
NOTE_FLAGS = {'fermata', 'acc', 'stacc', 'ten', 'marc', 'caut', 'dslur'}


class Carol:
    def __init__(self, folder):
        self.folder = folder
        path = os.path.join(folder, 'carol.txt')
        self.meta = {'credit': []}
        body = []
        for line in open(path, encoding='utf-8'):
            s = line.strip()
            m = re.match(r'@([\w-]+)\s+(.*)', s)
            if m and not re.match(r'@[A-Z_0-9]+\s*=', s):
                k, v = m.groups()
                if k == 'credit': self.meta['credit'].append(v)
                elif k == 'meter': self.meta.setdefault('meters', []).append(v)
                elif k == 'key': self.meta.setdefault('keys', []).append(v)
                elif k == 'direction': self.meta.setdefault('directions', []).append(v)
                elif k == 'mark': self.meta.setdefault('marks', []).append(v)
                else: self.meta[k] = v
            else:
                body.append(line)
        self.title = self.meta['title']
        # the key, and any change: `@key 2`, then `@key 17 -3` from bar 17 on
        self.key_changes = []
        for spec in self.meta.get('keys', ['0']):
            parts = spec.split()
            self.key_changes.append((int(parts[0]) if len(parts) > 1 else None, int(parts[-1])))
        self.fifths = self.key_changes[0][1]                # the key the song starts in
        self.directions = []                                 # (bar, quarters into it, text)
        for spec in self.meta.get('directions', []):
            where, text = spec.split(None, 1)
            bar, _, at = where.partition('+')
            self.directions.append((int(bar), F(at or 0), text))
        # marks printed in the music (`@mark`): tempo, rehearsal marks, dynamics, hairpins, staff text
        self.marks = []
        for spec in self.meta.get('marks', []):
            toks = spec.split()
            where, kind, rest = toks[0], toks[1] if len(toks) > 1 else '', toks[2:]
            bar, _, at = where.partition('+')
            mk = {'bar': int(bar), 'at': F(at or 0), 'kind': kind, 'voices': [], 'place': 'above', 'end': None,
                  'text': '', 'spec': spec}
            while rest:
                t = rest[0]
                if kind not in ('tempo', 'reh') and re.fullmatch(r'[A-Z]\d*', t) and not mk['text']:
                    mk['voices'].append(t)
                elif t in ('above', 'below') and not mk['text']:
                    mk['place'] = t
                elif t == '->' and len(rest) > 1:
                    b2, _, a2 = rest[1].partition('+')
                    mk['end'] = (int(b2), F(a2 or 0)); rest = rest[1:]
                else:
                    mk['text'] = ' '.join(rest); break
                rest = rest[1:]
            self.marks.append(mk)
        # a voice is a capital and any digits: `G:SA`, `G:S1S2`, `G8:T1T2`
        self.staves = [(st.split(':')[0], re.findall(r'[A-Z]\d*', st.split(':')[1]) if ':' in st else [])
                       for st in self.meta.get('staves', 'G:SA F:TB').split()]
        # the meter, and any change: `@meter 6/8`, then `@meter 8 2/2` from bar 8 on
        self.meter_changes = []
        for spec in self.meta['meters']:
            parts = spec.split()
            frm = int(parts[0]) if len(parts) > 1 else None
            num, den = map(int, parts[-1].split('/'))
            self.meter_changes.append((frm, (num, den)))
        self.meter = self.meter_changes[0][1]              # the meter the song starts in
        self.bar_len = F(self.meter[0] * 4, self.meter[1])  # in quarters, at the start
        # the word blocks are read here, as their bars may carry primes; the rest is score text
        word_blocks, notes_text, cur, chord_lines = {}, [], None, []
        for line in body:
            s = line.split('#', 1)[0].strip() if not line.strip().startswith('#') else ''
            m = re.fullmatch(r'\[(\w+)(?: (\w+))?\]', s)
            if m:
                cur = m.group(1) + (' ' + m.group(2) if m.group(2) else '')
                if re.fullmatch(r'V\w+( \w+)?', cur):
                    word_blocks[cur] = {}
                    continue
                if cur == 'CHORDS':
                    continue
            if cur in word_blocks:
                if s:
                    k, _, v = s.partition(':')
                    word_blocks[cur][k.strip()] = v.split()
                continue
            if cur == 'CHORDS':
                # a sharp is no comment here: a comment starts a line or follows a space
                s = re.sub(r'(^|\s)#.*', '', line).strip()
                if s: chord_lines.append(s)
                continue
            notes_text.append(line)
        # printed chord symbols: `12: G D7@2`, in the order printed
        self.printed_chords = None
        if chord_lines:
            self.printed_chords = []
            for s in chord_lines:
                k, _, v = s.partition(':')
                for tok in v.split():
                    sym, _, at = tok.partition('@')
                    self.printed_chords.append({'bar': int(k), 'at': F(at) if at else F(0), 'symbol': sym})
        tmp = path + '.body'
        open(tmp, 'w', encoding='utf-8').write(''.join(notes_text))
        try:
            blocks = scoretext.parse_score(tmp, beats=self.bar_len)
        finally:
            os.remove(tmp)
        # the voices: in the order the page's staves hold them, then any other (a melody made of their bars), else S A T B
        order = [v for _, vs in self.staves for v in vs]
        self.voices = [v for v in order if v in blocks] + [v for v in blocks if v not in order and v not in VOICES] \
            + [v for v in VOICES if v in blocks and v not in order]
        self.notes = {v: blocks[v] for v in self.voices}
        for v in self.voices:
            scoretext.link_ties([e for b in sorted(self.notes[v]) for e in self.notes[v][b]])
        self.bars = sorted(self.notes[self.voices[0]])
        # a cautionary accidental is the note's own, not its chord's: it stays with its pitch when two parts' notes are
        # drawn as one chord
        for v in self.voices:
            for evs in self.notes[v].values():
                for e in evs:
                    if 'caut' in e.get('flags', ()):
                        e['pitches'] = [dict(p, caut=True) for p in e['pitches']]
        self.words = {b[1:]: bars for b, bars in word_blocks.items() if ' ' not in b}
        # another voice's own words, where they differ from the top voice's: {(verse, voice): {occ: tokens}}
        self.part_words = {tuple(b[1:].split()): bars for b, bars in word_blocks.items() if ' ' in b}
        self.melody = self.meta.get('melody', self.voices[0])
        # the slides' staves: [(clef, [voices])], top down
        self.show_staves = []
        for part in self.meta.get('show', self.melody).split('|'):
            toks = part.split()
            clef = 'G'
            if toks and ':' in toks[0]:
                clef, toks[0] = toks[0].split(':', 1)
            self.show_staves.append((clef, toks))
        self.show = [v for _, vs in self.show_staves for v in vs]
        self.verses = [str(i) for i in range(1, int(self.meta.get('verses', 1)) + 1)]
        # the sections as sung: occurrence ids, a bar's number with a prime for each time through before
        self.sections = {}
        if 'refrain' in self.meta:
            self.sections['R'] = occurrences(self.meta['refrain'])
        refrain_bars = {bar_of(o) for o in self.sections.get('R', [])}
        self.sections['V'] = occurrences(self.meta['verse']) if 'verse' in self.meta else \
            [str(b) for b in self.bars if b not in refrain_bars]
        self.refrain = sorted(refrain_bars) or None

    def meter_at(self, bar):
        """the meter a printed bar is in"""
        m = self.meter
        for frm, mt in self.meter_changes:
            if frm is None or bar >= frm:
                m = mt
        return m

    def key_at(self, bar):
        """the key (fifths) a printed bar is in"""
        k = self.fifths
        for frm, f in self.key_changes:
            if frm is None or bar >= frm:
                k = f
        return k

    def bar_len_at(self, bar):
        num, den = self.meter_at(bar)
        return F(num * 4, den)

    def section_of(self, verse):
        return 'R' if verse == 'R' else 'V'

    def verse_bars(self):
        return [bar_of(o) for o in self.sections['V']]

    def words_at(self, verse, occ):
        """the word tokens of a bar as sung: its own, or for a repeat written without its own, the first time's"""
        w = self.words[verse]
        return w.get(occ, w.get(str(bar_of(occ))))

    def errors(self):
        """every way the transcription contradicts itself: bar lengths, words against notes"""
        errs = []
        for v in self.voices:
            if sorted(self.notes[v]) != self.bars:
                errs.append(f'[{v}] has bars {sorted(self.notes[v])}, not {self.bars}')
            length = {b: sum(e['dur'] for e in evs) for b, evs in self.notes[v].items()}
            for b, tot in length.items():
                # a first bar may be a pickup and the last bar short; inside the song, a bar a double bar splits in two
                # (the end of a verse and the pickup into a refrain) is two short bars that together make one
                full = self.bar_len_at(b)
                if tot == full or b in (self.bars[0], self.bars[-1]):
                    continue
                i = self.bars.index(b)
                pair = [self.bars[j] for j in (i - 1, i + 1) if 0 <= j < len(self.bars)]
                if any(length.get(o, 0) + tot == full and length.get(o) != self.bar_len_at(o) for o in pair):
                    continue
                errs.append(f'[{v}] bar {b}: {tot} quarters, not {full}')
        for mk in self.marks:
            where = f"@mark {mk['spec']}"
            if mk['kind'] not in MARK_KINDS:
                errs.append(f"{where}: no such kind (one of {', '.join(MARK_KINDS)})")
            if mk['bar'] not in self.bars:
                errs.append(f'{where}: no bar {mk["bar"]}')
            elif not 0 <= mk['at'] < self.bar_len_at(mk['bar']) + (1 if mk['bar'] == self.bars[0] else 0):
                errs.append(f'{where}: beat outside the bar')
            for v in mk['voices']:
                if v not in self.notes:
                    errs.append(f'{where}: no voice {v}')
            if mk['kind'] in ('cresc', 'dim') and (not mk['end'] or mk['end'][0] not in self.bars):
                errs.append(f'{where}: a hairpin needs `-> BAR[+Q]` where it ends')
            if mk['kind'] in ('tempo', 'reh', 'dyn', 'text', 'textup') and not mk['text']:
                errs.append(f'{where}: no text')
        for v in self.voices:
            for b, evs in self.notes[v].items():
                for e in evs:
                    bad = e.get('flags', set()) - NOTE_FLAGS
                    if bad:
                        errs.append(f'[{v}] bar {b}: unknown flag {sorted(bad)} (one of {", ".join(sorted(NOTE_FLAGS))})')
        top = self.melody
        for o in [o for s in self.sections.values() for o in s]:
            if bar_of(o) not in self.bars:
                errs.append(f'@verse/@refrain names bar {o}, which isn\'t transcribed')
        want_blocks = set(self.verses) | ({'R'} if 'R' in self.sections else set())
        if set(self.words) != want_blocks:
            errs.append(f'word blocks {sorted("V" + w for w in self.words)}, not {sorted("V" + w for w in want_blocks)}')
        for wb, bars in self.words.items():
            occs = self.sections.get(self.section_of(wb), [])
            firsts = {o for o in occs if "'" not in o}
            if not firsts <= set(bars):
                errs.append(f'[V{wb}] lacks bars {sorted(firsts - set(bars), key=bar_of)}')
            extra = set(bars) - set(occs)
            if extra:
                errs.append(f'[V{wb}] has bars not sung in its section: {sorted(extra, key=bar_of)}')
            for o, toks in bars.items():
                sung = [e for e in self.notes[top].get(bar_of(o), []) if e['pitches']]
                if len(toks) != len(sung):
                    errs.append(f'[V{wb}] bar {o}: {len(toks)} words for {len(sung)} notes')
        # every other voice drawn: its own words where it has them, else the top voice's, which must fit its notes
        for v in [v for v in self.show if v != self.melody]:
            for wb in self.words:
                own = self.part_words.get((wb, v), {})
                for o in self.sections.get(self.section_of(wb), []):
                    sung = [e for e in self.notes[v].get(bar_of(o), []) if e['pitches']]
                    toks = own.get(o, own.get(str(bar_of(o))))
                    if toks is None:
                        toks = self.words_at(wb, o) or []
                        if sung and len(toks) != len(sung):
                            errs.append(f'[V{wb} {v}] bar {o}: sings {len(sung)} notes to the top voice\'s {len(toks)} '
                                        f'words; give it its own')
                    elif len(toks) != len(sung):
                        errs.append(f'[V{wb} {v}] bar {o}: {len(toks)} words for {len(sung)} notes')
        if self.printed_chords is not None:
            for c in self.printed_chords:
                if c['bar'] not in self.bars:
                    errs.append(f'[CHORDS] bar {c["bar"]} isn\'t transcribed')
                elif c['at'] >= self.bar_len_at(c['bar']) and c['bar'] != self.bars[-1]:
                    errs.append(f'[CHORDS] bar {c["bar"]}: {c["symbol"]} at {c["at"]} is past the bar')
        return errs

    def part_words_at(self, verse, voice, occ):
        """a voice's word tokens for a bar: its own where it has them, else the top voice's"""
        if voice == self.melody:
            return self.words_at(verse, occ)
        own = self.part_words.get((verse, voice), {})
        toks = own.get(occ, own.get(str(bar_of(occ))))
        return toks if toks is not None else self.words_at(verse, occ)

    def syllables(self, verse, voice=None):
        """-> {occurrence: [lyric dict or None per note of the voice (the top one by default), rests as None]}, in the
        order sung, words joined across bars, each syllable with its extender line decided (`extend`) and the notes it
        is held over (`held`)"""
        voice = voice or self.melody
        out = self._syllables(verse, voice)
        lined = self._tie_lines()
        for s, held, tie_only, fig in self._holds(voice, out):
            s['held'] = len(held)                # notes it is held over: its extender ends on the last
            s['tie_only'] = bool(held) and tie_only
            # SKILL.md 2.5: held over moving notes, a line (even where the page prints a hyphen or nothing); a syllable
            # inside a word held only by a tie keeps its hyphen; a word end held only by a tie takes the page's line
            # (`seen_`), or one where most of the same word on the same figure prints one (the engraver dropped it)
            if not held:
                s['extend'] = False
            elif not tie_only:
                s['extend'] = True
            elif s['syllabic'] in ('begin', 'middle'):
                s['extend'] = False
            else:
                got = lined.get(fig, [])
                s['extend'] = s['printed_line'] or (bool(got) and sum(got) * 2 > len(got))
                s['by_majority'] = s['extend'] and not s['printed_line']
        return out

    def _syllables(self, verse, voice):
        out, open_word = {}, False
        for o in self.sections[self.section_of(verse)]:
            toks = iter(self.part_words_at(verse, voice, o) or [])
            row = []
            for e in self.notes[voice][bar_of(o)]:
                if not e['pitches']:
                    row.append(None); continue
                t = next(toks)
                if t == '_':
                    row.append(None); continue
                # `seen_`: the page prints an extender line after it
                printed = len(t) > 1 and t.endswith('_')
                t = t[:-1] if printed else t
                joins = t.endswith('-')
                text = t.rstrip('-') if len(t) > 1 else t
                syl = ('middle' if joins else 'end') if open_word else ('begin' if joins else 'single')
                row.append({'text': text, 'syllabic': syl, 'printed_line': printed})
                open_word = joins
            out[o] = row
        return out

    def _holds(self, voice, out):
        """-> [(syllable, the notes it is held over, held only by a tie?, its figure: word, note value, length held)]"""
        flat = [(e, s) for o in out for e, s in zip(self.notes[voice][bar_of(o)], out[o])]
        res = []
        for i, (e, s) in enumerate(flat):
            if not s:
                continue
            held = []
            for f, t in flat[i + 1:]:
                if not f['pitches'] or t:
                    break
                held.append(f)
            tie_only = all(all(p.get('tie_stop') for p in h['pitches']) for h in held)
            res.append((s, held, tie_only, (s['text'], e['dur'], sum(h['dur'] for h in held))))
        return res

    def _tie_lines(self):
        """{figure: [printed line?, ...]} for every word end held only by a tie, in every verse and part with words"""
        if getattr(self, '_lined', None) is None:
            self._lined = {}
            voices = {self.melody} | {v for (_, v) in self.part_words}
            for verse in self.words:
                for v in voices:
                    for s, held, tie_only, fig in self._holds(v, self._syllables(verse, v)):
                        if held and tie_only and s['syllabic'] in ('single', 'end'):
                            self._lined.setdefault(fig, []).append(s['printed_line'])
        return self._lined

    def unison(self, occ):
        """every voice shown sings this bar as one, same notes at the same pitch, on a song shown on more than one
        staff: the slides draw such a line on the melody's staff alone, marked Tutti"""
        from chorale.events import pname
        if len(getattr(self, 'show_staves', [])) < 2:
            return False
        sig = lambda v: [(e['dur'], sorted(pname(p) for p in e['pitches'])) for e in self.notes_at(v, occ)]
        first = sig(self.show[0])
        return any(p for _, p in first) and all(sig(v) == first for v in self.show[1:])

    def notes_at(self, voice, occ):
        return self.notes[voice][bar_of(occ)]


def bar_of(occ):
    """the printed bar an occurrence id names: '9' and \"9'\" are both bar 9"""
    return int(str(occ).rstrip("'"))


def occurrences(spec):
    """'9-12, 13, 9-12, 14' -> ['9', '10', '11', '12', '13', "9'", "10'", "11'", "12'", '14']"""
    out, seen = [], {}
    for part in spec.split(','):
        part = part.strip()
        if not part: continue
        a, _, b = part.partition('-')
        for bar in range(int(a), int(b or a) + 1):
            k = seen.get(bar, 0)
            out.append(str(bar) + "'" * k)
            seen[bar] = k + 1
    return out
