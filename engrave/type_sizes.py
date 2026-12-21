#!/usr/bin/env python3
"""The sizes of a scan's type: every word tesseract reads, with the Times size that gives it its width and its baseline.

    python3 engrave/type_sizes.py scan.pdf --pages 1,3,5 [--dpi 400]

One line per word: page, x, baseline, size if roman / bold / italic, text. Words of 4 letters or more measure well.
Ends with the commonest roman size: the lyrics'. What the sizes are for is read off the page, by eye."""
import argparse, csv, io, os, subprocess, sys, tempfile
from collections import Counter
from PIL import ImageFont
T = '/System/Library/Fonts/Times.ttc'
FACES = {'roman': 0, 'bold': 1, 'italic': 2}


def width(text, face):
    f = ImageFont.truetype(T, 1000, index=FACES[face]); b = f.getbbox(text)
    return (b[2] - b[0]) / 1000


def words(pdf, page, dpi):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['pdftoppm', '-r', str(dpi), '-gray', '-png', '-cropbox', '-f', str(page), '-l', str(page), pdf, t + '/p'], check=True)
        f = os.path.join(t, os.listdir(t)[0])
        out = subprocess.run(['tesseract', f, '-', '--psm', '11', 'tsv'], capture_output=True, text=True).stdout
    for r in csv.DictReader(io.StringIO(out), delimiter='\t', quoting=csv.QUOTE_NONE):
        if r.get('text') and r['text'].strip() and float(r['conf']) > 50:
            x, y, w, h = (int(r[k]) * 72 / dpi for k in ('left', 'top', 'width', 'height'))
            yield r['text'].strip(), x, y, w, h


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pdf'); ap.add_argument('--pages', default='1'); ap.add_argument('--dpi', type=int, default=400); a = ap.parse_args()
    c = Counter()
    for p in map(int, a.pages.split(',')):
        for t, x, y, w, h in words(a.pdf, p, a.dpi):
            s = {k: w / width(t, k) for k in FACES if width(t, k) > 0}
            if len(t) >= 4: c[round(s['roman'] * 5) / 5] += 1
            print(p, f"x {x:6.1f}-{x + w:6.1f} top {y:6.1f} bottom {y + h:6.1f} ", ' '.join(f'{k[0]} {v:5.2f}' for k, v in s.items()), t)
    print('roman sizes:', c.most_common(8))
