"""A grand staff of held block chords, made from a score's chord symbols, added to a study score as one more draft to pick notes from.
python3 chord_staff.py IN.musicxml OUT.musicxml [--symbols=PART_ID] [--before=PART_ID] [--id=CH] [--name="Chords"] [--low=G2] [--high=B4] [--split=G3]
Every chord tone from low to high, held until the next chord symbol; the split note and above on the upper staff, a drop-octave treble as in the singers' parts."""
import re, sys, xml.etree.ElementTree as ET
from fractions import Fraction as F
L = 'CDEFGAB'; S = [0, 2, 4, 5, 7, 9, 11]
KIND = {'major': '1 3 5', 'minor': '1 b3 5', 'power': '1 5', 'dominant': '1 3 5 b7', 'major-seventh': '1 3 5 7', 'minor-seventh': '1 b3 5 b7', 'suspended-second': '1 2 5', 'suspended-fourth': '1 4 5',
        'diminished': '1 b3 b5', 'augmented': '1 3 #5', 'diminished-seventh': '1 b3 b5 bb7', 'half-diminished': '1 b3 b5 b7', 'major-sixth': '1 3 5 6', 'minor-sixth': '1 b3 5 6', 'major-minor': '1 b3 5 7',
        'augmented-seventh': '1 3 #5 b7', 'dominant-ninth': '1 3 5 b7 2', 'major-ninth': '1 3 5 7 2', 'minor-ninth': '1 b3 5 b7 2'}
midi = lambda l, a, o: 12 * (o + 1) + S[l] + a


def tones(h):
    """[(letter, alter)] of a <harmony>; its bass too if that is another note"""
    at = lambda e, k: (L.index(e.findtext(f'{k}-step')), int(float(e.findtext(f'{k}-alter') or 0)))
    kind = h.find('kind').text; rl, ra = at(h.find('root'), 'root'); out = []
    if kind == 'none': return []
    if kind not in KIND and kind != 'other': raise SystemExit(f'chord kind {kind!r}: add it to KIND')
    ds = KIND.get(kind, '1 3 5').split() + [{1: '#', -1: 'b'}.get(int(d.findtext('degree-alter')), '') + str((int(d.findtext('degree-value')) - 1) % 7 + 1) for d in h.findall('degree') if d.findtext('degree-type') == 'add' and d.findtext('degree-value') != '7'] + (['b7'] if any(d.findtext('degree-value') == '7' for d in h.findall('degree')) else [])
    if kind == 'other' and (m := re.fullmatch(r'\(?add(\d+)\)?', h.find('kind').get('text') or '')): ds.append(str((int(m[1]) - 1) % 7 + 1))
    if kind == 'suspended-fourth' and 'b7' not in ds and re.match('7', h.find('kind').get('text') or ''): ds.append('b7')
    for d in ds:
        n = int(d[-1]) - 1; l = (rl + n) % 7; want = (S[rl] + ra + S[n] + d.count('#') - d.count('b')) % 12; out.append((l, (want - S[l] + 6) % 12 - 6))
    if h.find('bass') is not None and at(h.find('bass'), 'bass') not in out: out.append(at(h.find('bass'), 'bass'))
    return out


def add(r, o={}):
    """the staff put into a score (its root element); o: the options, by name"""
    lo, hi, cut = (midi(L.index(x[0]), x.count('#') - x.count('b'), int(x[-1])) for x in (o.get('low', 'G2'), o.get('high', 'B4'), o.get('split', 'G3')))
    src = next(p for p in r.findall('part') if (p.get('id') == o['symbols'] if 'symbols' in o else p.find('.//harmony') is not None))
    bars, ch, start, div, key, sig = [], [], F(0), 1, None, (4, 4)
    for m in src.findall('measure'):
        c = far = F(0)
        for e in m:
            if e.tag == 'attributes':
                div = int(e.findtext('divisions') or div); key = e.find('key') if e.find('key') is not None else key
                if e.find('time') is not None: sig = int(e.findtext('time/beats')), int(e.findtext('time/beat-type'))
            elif e.tag == 'harmony': ch.append((start + c + F(int(e.findtext('offset') or 0), div), tones(e)))
            elif e.tag == 'note' and e.find('chord') is None and e.find('grace') is None: c += F(int(e.findtext('duration')), div)
            elif e.tag == 'backup': c -= F(int(e.findtext('duration')), div)
            elif e.tag == 'forward': c += F(int(e.findtext('duration')), div)
            far = max(far, c)
        bars.append((m.get('number'), start, far)); start += far
    ch = sorted(ch, key=lambda x: x[0]); ch = [x for i, x in enumerate(ch) if not i or x[1] != ch[i - 1][1]]
    part = ET.Element('part', id=o.get('id', 'CH')); D = 8; T = {F(4): ('whole', 0), F(3): ('half', 1), F(2): ('half', 0), F(3, 2): ('quarter', 1), F(1): ('quarter', 0), F(3, 4): ('eighth', 1), F(1, 2): ('eighth', 0), F(1, 4): ('16th', 0)}
    for i, (num, s, n) in enumerate(bars):
        m = ET.SubElement(part, 'measure', number=num)
        if not i: m.append(ET.fromstring(f'<attributes><divisions>{D}</divisions>{ET.tostring(key, encoding="unicode")}<time><beats>{sig[0]}</beats><beat-type>{sig[1]}</beat-type></time><staves>2</staves><clef number="1"><sign>G</sign><line>2</line><clef-octave-change>-1</clef-octave-change></clef><clef number="2"><sign>F</sign><line>4</line></clef></attributes>'))
        cuts = sorted({s, s + n} | {q for q, _ in ch if s < q < s + n}); segs = []
        for x, y in zip(cuts, cuts[1:]):
            while x < y: d = next(d for d in T if d <= y - x); segs.append((x, d)); x += d
        for st in (1, 2):
            if st == 2: m.append(ET.fromstring(f'<backup><duration>{int(n * D)}</duration></backup>'))
            for q, d in segs:
                k = max((j for j, c in enumerate(ch) if c[0] <= q), default=None); end = ch[k + 1][0] if k is not None and k + 1 < len(ch) else start
                ns = sorted({(midi(l, al, oc), l, al, oc) for l, al in (ch[k][1] if k is not None else []) for oc in range(1, 7) if lo <= midi(l, al, oc) <= hi and (midi(l, al, oc) >= cut) == (st == 1)})
                typ, dot = T[d]; tail = f'<voice>{1 + 4 * (st - 1)}</voice><type>{typ}</type>' + '<dot/>' * dot
                if not ns: m.append(ET.fromstring(f'<note><rest{" measure=" + chr(34) + "yes" + chr(34) if d == n else ""}/><duration>{int(d * D)}</duration>{tail}<staff>{st}</staff></note>')); continue
                stop, go = ch[k][0] < q, q + d < end
                for j, (_, l, al, oc) in enumerate(ns):
                    m.append(ET.fromstring('<note>' + ('<chord/>' if j else '') + f'<pitch><step>{L[l]}</step>' + (f'<alter>{al}</alter>' if al else '') + f'<octave>{oc}</octave></pitch><duration>{int(d * D)}</duration>' + '<tie type="stop"/>' * stop + '<tie type="start"/>' * go + tail + f'<staff>{st}</staff>' + ('<notations>' + '<tied type="stop"/>' * stop + '<tied type="start"/>' * go + '</notations>' if stop or go else '') + '</note>'))
    before = o.get('before'); pl = r.find('part-list'); sp = ET.fromstring(f'<score-part id="{part.get("id")}"><part-name>{o.get("name", "Chords")}</part-name></score-part>')
    if before:
        pl.insert(next(i for i, x in enumerate(pl) if x.get('id') == before), sp); r.insert(next(i for i, x in enumerate(r) if x.tag == 'part' and x.get('id') == before), part)
    else: pl.append(sp); r.append(part)
    return len(ch), len(bars)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; o = dict(x[2:].split('=', 1) for x in sys.argv[1:] if x.startswith('--'))
    t = ET.parse(a[0]); print('%d chords, %d bars' % add(t.getroot(), o)); t.write(a[1], encoding='UTF-8', xml_declaration=True)


if __name__ == '__main__': main()
