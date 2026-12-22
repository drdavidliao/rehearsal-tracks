"""Is a try in line with what was heard? python3 check_along.py PORT TAKE [speed] [from quarter] [quarters]
For a server started with CIAB_DEVICE=<a loopback device's UID, e.g. BlackHole2ch_UID>: it sings along with a take, the "voice" being the take itself come
back through the device, and measures how far the saved try is from the sound that was played, at four places (positive: the try is late). Silent."""
import json, sys, time, urllib.parse, urllib.request, io, numpy as np, subprocess
port, take = sys.argv[1:3]; speed = float((sys.argv + ['1'])[3]) if len(sys.argv) > 3 else 1.; q0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0; n = float(sys.argv[5]) if len(sys.argv) > 5 else 12
U = f'http://localhost:{port}'; get = lambda p: urllib.request.urlopen(U + p).read()
def post(d): return json.load(urllib.request.urlopen(urllib.request.Request(U + '/rec', json.dumps(d).encode(), {'Origin': U})))
t = next(x for x in json.loads(get('/state'))['takes'] if x['id'] == take); b = 60 / t['bpm']; a = t['lead_in'] + q0 * b; i = str(time.time())
s = post({'do': 'sing', 'spec': {'take': take, 'hear': 'all', 'speed': speed, 'clicks': 8 if not q0 else 0, 'per': 4, 'beat': b, 'a': a, 's': a + (0 if not q0 else 8 * b), 'z': a + n * b + (8 * b if q0 else 0), 'bars': [t['bars'][0], None], 'id': i}})
for _ in range(1200):
    s = json.loads(get('/rec'))
    if not s['on']: break
    time.sleep(.1)
print(s['tried'], s['device']); name = s['tried'] and s['tried']['name']
if not name: sys.exit(1)
def load(w): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-ac', '1', '-f', 'f32le', '-'], input=get(f'/try/{w}?name=' + urllib.parse.quote(name)), capture_output=True).stdout, np.float32).astype(float)
v, k = load('voice'), load('backing'); m = min(len(v), len(k)); L = 9600; out = []
for f in (.05, .3, .6, .85):
    o = int(m * f); w = 48000; x = k[o:o + w]; y = v[max(0, o - L):o + w + L]; c = np.fft.irfft(np.fft.rfft(y, 2 ** 18) * np.conj(np.fft.rfft(x, 2 ** 18)))[:len(y) - len(x) + 1]; j = int(np.argmax(np.abs(c))); out.append((j - (o - max(0, o - L))) / 48)
print('try after what was played, ms:', ' '.join(f'{x:+.2f}' for x in out), '|', {x: j for x, j in next(z for z in json.loads(get('/tries?take=' + urllib.parse.quote(take))) if z['name'] == name).items() if x in ('skew', 'latency', 'gain', 'seconds')})
