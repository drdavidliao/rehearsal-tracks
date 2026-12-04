#!/usr/bin/env python3
"""Which frames differ between two versions of a video, and is the sound the same.   python3 dance/compare.py OLD.mp4 NEW.mp4
Compares every decoded picture.  After a change to one step, only the seconds round it should be listed; anything else is an accident."""
import subprocess, sys


def md5s(f, kind):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-map', f'0:{kind}', '-f', 'framemd5', '-'], capture_output=True, text=True, check=True).stdout
    return [q.split(',')[-1].strip() for q in r.splitlines() if q[0] != '#']


old, new = sys.argv[1:3]
n, d = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', new], capture_output=True, text=True).stdout.strip().strip(',').split('/')
fps = int(n) / int(d)
a, b = md5s(old, 'v'), md5s(new, 'v')
runs = []
for i, (x, y) in enumerate(zip(a, b)):
    if x != y:
        if runs and i - runs[-1][1] <= fps / 2:
            runs[-1][1] = i
        else:
            runs.append([i, i])
print(f'frames {len(a)} -> {len(b)}; sound {"the same" if md5s(old, "a") == md5s(new, "a") else "DIFFERENT"}')
print('pictures differ at video s: ' + (', '.join(f'{x / fps:.2f}-{y / fps:.2f}' for x, y in runs) or 'nowhere'))
