#!/usr/bin/env python3
"""A page of a song's score with the lit score's cuts drawn on it: red lines where each line's staves are cut apart, blue the staves found.

    python3 player/cut_view.py SONG_FOLDER PAGE OUT.png [--json lit.json] [--x0 X --x1 X --y0 Y --y1 Y]   (PAGE from 1; x/y in PDF points)

The cuts are from `Rehearsal Player --lit-json` (or a saved copy of its output with --json)."""
import argparse, json, os, subprocess, tempfile
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('song'); ap.add_argument('page', type=int); ap.add_argument('out'); ap.add_argument('--json')
ap.add_argument('--bin', default=HERE + '/build/Rehearsal Player.app/Contents/MacOS/Rehearsal Player')
for k in ('x0', 'x1', 'y0', 'y1'): ap.add_argument('--' + k, type=float)
a = ap.parse_args()
s = json.load(open(a.json)) if a.json else json.loads(subprocess.run([a.bin, '--lit-json', a.song], capture_output=True, check=True).stdout)
m = json.load(open(os.path.join(a.song, 'player map.json'))); R = 216 / 72
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['pdftoppm', '-r', '216', '-png', '-f', str(a.page), '-l', str(a.page), os.path.join(a.song, m['score']), t + '/p'], check=True)
    im = Image.open(os.path.join(t, os.listdir(t)[0])).convert('RGB')
d = ImageDraw.Draw(im)
for y in s['systems']:
    if y['p'] != a.page - 1: continue
    for lo, hi in y['staves']: d.rectangle([y['x0'] * R, lo * R, y['x1'] * R, hi * R], outline=(0, 90, 255))
    for c in y['cuts']: d.line([y['x0'] * R, c * R, y['x1'] * R, c * R], fill=(255, 0, 0), width=2)
if a.y0 is not None: im = im.crop((int((a.x0 or 0) * R), int(a.y0 * R), int((a.x1 or im.width / R) * R), int(a.y1 * R)))
im.save(a.out)
