"""Hear some bars of a score sung, without Sibelius or Cantai: cut the bars out of a MusicXML file and have Choir in a Box
(ciab, installed at ~/Cowork/choir-in-a-box) sing them with the score's own piano part.

    python3 ciab/sing.py score.musicxml 40-55              sung with words
    python3 ciab/sing.py score.musicxml 40-55 --sketch     every voice on "ah": quick
    options: --steps=32 --tries=1 --no-piano --church --note="what changed"

ciab sings everything it is given again each time, so give it only the bars in question. --steps is how carefully it sings
(32 here, a draft; its own default is 128). --church keeps its reverb: normally the room is made nearly dry, so wrong notes
are easy to hear. Each take goes to _build/heard/<time and bars>/ beside the score (audio.mp3, score.musicxml, take.json),
where serve.py's player finds it. CAST says who sings a part. The bars must have no repeats: use an unrolled score.
"""
import copy, glob, json, os, re, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET
BOX = os.path.expanduser('~/Cowork/choir-in-a-box')
PY = os.path.join(BOX, 'engine/soulx/.venv/bin/python')
# part name in the score -> one singer (ranges in BOX/voices/*.json): "Voice" is a woman, the TTBB four and the two of a 2-part are men
CAST = {'Voice': 'vs-f5-dona-straight', 'Lead': 'vs-f5-dona-straight', 'Soprano': 'vs-f1-dona-straight', 'Alto': 'vs-f8-dona-straight',
        'Tenor 1': 'vs-m2-dona-straight', 'Tenor 2': 'vs-m3-dona-straight', 'Baritone': 'vs-m5-dona-straight',
        'Bass': 'vs-m8-dona-straight', 'Tenor': 'vs-m2-dona-straight', 'Part I': 'vs-m3-dona-straight', 'Part II': 'vs-m5-dona-straight'}
DRY = """import sys
from dataclasses import replace
from chorale import room
if sys.argv.pop(1) == 'dry': room.ROOMS['small_church'] = replace(room.ROOMS['small_church'], wet_db=-26)
from chorale.__main__ import main
main(sys.argv[1:])
"""


def cut(src, a, b, dst):
    """bars a-b alone: the key, meter, clefs and tempo in force are carried to the first; ties cut at the edges are dropped"""
    t = ET.parse(src); r = t.getroot(); bpm = None
    for c in r.findall('credit'): r.remove(c)
    for s in r.iter('sound'):
        if s.get('tempo') and bpm is None: bpm = float(s.get('tempo'))
    for p in r.findall('part'):
        ms = p.findall('measure'); att = ET.Element('attributes'); inforce = {}
        keep = ms[a - 1:b]
        if [m.get('number') for m in (keep[0], keep[-1])] != [str(a), str(b)]: sys.exit(f'bars {a}-{b} not found as numbered')
        for m in ms[:a]:
            for at in m.findall('attributes'):
                for e in at: inforce[(e.tag, e.get('number'))] = e
        for tag in ('divisions', 'key', 'time', 'staves', 'clef'):
            for (g, _), e in sorted(inforce.items(), key=lambda x: x[0][1] or ''):
                if g == tag: att.append(copy.deepcopy(e))
        for m in ms:
            if m not in keep: p.remove(m)
        for at in keep[0].findall('attributes'): keep[0].remove(at)
        keep[0].insert(0, att)
        if any(next(m.iter(x), None) is not None for m in keep for x in ('repeat', 'ending')): sys.exit('these bars have a repeat: use an unrolled score')
        for m, kind in ((keep[0], 'stop'), (keep[-1], 'start')):
            open_ = []
            for n in m.findall('note'):
                for x in [x for x in n.findall('tie') if x.get('type') == kind]: open_.append((n, x))
            div = int(att.findtext('divisions')); pos = {}; c = last = 0
            for e in m:
                d = int(e.findtext('duration') or 0)
                if e.tag == 'backup': c -= d
                elif e.tag == 'forward': c += d
                elif e.tag == 'note':
                    if e.find('chord') is None: last = c; c += d
                    pos[id(e)] = (last, last + d)
            end = max(x[1] for x in pos.values())
            for n, x in open_:
                if pos[id(n)][0 if kind == 'stop' else 1] == (0 if kind == 'stop' else end):
                    n.remove(x)
                    for no in n.findall('notations'):
                        for td in no.findall('tied'):
                            if td.get('type') == kind: no.remove(td)
    t.write(dst, encoding='UTF-8', xml_declaration=True); return bpm


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]; opt = dict((x[2:].split('=', 1) + [''])[:2] for x in sys.argv[1:] if x.startswith('--'))
    src = os.path.abspath(args[0]); a, b = map(int, (args[1] + '-' + args[1]).split('-')[:2]); kind = 'sketch' if 'sketch' in opt else 'sung'
    heard = os.path.join(os.path.dirname(src), '_build', 'heard'); os.makedirs(heard, exist_ok=True)
    status = os.path.join(heard, 'status.json'); say = lambda d: open(status, 'w').write(json.dumps(d))
    say({'pid': os.getpid(), 'bars': [a, b], 'kind': kind, 'since': time.time()})
    try: take(src, a, b, kind, opt, heard)
    except BaseException as e:
        if not (isinstance(e, SystemExit) and not e.code): say({'failed': str(e).strip().splitlines()[-1][:200], 'bars': [a, b], 'at': time.time()})
        raise
    say({})


def take(src, a, b, kind, opt, heard):
    work = os.path.join(BOX, 'engine/renders/arranging'); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    piece = os.path.join(work, 'excerpt.musicxml'); bpm = cut(src, a, b, piece)
    r = ET.parse(piece).getroot(); names = {p.get('id'): p.findtext('part-name') for p in r.iter('score-part')}
    sung = [names[p.get('id')] for p in r.findall('part') if next(p.iter('lyric'), None) is not None]
    if [n for n in sung if n not in CAST]: sys.exit(f'no singer in CAST for {[n for n in sung if n not in CAST]}')
    json.dump({n: [CAST[n]] for n in sung}, open(os.path.join(BOX, 'choirs/arranging.json'), 'w'))
    cmd = [PY, '-W', 'ignore', '-c', DRY, 'church' if 'church' in opt else 'dry', piece, '--choir=arranging', '--venue=small_church', '--literal',
           f'--out={work}', '--lang=en', f'--steps={opt.get("steps", 32)}', f'--tries={opt.get("tries", 1)}']
    if bpm: cmd.append(f'--bpm={bpm:g}')
    if 'no-piano' not in opt: cmd += ['--accompaniment=piano', '--accompaniment-style=written']
    if kind == 'sketch': cmd.append('--guide')
    t = time.time(); q = subprocess.run(cmd, cwd=BOX, capture_output=True, text=True); took = time.time() - t
    if q.returncode: sys.exit(q.stdout[-1500:] + q.stderr[-3000:])
    parts = json.load(open(os.path.join(work, 'parts.json')))
    name = time.strftime('%Y-%m-%d %H%M%S') + f' bars {a}-{b} {kind}'
    tmp = os.path.join(heard, '.' + name); os.makedirs(tmp)                # renamed when whole: the player never sees half a take
    shutil.copy(max(glob.glob(work + '/*.mp3'), key=os.path.getmtime), os.path.join(tmp, 'audio.mp3')); shutil.copy(piece, os.path.join(tmp, 'score.musicxml'))
    shutil.copytree(work, os.path.join(tmp, 'render'), ignore=shutil.ignore_patterns('*.mp3', '*.pkl', 'mix.wav'))   # the voices alone: shift.py works from them
    json.dump({'score': os.path.basename(src), 'bars': [a, b], 'kind': kind, 'bpm': parts['bpm'], 'lead_in': parts['lead_in'], 'timing': parts.get('timing'),
               'steps': int(opt.get('steps', 32)), 'piano': 'no-piano' not in opt, 'note': opt.get('note', ''), 'took': round(took, 1)}, open(os.path.join(tmp, 'take.json'), 'w'), indent=1)
    os.rename(tmp, os.path.join(heard, name)); print(q.stdout[-600:]); print(f'{took:.0f} s to make {os.path.join(heard, name)}')


if __name__ == '__main__': main()
