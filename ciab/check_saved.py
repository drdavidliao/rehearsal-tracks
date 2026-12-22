"""Do the files of the Save button hold the notes on the page? Reads the newest pair back, against picks/shown.musicxml, and opens both in music21.

    python3 ciab/check_saved.py FOLDER_ABOVE_picks_AND_saved
"""
import glob, os, sys, xml.etree.ElementTree as E, music21
root = sys.argv[1]; ref = E.parse(os.path.join(root, 'picks/shown.musicxml')).getroot(); bad = 0
def notes(r, i): return [(m.get('number'), *(n.findtext(x) for x in ('pitch/step', 'pitch/alter', 'pitch/octave', 'duration', 'type', 'staff', 'lyric/text'))) for p in r.findall('part') if p.get('id') == i for m in p.findall('measure') for n in m.findall('note')]
for x in sorted(glob.glob(os.path.join(root, 'saved/*.musicxml')), key=os.path.getmtime)[-2:]:
    r = E.parse(x).getroot(); ids = [p.get('id') for p in r.iter('score-part')]; same = all(notes(r, i) == notes(ref, i) for i in ids); s = music21.converter.parse(x)
    off = [(p.id, m.number) for p in s.parts for m in p.getElementsByClass('Measure') if abs(m.duration.quarterLength - m.barDuration.quarterLength) > 1e-6]; tempo = [t.number for t in s.flatten().getElementsByClass('MetronomeMark')]
    print(len(ids), 'parts', [p.findtext('part-name') for p in r.iter('score-part')], sum(len(notes(r, i)) for i in ids), 'notes and rests', '| same as the page:', same, '| bars not full:', off[:5], '| tempo', tempo[:2], '| chords', len(list(r.iter('harmony'))), '| title', bool(r.findtext('work/work-title')))
    bad += not same or bool(off) or not any(tempo)
print('FAULTS' if bad else 'no faults')
