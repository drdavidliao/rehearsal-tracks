#!/usr/bin/env python3
"""Where the lit score's cuts moved between two runs of `Rehearsal Player --lit-json`: each moved cut on a strip of its page, the old
place red, the new green, stacked in one picture per song.

    python3 player/cut_moves.py SONG_FOLDER BEFORE.json AFTER.json OUT.png [--most 12]"""
import argparse, json, os, subprocess, tempfile
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser(); ap.add_argument('song'); ap.add_argument('before'); ap.add_argument('after'); ap.add_argument('out'); ap.add_argument('--most', type=int, default=12)
a = ap.parse_args(); A, B = json.load(open(a.before)), json.load(open(a.after)); m = json.load(open(os.path.join(a.song, 'player map.json'))); R = 3
moves = [(x['p'], x['x0'], x['x1'], c, d) for x, y in zip(A['systems'], B['systems']) for c, d in zip(x['cuts'], y['cuts']) if abs(c - d) > .01][:a.most]
pages, tiles = {}, []
with tempfile.TemporaryDirectory() as t:
    for p in sorted({mv[0] for mv in moves}):
        subprocess.run(['pdftoppm', '-r', '216', '-png', '-f', str(p + 1), '-l', str(p + 1), os.path.join(a.song, m['score']), f'{t}/p{p}'], check=True)
        pages[p] = Image.open(f'{t}/' + [f for f in os.listdir(t) if f.startswith(f'p{p}-')][0]).convert('RGB')
    for p, x0, x1, c, d in moves:
        lo, hi = min(c, d) - 14, max(c, d) + 14
        im = pages[p].crop((int(x0 * R), int(lo * R), int(x1 * R), int(hi * R))); g = ImageDraw.Draw(im)
        g.line([0, (c - lo) * R, im.width, (c - lo) * R], fill=(255, 0, 0), width=1); g.line([0, (d - lo) * R, im.width, (d - lo) * R], fill=(0, 170, 0), width=1)
        g.text((4, 2), f'page {p + 1}  {c:.1f} -> {d:.1f}', fill=(0, 0, 255)); tiles.append(im)
W = max(i.width for i in tiles); out = Image.new('RGB', (W, sum(i.height + 6 for i in tiles)), 'white'); y = 0
for i in tiles: out.paste(i, (0, y)); y += i.height + 6
out.save(a.out)
