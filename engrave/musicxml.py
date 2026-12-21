"""A MusicXML part read into events, with everything that is printed (for engrave.py and check.py). Positions and lengths are Fractions of a quarter."""
from fractions import Fraction as F

TYPES = {'whole': 1, 'half': 2, 'quarter': 4, 'eighth': 8, '16th': 16, '32nd': 32, '64th': 64}
CLEF = {('G', '2', 0): 'treble', ('G', '2', -1): 'treble_8', ('G', '2', 1): 'treble^8', ('F', '4', 0): 'bass', ('F', '4', -1): 'bass_8'}

MIDLINE = {'treble': 34, 'treble_8': 27, 'treble^8': 41, 'bass': 22, 'bass_8': 15}      # the note on the middle line, in steps from c0


class Ev:
    """a note, chord or rest: pos dur rest mrest hidden pitches type dots stem beam slurs arts tuplet start/stop, lyrics {verse: (text, syllabic, extend)}"""
    def __init__(self, **k): self.__dict__.update(k)

    @property
    def sung(self): return bool(self.lyrics) or self.__dict__.get('shared', False)      # a syllable starts here, printed on this staff or not

    @property
    def end(self): return self.pos + self.dur


def text_of(x): return ''.join(x.itertext())


def parse(part):
    """voices {(staff, voice): [bar -> [Ev]]}; dirs [(bar, pos, staff, placement, kind, payload)]; attrs [(bar, pos, kind, staff, value)];
    ends {bar: [barline facts]}; lengths; numbers (the bars' printed numbers)"""
    ms = part.findall('measure'); nb = len(ms); voices, dirs, attrs, ends, lengths, div = {}, [], [], {}, [], 24
    for mi, m in enumerate(ms):
        pos = mx = F(0); lastnote = None
        for el in m:
            t = el.tag
            if t == 'attributes':
                div = int(el.findtext('divisions') or div)
                for k in el.findall('key'): attrs.append((mi, pos, 'key', k.get('number'), int(k.findtext('fifths'))))
                for k in el.findall('time'): attrs.append((mi, pos, 'time', None, (k.findtext('beats'), k.findtext('beat-type'), k.get('symbol'))))
                for k in el.findall('clef'): attrs.append((mi, pos, 'clef', k.get('number') or '1', CLEF[(k.findtext('sign'), k.findtext('line'), int(k.findtext('clef-octave-change') or 0))]))
            elif t == 'backup': pos -= F(int(el.findtext('duration')), div)
            elif t == 'forward': pos += F(int(el.findtext('duration')), div); mx = max(mx, pos)
            elif t == 'barline':
                e = ends.setdefault(mi, [])
                r, n = el.find('repeat'), el.find('ending')
                e.append(dict(loc=el.get('location') or 'right', style=el.findtext('bar-style'), repeat=r.get('direction') if r is not None else None,
                              ending=(n.get('type'), n.get('number'), (n.text or '').strip()) if n is not None else None, fermata=el.find('fermata') is not None))
            elif t == 'harmony':
                dirs.append((mi, pos + F(int(el.findtext('offset') or 0), div), el.findtext('staff') or '1', 'above', 'chord', el))
            elif t == 'direction':
                at = pos + F(int(el.findtext('offset') or 0), div); st = el.findtext('staff') or '1'; pl = el.get('placement')
                metro = el.find('direction-type/metronome')
                for x in el.findall('direction-type/*'):
                    k = x.tag
                    if k == 'dynamics':
                        for d in x: dirs.append((mi, at, st, pl, 'dyn', d.text if d.tag == 'other-dynamics' else d.tag))
                    elif k == 'wedge': dirs.append((mi, at, st, pl, 'wedge', (x.get('type'), x.get('number') or '1')))
                    elif k == 'rehearsal': dirs.append((mi, at, st, pl, 'mark', text_of(x).strip()))
                    elif k == 'metronome':
                        dirs.append((mi, at, st, pl, 'metro', ([(u.text, 0) for u in x.findall('beat-unit')], len(x.findall('beat-unit-dot')), x.findtext('per-minute'), x.get('parentheses') == 'yes')))
                    elif k == 'words' and text_of(x).strip():
                        dirs.append((mi, at, st, pl, 'tempo' if metro is not None else 'words', (text_of(x).strip(), x.get('font-style'), x.get('font-weight'))))
                    elif k in ('segno', 'coda'): dirs.append((mi, at, st, pl, k, ''))
                    elif k in ('octave-shift', 'pedal', 'bracket', 'dashes'): dirs.append((mi, at, st, pl, k, (x.get('type'), x.get('size'))))
            elif t == 'note':
                key = (el.findtext('staff') or '1', el.findtext('voice') or '1')
                bars = voices.setdefault(key, [[] for _ in range(nb)])
                p = el.find('pitch') if el.find('pitch') is not None else el.find('unpitched'); pitch = None; no = el.find('notations'); nh = el.find('notehead')
                if p is not None:
                    un = p.tag == 'unpitched'; acc = el.find('accidental')
                    pitch = dict(step=p.findtext('display-step' if un else 'step').lower(), alter=int(float(p.findtext('alter') or 0)), octave=int(p.findtext('display-octave' if un else 'octave')),
                                 tie_side=next((x.get('orientation') for x in el.findall('notations/tied') if x.get('type') == 'start'), None), tie=any(x.get('type') == 'start' for x in el.findall('notations/tied')) or (no is None and any(x.get('type') == 'start' for x in el.findall('tie'))),
                                 acc=acc.text if acc is not None else None, paren=(acc is not None and acc.get('parentheses') == 'yes') or (nh is not None and nh.get('parentheses') == 'yes'),
                                 head=nh.text if nh is not None else None)
                small = el.find('cue') is not None or (el.find('type') is not None and el.find('type').get('size') == 'cue')
                if pitch: pitch['small'] = small                                         # an octave added below in small notes shares its stem with full-sized ones
                if el.find('chord') is not None:
                    ev = lastnote; ev.pitches.append(pitch); ev.cue = ev.cue and small
                else:
                    gr = el.find('grace'); d = F(0) if gr is not None else F(int(el.findtext('duration')), div); r = el.find('rest'); tm = el.find('time-modification')
                    ev = Ev(bar=mi, pos=pos, dur=d, rest=r is not None, mrest=r is not None and r.get('measure') == 'yes', hidden=el.get('print-object') == 'no',
                            grace=None if gr is None else ('slash' if gr.get('slash') == 'yes' else 'plain'), pitches=[pitch] if pitch else [], type=el.findtext('type'), dots=len(el.findall('dot')),
                            stem=el.findtext('stem'), beam=el.findtext("beam[@number='1']"), beams=[b.text for b in el.findall('beam')], tmod=(int(tm.findtext('actual-notes')), int(tm.findtext('normal-notes'))) if tm is not None else None,
                            cue=small, slurs=[], arts=[], lyrics={}, tuplet=[], gliss=[], trem=0, arp=False, staff=key[0], voice=key[1])
                    bars[mi].append(ev); lastnote = ev
                    pos += d; mx = max(mx, pos)
                for ly in el.findall('lyric'):
                    if ly.find('text') is not None:
                        ev.lyrics[ly.get('number') or '1'] = (''.join(x.text or '' for x in ly if x.tag in ('text', 'elision')), ly.findtext('syllabic') or 'single', ly.find('extend') is not None); ev.words_at = ly.get('placement')
                for x in (no if no is not None else []):
                    k = x.tag
                    if k == 'slur': ev.slurs.append((x.get('type'), x.get('number') or '1', x.get('line-type'), x.get('placement')))
                    elif k == 'fermata' and 'fermata' not in ev.arts: ev.arts.append('fermata')
                    elif k == 'articulations': ev.arts += [a.tag for a in x if a.tag not in ev.arts]
                    elif k == 'tuplet': ev.tuplet.append((x.get('type'), x.get('bracket'), x.get('show-number'), x.get('placement')))
                    elif k in ('glissando', 'slide'): ev.gliss.append(x.get('type'))
                    elif k == 'arpeggiate': ev.arp = x.get('direction') or True
                    elif k == 'ornaments':
                        for o in x:
                            if o.tag == 'tremolo': ev.trem = (o.get('type') or 'single', int(o.text or 3))
        lengths.append(mx)
    for bars in voices.values():                  # a stop that comes before its start in the file's order stays matched by number
        for b in bars: b.sort(key=lambda e: e.pos)
    return dict(voices=voices, dirs=dirs, attrs=attrs, ends=ends, lengths=lengths, numbers=[m.get('number') for m in ms])
