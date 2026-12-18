"""Every line of SKILL.md at ec1e092 is in exactly one of SKILL.md, steps/*.md and README.md, apart from EDITS.
Works from the files alone (it knows nothing of how they were cut): each new file is read as runs of consecutive original
lines, and whatever is not an original line is printed as added. Blank lines are not counted.
  python3 _build/skill_split_proof.py [--rev REV] [--quiet]"""
import os, subprocess, sys
OLD = 'ec1e092'
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rev = sys.argv[sys.argv.index('--rev') + 1] if '--rev' in sys.argv else '572f7ab'      # the split as pushed
git = lambda *a: subprocess.run(['git', '-C', R, *a], capture_output=True, text=True, check=True).stdout
# original line: [(old words, new words)]
EDITS = {
 10: [("print the block below", "print `steps/readme-card.md`")],
 11: [("back to them and stop.", "back to them, whole, and stop.")],
 173: [("The numbers below are measured,", "The numbers here and in `steps/` are measured,")],
 189: [("*Scripts*,", "*Scripts*")],
 190: [("near the end, says", "in README.md says")],
 198: [("The rules in this file are prose", "The rules in this file and `steps/` are prose")],
 252: [("goes into this file", "goes into these files")],
 317: [("written anywhere here: this", "written anywhere here: the")],
 318: [("file's Steps 2.4-2.5, 3, 5, 7, 8 and 10 and its scripts' checks",
        "method's Steps 2.4-2.5, 3, 5, 7, 8 and 10 (the checklist at the end of this file) and its scripts' checks")],
 415: [("(see the appendix)", "(see the appendix, in `steps/02-vector-pdf.md`)")],
 1203: [("(the two-soloist TTBB below)", "(the two-soloist TTBB)")],
 2902: [("no-names rule above.", "no-names rule in `SKILL.md`.")],
 2966: [("**Closed score, the one the singers hold.**", "**Closed score, if that is the one the singers hold.**")],
 3026: [('(below, "Every pass of a repeat is timed on its own")', '(`10-video-timing.md`, "Every pass of a repeat is timed on its own")')],
 3263: [("(next paragraph)", '(`10-score-video.md`, "Every check goes on record")')],
 3447: [("the rule near the top says", "the rule near the top of `SKILL.md` says")],
 4426: [("(see *No song titles in this repository*)", "(see *No song titles in this repository* in `SKILL.md`)")],
}
orig = git('show', f'{OLD}:SKILL.md').split('\n')
for n, subs in EDITS.items():
    for a, b in subs:
        assert orig[n - 1].count(a) == 1, (n, a)
        orig[n - 1] = orig[n - 1].replace(a, b)
if rev != 'worktree':
    read = lambda f: git('show', f'{rev}:{f}')
    files = ['SKILL.md', 'README.md'] + [f for f in git('ls-tree', '-r', '--name-only', rev, 'steps/').split()]
else:
    read = lambda f: open(f'{R}/{f}', encoding='utf-8').read()
    files = ['SKILL.md', 'README.md'] + sorted('steps/' + f for f in os.listdir(f'{R}/steps'))
at = {}
for i, t in enumerate(orig):
    if t.strip(): at.setdefault(t, []).append(i)
readme_old = set(git('show', f'{OLD}:README.md').split('\n'))
used, added = {}, []
def follow(i):      # next non-blank original line
    i += 1
    while i < len(orig) and not orig[i].strip(): i += 1
    return i
for f in files:
    new = [t for t in read(f).split('\n') if t.strip()]
    run, runs, k = None, [], 0
    while k < len(new):
        t = new[k]
        if run is not None and follow(run) < len(orig) and orig[follow(run)] == t:
            i = follow(run)
        elif f == 'README.md' and t in readme_old and t not in ('## Scripts',):
            run = None; k += 1; continue
        else:           # start of a run: the original place whose following lines match longest
            def length(i):
                n = 0
                while k + n < len(new) and i < len(orig) and orig[i] == new[k + n]: n += 1; i = follow(i)
                return n
            c = [i for i in at.get(t, []) if i not in used]
            if not c: added.append((f, t)); run = None; k += 1; continue
            i = max(c, key=length)
            if length(i) == 1 and not any(ch.isalnum() for ch in t):      # a lone table rule of a new table
                added.append((f, t)); run = None; k += 1; continue
            runs.append([i + 1, i + 1])
        if i in used: sys.exit(f'line {i + 1} is in {used[i]} and {f}: {t}')
        used[i] = f; run = i; runs[-1][1] = i + 1; k += 1
    print(f'{f:32s}', ' '.join(f'{a}-{b}' for a, b in runs))
missing = [i + 1 for t in at for i in at[t] if i not in used]
if '--quiet' not in sys.argv:
    print('\nWording edits:')
    for n, subs in EDITS.items():
        for a, b in subs: print(f'  {n}: {a!r} -> {b!r}')
    print('\nAdded lines:')
    for f, t in added: print(f'  {f}: {t[:110]}')
total = sum(map(len, at.values()))
print(f'\n{len(used)} of {total} original lines landed, each in one file; {len(added)} lines added; {len(EDITS)} lines edited')
if missing: sys.exit(f'MISSING original lines: {sorted(missing)}')
