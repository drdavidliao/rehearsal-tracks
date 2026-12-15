#!/usr/bin/env python3
"""Serves a set of carol slides on this Mac: the slides for OBS, the control page, the songs and the state.

    python3 carols/serve.py SET-FOLDER [--port 41937]

The Carol Slides app runs this; it can also run alone, with the control page opened in a browser.

    /                      the slides (slides.html), what OBS shows
    /control               the control page (control.html)
    /set                   the set: its name and songs, from SET-FOLDER/set.txt (one song folder per line)
    /song/N/slides.json    song N's built slides (build.py), and /song/N/svg/NAME its drawings
    /state                 GET: the state the control page last set; POST: set it (JSON)
    /set (POST)            {"songs": [folder, ...]}: the set's songs in that order, written to set.txt
    /folders (POST)        the song folders in the set folder, to add one

The state is kept in SET-FOLDER/.slides-state.json; one saved more than 10 minutes before the server starts is not
used, so a new session opens at the top of the set. Only this Mac can reach it. Nothing here knows any carol.
"""
import argparse, json, os, sys, time, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
FRESH = 600
LOG = os.path.expanduser('~/Library/Logs/carol-slides.log')


class Set:
    def __init__(self, folder):
        self.folder = os.path.abspath(folder)
        self.state_path = os.path.join(self.folder, '.slides-state.json')
        self.started = time.time()
        self.state = {}
        if os.path.exists(self.state_path) and time.time() - os.path.getmtime(self.state_path) < FRESH:
            try: self.state = json.load(open(self.state_path))
            except ValueError: pass
        self.state['started'] = self.started

    def songs(self):
        p = os.path.join(self.folder, 'set.txt')
        out = []
        for line in open(p, encoding='utf-8') if os.path.exists(p) else []:
            name = line.strip()
            if not name or name.startswith('#'): continue
            path = os.path.join(self.folder, name)
            sj = os.path.join(path, '_build', 'slides.json')
            if os.path.exists(sj):
                d = json.load(open(sj))
                out.append({'folder': name, 'title': d['title'], 'key': d['key'], 'meter': d['meter'], 'ok': True,
                            'built': os.path.getmtime(sj)})
            else:
                out.append({'folder': name, 'title': name, 'ok': False,
                            'why': 'not built' if os.path.isdir(path) else 'no such folder'})
        return out

    def save(self, s):
        s['started'] = self.started
        self.state = s
        tmp = self.state_path + '.tmp'
        json.dump(s, open(tmp, 'w'))
        os.replace(tmp, self.state_path)


def handler(st):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            # every request, with who asked, in ~/Library/Logs/carol-slides.log: what OBS asks for is otherwise invisible
            try:
                with open(LOG, 'a') as fh:
                    fh.write(time.strftime('%H:%M:%S ') + (fmt % a) + ' | ' + self.headers.get('Origin', '-') + ' | '
                             + self.headers.get('User-Agent', '-') + '\n')
            except OSError:
                pass

        def send(self, code, body, kind='application/json'):
            if isinstance(body, str): body = body.encode()
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Access-Control-Allow-Origin', '*')       # an OBS page opened as a file, whatever origin it's given
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
            if path in ('/', '/slides.html'):
                return self.send(200, open(os.path.join(HERE, 'slides.html'), 'rb').read(), 'text/html; charset=utf-8')
            if path in ('/control', '/control.html'):
                return self.send(200, open(os.path.join(HERE, 'control.html'), 'rb').read(), 'text/html; charset=utf-8')
            if path == '/set':
                return self.send(200, json.dumps({'name': os.path.basename(st.folder), 'songs': st.songs()}))
            if path == '/state':
                # `pages`: when slides.html or control.html last changed, so an open page reloads itself to the new one
                pages = max(os.path.getmtime(os.path.join(HERE, f)) for f in ('slides.html', 'control.html'))
                return self.send(200, json.dumps(dict(st.state, server='carol-slides', pages=pages)))
            parts = path.strip('/').split('/')
            if len(parts) >= 3 and parts[0] == 'song' and parts[1].isdigit():
                songs = st.songs()
                i = int(parts[1])
                if i >= len(songs): return self.send(404, '{}')
                base = os.path.realpath(os.path.join(st.folder, songs[i]['folder'], '_build'))
                f = os.path.realpath(os.path.join(base, *parts[2:]))
                if not f.startswith(base + os.sep) or not os.path.isfile(f): return self.send(404, '{}')
                kind = 'image/svg+xml' if f.endswith('.svg') else 'application/json'
                return self.send(200, open(f, 'rb').read(), kind)
            self.send(404, '{}')

        def do_POST(self):
            path = urllib.parse.urlparse(self.path).path
            n = int(self.headers.get('Content-Length', 0))
            try: s = json.loads(self.rfile.read(n))
            except ValueError: return self.send(400, '{}')
            if path == '/state':
                st.save(s)
                return self.send(200, '{"ok": true}')
            if path == '/set':
                # the set's songs in a new order, some taken out or put in: set.txt rewritten, one folder a line
                names = [x for x in s.get('songs', []) if isinstance(x, str) and x and '/' not in x and not x.startswith('.')]
                p = os.path.join(st.folder, 'set.txt')
                open(p + '.tmp', 'w', encoding='utf-8').write(''.join(x + '\n' for x in names))
                os.replace(p + '.tmp', p)
                return self.send(200, json.dumps({'name': os.path.basename(st.folder), 'songs': st.songs()}))
            if path == '/folders':
                return self.send(200, json.dumps(sorted(d for d in os.listdir(st.folder)
                                                        if os.path.isdir(os.path.join(st.folder, d)) and not d.startswith('.'))))
            self.send(404, '{}')
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder'); ap.add_argument('--port', type=int)
    a = ap.parse_args()
    st = Set(a.folder)
    # another program may have a port, and one just left can't be had for up to 30 s while macOS closes its last
    # connections: try each in turn, and with none free say so and keep trying every second
    ports = [a.port] if a.port else [41937, 52613, 36281]
    told = False
    while True:
        for port in ports:
            try:
                srv = ThreadingHTTPServer(('127.0.0.1', port), handler(st))
            except OSError:
                continue
            print(f'serving {st.folder} at http://localhost:{port}/', flush=True)
            srv.serve_forever()
        if not told:
            print(f'ports {", ".join(map(str, ports))} are in use; still trying', flush=True)
            told = True
        time.sleep(1)


if __name__ == '__main__':
    main()
