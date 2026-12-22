"""Are the right notes marked as not in the published music? Works it out again from the score file with none of pick.py's reading.

    python3 ciab/check_new.py TAKE FOLDER_OF_PICKS      (voices are compared with the published singing staves, pianos with the published piano; same pitch, sounding as the note starts)
"""
import json, os, sys
import xml.etree.ElementTree as ET
import pick
take, folder = sys.argv[1:3]; conf = json.load(open(os.path.join(take, 'take.json')))['pick']; S = pick.Study(os.path.join(take, 'show.musicxml'), conf); P = pick.Picks(folder, S); view = P.view()
root = ET.parse(os.path.join(folder, 'shown.musicxml')).getroot(); LET = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def notes(pid):
    out = []; start = 0
    for m in next(p for p in root.findall('part') if p.get('id') == pid).findall('measure'):
        c = last = top = 0
        for e in m:
            d = int(e.findtext('duration') or 0)
            if e.tag == 'backup': c -= d
            elif e.tag == 'forward': c += d
            elif e.tag == 'note':
                if e.find('chord') is None: last = c; c += d
                if e.find('pitch') is not None and not (e.find('chord') is not None and e.find('notehead') is not None): out.append((start + last, d, 12 * int(e.findtext('pitch/octave')) + 12 + LET[e.findtext('pitch/step')] + int(float(e.findtext('pitch/alter') or 0)), int(e.findtext('staff') or 1)))
            top = max(top, c)
        start += top
    return out


bad = 0; N = {p: notes(p) for p in conf['names']}
for s, x in zip(S.staves, view['staves']):
    piano = s['part'] in conf['pianos']; src = [n for p in conf['published'] if (p in conf['pianos']) == piano for n in N[p]]
    if s['part'] in [*conf['published'], conf.get('palette')]: want = set()
    else: want = {(q, m) for q, d, m, st in N[s['part']] if st == s['staff'] and not any(a <= q < a + l and k == m for a, l, k, _ in src)}
    got = {(e[0], n[1]) for e in x['ev'] if isinstance(e[3], list) for n in e[3] if n[5]}; bad += len(got ^ want)
    print(f"{s['name']:24} staff {s['staff']}: {len(got)} marked, {len(want)} expected", 'DIFFER ' + str(sorted(got ^ want)[:5]) if got ^ want else '')
print('no faults' if not bad else f'{bad} FAULTS')
