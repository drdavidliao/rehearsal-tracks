"""Give a take another score to look at: the player then draws SCORE instead of the bars that were sung.

    python3 ciab/show.py HEARD_FOLDER/TAKE SCORE.musicxml [--pick=FILE] [--piano="Original piano"] [--as="piano=Draft piano,Tune=Original voice"]

SCORE has the same bars in the same rhythm grid, with more staves (a study score: originals, drafts, empty parts). --piano names a piano
part of SCORE that was not in the take: it is played now and kept as one more stem, off until it is ticked. --as gives the take's
parts the names they have in SCORE. --pick: SCORE has empty staves to pick notes into (FILE: see pick.py).
"""
import json, os, sys, tempfile
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paul                                                                        # runs this file again with ciab's Python if needed
import numpy as np, soundfile as sf


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]; opt = dict((x[2:].split('=', 1) + [''])[:2] for x in sys.argv[1:] if x.startswith('--'))
    take, score = args; tj = os.path.join(take, 'take.json'); t = json.load(open(tj)); a, b = t['bars']
    if t.get('hold'): sys.exit('a take with a held first note: not done here')
    tmp = tempfile.mkdtemp(); f = os.path.join(tmp, 's.musicxml'); paul.cut(os.path.abspath(score), a, b, f); t['stems'] = t.get('stems') or []
    for x in filter(None, opt.get('as', '').split(',')): k, v = x.split('='); assert k in t['stems'], k; t.setdefault('as', {})[k] = v
    c = json.load(open(opt['pick'])) if opt.get('pick') else {}; part = {p.get('id'): p.findtext('part-name') for p in ET.parse(f).getroot().iter('score-part')}; pal = c.get('palette'); heard = paul.read(f)
    for src, nm in [(opt.get('piano'), opt.get('piano'))] * bool(opt.get('piano')) + [(part.get(pal), c['stems'][pal])] * bool(pal):                      # the held chords are played too, off until ticked
        notes = heard[src]; k = t['stems'].index(nm) if nm in t['stems'] else len(t['stems']); level = lambda y: np.sqrt(np.mean(y[np.abs(y) > 1e-3] ** 2)); like, sr = sf.read(os.path.join(take, f'stem {t["stems"].index("piano")}.flac')); assert sr == paul.SR
        y = (paul.steady if src == part.get(pal) else paul.piano)(notes, 60 / t['bpm'], len(like)); y *= level(like) / level(y); sf.write(os.path.join(take, f'stem {k}.flac'), y * min(1, .98 / np.abs(y).max()), sr)
        if nm not in t['stems']: t['stems'].append(nm)
        t['off'] = sorted({*t.get('off', []), nm})
    if opt.get('pick'): t.setdefault('as', {}).update({c['stems'][p]: n for p, n in c['names'].items() if c['stems'].get(p) in t['stems']})              # the sounds are called what their staves are called
    if opt.get('pick'): t['pick'] = json.load(open(opt['pick']))
    os.replace(f, os.path.join(take, 'show.musicxml')); json.dump(t, open(tj + '.new', 'w'), indent=1); os.replace(tj + '.new', tj); print(t['stems'], t.get('as'), 'off:', t.get('off'))


if __name__ == '__main__': main()
