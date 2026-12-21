#!/usr/bin/env python3
"""Watches the lit score play through its page turns: lit_turn.py --songs list.txt --song 36 --out DIR [--turn 5] [--heard 0]

Plays from a second before a turn and takes a picture every 0.15 s, then reads the page's own clock over ten seconds: the
time between drawings, and at each drawing whether the bar at the playhead is on the sheet showing and its notes lit. Tails: the end of a note begun
on the sheet before, which turns away with it."""
import argparse, json, os, runpy, sys, time
ap = argparse.ArgumentParser(); ap.add_argument('--songs', required=True); ap.add_argument('--song', type=int, required=True); ap.add_argument('--out', required=True)
ap.add_argument('--turn', type=int, default=5); ap.add_argument('--heard'); ap.add_argument('--port', type=int, default=8771); a = ap.parse_args()
sys.argv = ['lit_shots.py', '--songs', a.songs, '--song', str(a.song), '--out', a.out, '--port', str(a.port), '--at', '0.01'] + (['--heard', a.heard] if a.heard else [])
import lit_shots as L          # opens the page and takes its one picture; its browser is closed then, so a new one
import subprocess
srv = subprocess.Popen([sys.executable, L.HERE + '/lit_demo.py', '--songs', a.songs, '--port', str(a.port)]); time.sleep(1); pg = L.Page(1280, 720)
try:
    u = f'http://localhost:{a.port}/?style=broadcast&song={a.song}&dark=1' + (f'&heard={a.heard}' if a.heard else '')
    pg.go(u + '&t=0'); pg.until(L.UP, 160); t = pg.js(f'Lit.sheets[{a.turn}].t'); pg.js("document.documentElement.style.background='linear-gradient(120deg,#6a7f8e,#c9b79a 45%,#54493f)'")
    pg.js(f"fetch('{u}&t={t - 1}').then(r => r.text()).then(() => 1)"); time.sleep(1.2)
    pg.js(f"fetch('{u}&t={t - 1}&play=1').then(r => r.text()).then(() => 1)"); t0 = time.time(); k = 0
    while time.time() - t0 < 2.2: pg.shot(f'{a.out}/turn-{k:02d}.png'); k += 1; time.sleep(max(0, .15 * k - (time.time() - t0)))
    print(a.song, json.dumps(pg.js('''new Promise(ok => { const gaps = [], bad = [], tails = []; let last = performance.now(), n = 0, w = 0; const old = place;
      place = t => { const a = performance.now(); old(t); const b = performance.now(); w = Math.max(w, b - a); gaps.push(a - last); last = a; n++;
        const s = Lit.sheets[Lit.shownSheet], bar = Lit.song.bars.filter(b => b.t[0] <= t + .002).pop(); if (bar && !s.some(l => l.bars.includes(bar))) bad.push(t);
        const want = new Set(Lit.song.lights.filter(l => l[4] <= t && t < l[5] && Lit.heard.includes(l[0])).map(l => l[0])), got = new Set([...Lit.rows.values()].flatMap(r => r.lights.filter(l => l.on <= t && t < l.off).map(l => l.v)));
        for (const v of want) if (!got.has(v)) { const l = Lit.song.lights.find(l => l[0] === v && l[4] <= t && t < l[5]); (l[4] < s[0].t - .002 ? tails : bad).push([t, v, l[4], l[5], s[0].t]); } };
      setTimeout(() => { place = old; gaps.sort((a, b) => a - b); ok({ drawings: n, median_gap: gaps[n >> 1], worst_gap: gaps[n - 1], slowest_drawing: w, bad: bad.length, first: bad[0], tails: tails.length, longest_tail: Math.max(0, ...tails.map(x => x[3] - x[4])) }); }, 10000); })''')), pg.errs[:2])
finally: pg.close(); srv.terminate()
