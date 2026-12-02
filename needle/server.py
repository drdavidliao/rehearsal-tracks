#!/usr/bin/env python3
"""Serves the needle page and its status, read afresh on every request.

    server.py STATUS.json [--port 8765]              the status is that file, which the job rewrites as it goes
    server.py --cmd "python3 my_status.py" [--port]  the status is what that command prints, run on every request
    --host 0.0.0.0                                    also answer other devices on this network (a phone), not only this Mac

It serves only the pages (*.html here) and /status, so the logs and files beside them stay private, and only to private
addresses (this Mac, 192.168.x.x, 10.x.x.x, 172.16-31.x.x): a request from the internet, say through a forwarded port,
is refused. It listens on IPv4 only, so the Mac's public IPv6 addresses don't reach it.

The status format is in README.md. The server adds "now" (this machine's clock, HH:MM) if the status has none.
"""
import argparse, datetime, http.server, ipaddress, json, os, shlex, socketserver, subprocess

PLAYER_PORTS = (8766, 18766, 28766)     # the Rehearsal Player's chyron (ChyronServer.ports): never taken here

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('status', nargs='?', help='a JSON file the job writes')
    ap.add_argument('--cmd', help='a command that prints the status JSON')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--host', default='127.0.0.1', help='0.0.0.0 to answer other devices on this network too')
    a = ap.parse_args()
    if a.port in PLAYER_PORTS: ap.error(f"port {a.port} is the Rehearsal Player's, for its chyron in OBS: give another --port, say 8786")
    if not (a.status or a.cmd): ap.error('give a status file or --cmd')

    def status():
        if a.cmd:
            out = subprocess.run(shlex.split(a.cmd), capture_output=True, text=True, timeout=60, check=True).stdout
            s = json.loads(out)
        else:
            s = json.load(open(a.status))
        s.setdefault('now', datetime.datetime.now().strftime('%H:%M'))
        return s

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kw): super().__init__(*args, directory=HERE, **kw)
        def log_message(self, *args): pass
        def do_HEAD(self): self.send_error(405)
        def do_GET(self):
            # a request from the internet, say through a port forwarded on the router, keeps its public address
            if not ipaddress.ip_address(self.client_address[0]).is_private:
                self.send_error(403); return
            if not self.path.startswith('/status'):
                page = self.path.split('?')[0].lstrip('/') or 'index.html'
                if '/' in page or page.startswith('.') or not page.endswith('.html') or not os.path.isfile(os.path.join(HERE, page)):
                    self.send_error(404); return
                return super().do_GET()
            try: b, code = json.dumps(status()).encode(), 200
            except Exception as e: b, code = json.dumps({'error': str(e)}).encode(), 500
            self.send_response(code); self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer((a.host, a.port), H) as srv:
        print(f'http://localhost:{a.port}/', flush=True)
        if a.host != '127.0.0.1':
            # the address of the interface the default route uses (Wi-Fi or Ethernet, whichever enN it is)
            route = subprocess.run(['route', '-n', 'get', 'default'], capture_output=True, text=True).stdout
            dev = next((l.split()[-1] for l in route.splitlines() if 'interface:' in l), 'en0')
            ip = subprocess.run(['ipconfig', 'getifaddr', dev], capture_output=True, text=True).stdout.strip()
            if ip: print(f'from another device on this network: http://{ip}:{a.port}/', flush=True)
        srv.serve_forever()


if __name__ == '__main__':
    main()
