#!/usr/bin/env python3
"""Replay a steps file minute by minute and print the needle (estimate, band) at each moment, for the committed
milestones.py (git HEAD) and the working copy side by side, so a change to the estimate can be seen as it would have read.

    python3 needle/_build/replay_eta.py STEPS.json FROM UNTIL [STEP_MIN]     times "YYYY-MM-DD HH:MM[:SS]"
"""
import datetime, importlib.util, json, os, subprocess, sys, tempfile, contextlib, io

HERE = os.path.dirname(os.path.abspath(__file__))
NEEDLE = os.path.dirname(HERE)
REPO = os.path.dirname(NEEDLE)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def main():
    steps, t_from, t_until = sys.argv[1:4]
    step = float(sys.argv[4]) if len(sys.argv) > 4 else 1
    old_src = subprocess.run(['git', '-C', REPO, 'show', 'HEAD:needle/milestones.py'], capture_output=True, text=True,
                             check=True).stdout
    tmp = tempfile.NamedTemporaryFile('w', suffix='.py', delete=False); tmp.write(old_src); tmp.close()
    old, new = load(tmp.name, 'm_old'), load(os.path.join(NEEDLE, 'milestones.py'), 'm_new')
    spec = json.load(open(steps))
    real = old.clock()
    t, end = old.stamp(t_from, real)[0], old.stamp(t_until, real)[0]
    hm = lambda s: s[11:16] if s else '-----'
    print(f'{"now":5}  {"running":44} | {"before: ETA [band]":22} | {"after: ETA [band]":22}')
    while t <= end + 1e-9:
        row = []
        for m in (old, new):
            with contextlib.redirect_stderr(io.StringIO()):
                st = m.status(spec, t, real)
            n = st['needles'][0]
            b = n.get('band', [None, None])
            row.append(f'{hm(n["estimate"])} [{hm(b[0])}-{hm(b[1])}]')
            run = [i['name'] for i in n['items'] if i.get('state', '').startswith(('running',))] if m is old else None
            if m is old: running = (run[0] if run else '')[:44]
        print(f'{old.dated(t)[11:16]}  {running:44} | {row[0]:22} | {row[1]:22}')
        t += step
    os.unlink(tmp.name)


if __name__ == '__main__':
    main()
