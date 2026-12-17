#!/usr/bin/env python3
"""Candidate rehearsal tracks for each song in a set, found by a fuzzy search of the audio files under some folders.

    python3 carols/find_tracks.py SET-FOLDER ROOT [ROOT ...] [--out FILE]

For each song in SET-FOLDER/set.txt (its title from _build/slides.json, else the folder's name) it lists every audio file
whose path matches the title: each significant word of the title (not "the", "a", "on", ...) must match a word of the
file's name or its folder's name, exactly, as a plural, or by spelling (difflib ratio >= 0.8, words of five
letters or more), and the file is ranked by
how many matched and by what its file name says it is: Balanced / all voices first, then SSA, SATB, TTBB and the like, then a
single part; a file the sync app keeps only online is marked so. A song with no match says so. It only lists: which track a song plays is chosen by hand, written in the
song's carol.json. Nothing here knows any carol.
"""
import argparse, difflib, json, os, re, sys

AUDIO = ('.mp3', '.m4a', '.wav', '.aif', '.aiff', '.flac', '.ogg', '.aac')
SMALL = {'the', 'a', 'an', 'on', 'in', 'of', 'and', 'to', 'we', 'you', 'is', 'this', 'o', 'oh', 'it', 'all', 'ye'}
KINDS = [('balanced', r'balanced|all voices|full choir|full mix|tutti'),
         ('voicing', r'\b(ssa|ssaa|sa|satb|ttbb|tb|ttb|sab|ttbar|sstb)\b'),
         ('part', r'\b(s1|s2|a1|a2|t1|t2|b1|b2|bari|baritone|tenor|bass|soprano|alto|predominant|minus|only)\b')]


def words(s):
    return re.findall(r"[a-z0-9]+", s.lower().replace("'", ''))


def key_words(title):
    w = [x for x in words(title) if x not in SMALL]
    return w or words(title)


def matches(word, path_words):
    for p in path_words:
        if p == word or p in (word + 's', word + 'es') or word in (p + 's', p + 'es'):
            return True
        if len(word) >= 5 and len(p) >= 5 and difflib.SequenceMatcher(None, word, p).ratio() >= 0.8:
            return True
    return False


def online_only(path):
    # a file the sync app keeps only online (macOS marks it dataless): loading it would wait on a download
    try: return bool(os.stat(path).st_flags & 0x40000000)
    except (OSError, AttributeError): return False


def kind(path):
    low = os.path.basename(path).lower()
    for name, rx in KINDS:
        if re.search(rx, low): return name
    return 'other'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('set'); ap.add_argument('roots', nargs='+'); ap.add_argument('--out')
    a = ap.parse_args()
    files = []
    for root in a.roots:
        for d, dirs, fs in os.walk(root):
            dirs[:] = [x for x in dirs if not x.startswith('.') and not x.endswith('.logicx')]
            files += [os.path.join(d, f) for f in fs if f.lower().endswith(AUDIO)]
    # the file's own name and its folder's: a whole path matches too much ("Full Choir Access", a season's folder)
    pw = {f: set(words(os.path.basename(f) + ' ' + os.path.basename(os.path.dirname(f)))) for f in files}
    out = []
    for line in open(os.path.join(a.set, 'set.txt'), encoding='utf-8'):
        folder = line.strip()
        if not folder or folder.startswith('#'): continue
        sj = os.path.join(a.set, folder, '_build', 'slides.json')
        title = json.load(open(sj))['title'] if os.path.exists(sj) else folder
        kw = key_words(title)
        hits = []
        for f in files:
            n = sum(matches(w, pw[f]) for w in kw)
            if n == len(kw):
                hits.append((['balanced', 'voicing', 'part', 'other'].index(kind(f)), f))
        hits.sort()
        out.append(f'## {title}\n')
        out += [f'- [{kind(f)}] {f}' + (' (online only)' if online_only(f) else '') for _, f in hits] or ['- nothing found']
        out.append('')
    text = '\n'.join(out) + '\n'
    if a.out: open(a.out, 'w', encoding='utf-8').write(text)
    else: sys.stdout.write(text)


if __name__ == '__main__':
    main()
