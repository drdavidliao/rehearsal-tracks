"""A carol's transcription (`carol.txt` in its song folder) read into one model, with the checks a transcription must pass.

The file is chorale score text (chorale/scoretext.py) for the voice blocks [S] [A] [T] [B] (any of them, top to bottom),
words in blocks [V1] [V2] ..., one per verse and refrain, and @ lines for what is printed around the notes:

    @title A Carol
    @credit words by ...              any number, as printed
    @source PAGE MD5 PATH             the PDF it was read from: its page (1-based), checksum and path
    @key -2                           fifths
    @meter 6/8
    @verses 3                         how many verse blocks; a refrain is [R] with its own bars (below)

Words: one token per note of the top voice, in order, per bar. `_` is a note that carries on the syllable before; a
syllable ending `-` is joined to the next. A rest takes no token. A refrain, if the carol has one sung after each verse,
is written as bars of its own after the verse's, with its words in [VR]; `@refrain FROM-TO` names its bars.

Nothing here knows any carol.
"""
import os, re, sys
from fractions import Fraction as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from chorale import scoretext

VOICES = ['S', 'A', 'T', 'B']


class Carol:
    def __init__(self, folder):
        self.folder = folder
        path = os.path.join(folder, 'carol.txt')
        self.meta = {'credit': []}
        body = []
        for line in open(path, encoding='utf-8'):
            s = line.strip()
            m = re.match(r'@(\w+)\s+(.*)', s)
            if m and not re.match(r'@[A-Z_0-9]+\s*=', s):
                k, v = m.groups()
                if k == 'credit': self.meta['credit'].append(v)
                else: self.meta[k] = v
            else:
                body.append(line)
        self.title = self.meta['title']
        self.fifths = int(self.meta.get('key', 0))
        num, den = map(int, self.meta['meter'].split('/'))
        self.meter = (num, den)
        self.bar_len = F(num * 4, den)                      # in quarters
        tmp = path + '.body'
        open(tmp, 'w', encoding='utf-8').write(''.join(body))
        try:
            raw, _ = scoretext.read_raw(tmp)
            word_blocks = {b: bars for b, bars in raw.items() if re.fullmatch(r'V\w+', b)}
            for b in word_blocks: del raw[b]
            with open(tmp, 'w', encoding='utf-8') as fh:
                for b, bars in raw.items():
                    fh.write(f'[{b}]\n' + ''.join(f'{n}: {t}\n' for n, t in bars.items()))
            blocks = scoretext.parse_score(tmp, beats=self.bar_len)
        finally:
            os.remove(tmp)
        self.voices = [v for v in VOICES if v in blocks]
        self.notes = {v: blocks[v] for v in self.voices}
        for v in self.voices:
            scoretext.link_ties([e for b in sorted(self.notes[v]) for e in self.notes[v][b]])
        self.bars = sorted(self.notes[self.voices[0]])
        self.words = {b[1:]: {n: t.split() for n, t in bars.items()} for b, bars in word_blocks.items()}
        self.verses = [str(i) for i in range(1, int(self.meta.get('verses', 1)) + 1)]
        self.refrain = None
        if 'refrain' in self.meta:
            a, b = map(int, self.meta['refrain'].split('-'))
            self.refrain = list(range(a, b + 1))

    def verse_bars(self):
        return [b for b in self.bars if not self.refrain or b not in self.refrain]

    def errors(self):
        """every way the transcription contradicts itself: bar lengths, words against notes"""
        errs = []
        for v in self.voices:
            if sorted(self.notes[v]) != self.bars:
                errs.append(f'[{v}] has bars {sorted(self.notes[v])}, not {self.bars}')
            for b, evs in self.notes[v].items():
                tot = sum(e['dur'] for e in evs)
                # a first bar may be a pickup: its length is whatever the last bar lacks
                if tot != self.bar_len and b not in (self.bars[0], self.bars[-1]):
                    errs.append(f'[{v}] bar {b}: {tot} quarters, not {self.bar_len}')
        top = self.voices[0]
        for wb, bars in self.words.items():
            want = self.refrain if wb == 'R' else self.verse_bars()
            if sorted(bars) != sorted(want):
                errs.append(f'[V{wb}] has bars {sorted(bars)}, not {want}')
            for b, toks in bars.items():
                sung = [e for e in self.notes[top].get(b, []) if e['pitches']]
                if len(toks) != len(sung):
                    errs.append(f'[V{wb}] bar {b}: {len(toks)} words for {len(sung)} notes')
        return errs

    def syllables(self, verse):
        """-> {bar: [lyric dict or None per note of the top voice, rests included as None]}, words joined across bars"""
        out, open_word = {}, False
        bars = self.refrain if verse == 'R' else self.verse_bars()
        for b in bars:
            toks = iter(self.words[verse][b])
            row = []
            for e in self.notes[self.voices[0]][b]:
                if not e['pitches']:
                    row.append(None); continue
                t = next(toks)
                if t == '_':
                    row.append(None); continue
                joins = t.endswith('-')
                text = t.rstrip('-') if len(t) > 1 else t
                syl = ('middle' if joins else 'end') if open_word else ('begin' if joins else 'single')
                row.append({'text': text, 'syllabic': syl})
                open_word = joins
            out[b] = row
        return out
