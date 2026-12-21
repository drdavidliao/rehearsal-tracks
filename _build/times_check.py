"""Checks a timing file score_video.py saved (steps/10-video-timing.md, "Timings are saved").

    python3 _build/times_check.py SAVED.json [--same OTHER.json] [--audio MP3] [--score MUSICXML]

Every bar has a time at each twelfth of a quarter, both ends, and starts where the bar before it ended; with --same, the
two files have the same bars in the same order and the largest difference between their times is printed (0.1 ms passes,
the files' rounding); with --audio and --score, the hashes in the file are those files' own. Steps back in time are
counted and printed, not failed: the fit can overlap two stretches, and make_map.py's read_times draws those in."""
import argparse, hashlib, json, sys
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('saved'); ap.add_argument('--same'); ap.add_argument('--audio'); ap.add_argument('--score')
a = ap.parse_args()
d = json.load(open(a.saved)); bars = d['bars']; bad = []
for k, b in enumerate(bars):
    if len(b['t']) != round(b['q'] * 12) + 1: bad.append(f'bar {b["num"]} (place {k}): {len(b["t"])} times for {b["q"]} quarters')
    if k and abs(b['t'][0] - bars[k - 1]['t'][-1]) > 2e-4: bad.append(f'bar {b["num"]} (place {k}) starts {b["t"][0] - bars[k - 1]["t"][-1]:+.4f} s from the end of the one before')
flat = [t for b in bars for t in b['t']]
back = sum(y < x - 1e-6 for x, y in zip(flat, flat[1:]))
print(f'{len(bars)} bars played, {len({b["mi"] for b in bars})} written, {flat[0]:.2f}-{flat[-1]:.2f} s, {back} steps back')
if a.same:
    other = json.load(open(a.same))['bars']
    if [(b['num'], b['mi'], b['q']) for b in bars] != [(b['num'], b['mi'], b['q']) for b in other]: bad.append('the two files have different bars')
    else:
        diff = max(abs(x - y) for b, c in zip(bars, other) for x, y in zip(b['t'], c['t']))
        print(f'largest difference {1000 * diff:.1f} ms over {len(flat)} times')
        if diff > 1.01e-4: bad.append('the times differ')
for what, path in (('audio', a.audio), ('score', a.score)):
    if path and hashlib.sha256(open(path, 'rb').read()).hexdigest() != d[f'{what}_sha256']: bad.append(f'the {what} is not the one the file was made from')
print('\n'.join(bad) or 'ok')
sys.exit(bool(bad))
