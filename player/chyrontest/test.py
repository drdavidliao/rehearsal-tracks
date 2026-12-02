#!/usr/bin/env python3
"""Takes the chyron's ports with other programs and checks that the player's server still gets one.

    python3 player/chyrontest/test.py        (builds the server alone; uses ports 39766-39768, so a running player is left be)
"""
import http.server, json, os, subprocess, sys, tempfile, threading, time, urllib.request

PLAYER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTS = [39766, 39767, 39768]
exe = os.path.join(tempfile.mkdtemp(), 'chyrontest')
subprocess.run(['swiftc', '-O', '-o', exe, f'{PLAYER}/Sources/RehearsalPlayer/ChyronServer.swift', f'{PLAYER}/chyrontest/main.swift'], check=True)
bad = 0


class Other(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_error(404)
    def log_message(self, *a): pass


def take(port):
    s = http.server.ThreadingHTTPServer(('127.0.0.1', port), Other)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def free(s): s.shutdown(); s.server_close()


def serving():
    for p in PORTS:
        try:
            if 'started' in json.load(urllib.request.urlopen(f'http://127.0.0.1:{p}/state', timeout=1)): return p
        except Exception: pass


def case(name, taken, want, then_free=None, want_then=None):
    global bad
    held = {p: take(p) for p in taken}
    srv = subprocess.Popen([exe, *map(str, PORTS)], stdout=subprocess.PIPE, text=True)
    time.sleep(1.5)
    got = [serving()]
    if then_free:
        free(held.pop(then_free)); 
        # the port is held for up to 30 s by its last connections; serving() only gets refused there, which leaves none
        end = time.time() + 40
        while time.time() < end and not serving(): time.sleep(0.5)
        got.append(serving())
    srv.kill(); said = srv.stdout.read().strip()
    for s in held.values(): free(s)
    ok = got == [want] + ([want_then] if then_free else [])
    bad += not ok
    print('pass' if ok else 'FAIL', name, got, '|', said)


case('all free', [], PORTS[0])
case('first taken', PORTS[:1], PORTS[1])
case('first two taken', PORTS[:2], PORTS[2])
case('all taken, then the first freed', PORTS, None, PORTS[0], PORTS[0])

# quit and reopened at once, with OBS asking all along
a = subprocess.Popen([exe, *map(str, PORTS)]); time.sleep(1.5)
for _ in range(5): serving()
a.kill(); a.wait()
b = subprocess.Popen([exe, *map(str, PORTS)]); time.sleep(1.5)
got = serving(); b.kill(); bad += got is None
print('pass' if got else 'FAIL', 'reopened at once', got)
sys.exit(bool(bad))
