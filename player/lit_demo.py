#!/usr/bin/env python3
"""Plays chyron.html's lit score without a sound, to look at it and to check it (LIT_SCORES.md).

    python3 player/lit_demo.py [--player 8766 | --songs list.txt] [--port 8768]
    then http://localhost:8768/?style=broadcast&t=45&heard=0,2&words=0&dark=1&play=1     (heard: voices from the top, 0 the first)

The song is the one open in a running player, which isn't touched: its pages and lights come from there, and the moment from
here: `t` seconds, running on if play=1. With --songs (song folders, one a line) no player is needed: song=3 picks the third, and
bg=url(...) or bg=556 stands in for the camera. chyron.html is this folder's, so an edit shows at the next reload.
"""
import argparse, http.server, json, os, socketserver, subprocess, tempfile, threading, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--player', type=int, default=8766); ap.add_argument('--port', type=int, default=8768)
ap.add_argument('--songs')
A = ap.parse_args()
show = {'t': 0., 'heard': None, 'words': True, 'dark': False, 'play': False, 'since': time.time(), 'on': True}


BIN = os.path.join(HERE, 'build/Rehearsal Player.app/Contents/MacOS/Rehearsal Player'); cache, hold = {}, threading.Lock()
songs = [s.strip().rstrip('/') for s in open(A.songs) if s.strip()] if A.songs else []; show['song'] = 1


def own(kind, *k):
    """a song's lights, or a page's picture, made here the way the player makes them"""
    with hold:
        key = (kind,) + k
        if key not in cache:
            d = songs[k[0] - 1]; m = json.load(open(d + '/player map.json'))
            if kind == 'song':
                s = json.loads(subprocess.run([BIN, '--lit-json', d], capture_output=True, check=True).stdout); s['id'] = str(k[0]); cache[key] = json.dumps(s).encode()
            else:
                _, n, words, dark = k; f = m['score_dark'] if dark and m.get('score_dark') else m['score']
                if not words and os.path.exists(f'{d}/_build/no words/{os.path.basename(f)}'): f = f'_build/no words/{os.path.basename(f)}'
                with tempfile.TemporaryDirectory() as t:
                    subprocess.run(['pdftoppm', '-r', '216', '-png', '-f', str(n + 1), '-l', str(n + 1), os.path.join(d, f), t + '/p'], check=True)
                    cache[key] = open(os.path.join(t, os.listdir(t)[0]), 'rb').read()
        return cache[key]


def ask(path): return urllib.request.urlopen(f'http://127.0.0.1:{A.player}{path}', timeout=20)


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); kind = 'application/json'
        if u.path == '/state' and songs:
            i = show['song']; s = json.loads(own('song', i)); t = show['t'] + (time.time() - show['since'] if show['play'] else 0)
            b = ([b for b in s['bars'] if b['t'][0] <= t] or s['bars'][:1])[-1]; heard = show['heard'] if show['heard'] is not None else list(range(len(s['voices'])))
            body = json.dumps(dict(song=os.path.basename(songs[i - 1]), part=' + '.join(s['voices'][v]['name'] for v in heard) if show['heard'] is not None else 'Tutti', location=f"Bar {b['n']}",
                                   time=t, playing=show['play'], speed=1, sections=[], loop_bars=None, announcement=None, notes_card=False, section=None,
                                   lit=dict(on=show['on'], words=show['words'], dark=show['dark'], heard=heard, id=str(i)))).encode()
        elif u.path == '/lit/song' and songs: body = own('song', int(q['id']))
        elif u.path == '/lit/page' and songs: body = own('page', int(q['id']), int(q['n']), q['words'] != '0', q['dark'] != '0'); kind = 'image/png'
        elif u.path == '/state':
            s = json.load(ask('/state'))
            t = show['t'] + (time.time() - show['since'] if show['play'] else 0)
            s = json.load(ask(f'/state?at={t}'))
            s['lit'].update(on=show['on'], words=show['words'], dark=show['dark'])
            if show['heard'] is not None: s['lit']['heard'] = show['heard']; s['part'] = ' + '.join(map(str, show['heard']))
            s.update(time=t, playing=show['play'], speed=1); body = json.dumps(s).encode()
        elif u.path.startswith('/lit/'):
            r = ask(self.path); body = r.read(); kind = r.headers['Content-Type']
        else:
            if 't' in q:
                show['song'] = int(q.get('song', show['song']))
                show.update(t=float(q['t']), since=time.time(), play=q.get('play') == '1', words=q.get('words') != '0', dark=q.get('dark') == '1',
                            on=q.get('on') != '0', heard=[int(x) for x in q['heard'].split(',') if x] if 'heard' in q else None)
            body = open(os.path.join(HERE, 'chyron.html'), 'rb').read(); kind = 'text/html; charset=utf-8'
        self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        self.wfile.write(body)


class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
S(('127.0.0.1', A.port), H).serve_forever()
