"""Checks SKILL.md's index and job table against the files. Run from anywhere: python3 _build/skill_check.py"""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
main = open(f'{R}/SKILL.md', encoding='utf-8').read()
bad = []
n = len(main.splitlines())
if n >= 500: bad.append(f'SKILL.md has {n} lines (500 or more)')

# headings: section number -> files that have it (fenced code skipped)
where = {}
names = ['SKILL.md'] + sorted('steps/' + f for f in os.listdir(f'{R}/steps') if f.endswith('.md'))
for f in names:
    t = re.sub(r'^```.*?^```', '', open(f'{R}/{f}', encoding='utf-8').read(), flags=re.M | re.S)
    for m in re.finditer(r'^##+ (?:Step )?(\d+(?:\.\d+[a-z]?)?)\b', t, re.M):
        where.setdefault(m.group(1), []).append(f)

# index rows: | `file` | 7 title; 7.1 title; ... |
index = {}
table = main.split('## Index:', 1)[1].split('\n## ', 1)[0]
for f, cell in re.findall(r'^\| (\(this file\)|`[^`]+`) \| (.*) \|$', table, re.M):
    f = 'SKILL.md' if f.startswith('(') else 'steps/' + f.strip('`')
    index[f] = re.findall(r'(?:^|; )(\d+(?:\.\d+[a-z]?)?)\b', cell)
for f in names:
    if f not in index: bad.append(f'{f} is not in the index')
for f, nums in index.items():
    if not os.path.exists(f'{R}/{f}'): bad.append(f'index names {f}, which does not exist')
    for s in nums:
        if f not in where.get(s, []): bad.append(f'index puts {s} in {f}; its heading is in {where.get(s, "no file")}')
for s, fs in where.items():
    for f in fs:
        if s not in index.get(f, []): bad.append(f'{s} is in {f} but not in its index row')
    if len(fs) > 1 and s != '10': bad.append(f'{s} has a heading in {fs}')

# every file named in the job table and the rest of SKILL.md's new tables
jobs = main.split('## Which files to open', 1)[1].split('\n## ', 1)[0]
named = set(re.findall(r'`([\w./-]+\.(?:md|py))`', jobs)) - {'DESIGN.md', 'README.md'}
for f in sorted(named):
    if not any(os.path.exists(f'{R}/{p}{f}') for p in ('', 'steps/')): bad.append(f'the job table names {f}, which does not exist')
for d in re.findall(r'`(\w+/)`', jobs):
    if d != 'steps/' and not os.path.exists(f'{R}/{d}README.md'): bad.append(f'the job table sends to {d}README.md, which does not exist')
for f in names:
    if f.startswith('steps/') and f.split('/')[1] not in named | {'readme-card.md', 'history.md'}: bad.append(f'no job opens {f}')
# section numbers in the checklist
for s in set(re.findall(r'(?<![\w.])(\d+\.\d+[a-z]?)\b', main.split('## Checklist:', 1)[1])):
    if s not in where: bad.append(f'the checklist names {s}, which has no heading')
print('\n'.join(bad) or f'ok: {n} lines in SKILL.md, {len(where)} sections, {len(index)} index rows, {len(named)} files in the job table')
sys.exit(bool(bad))
