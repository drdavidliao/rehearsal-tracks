"""A phone film of the dance: its settings (film.toml in the dance folder), its frames, its place in the song.

Film time and song time: film = song / speed + offset, from sync.py (work/film/sync.json).  The canvas: the pixels of the wall's reference
frame; stabilise.py gives a 2 x 3 matrix film px -> canvas px for every frame (work/film/stab.npz).
work/film/ holds only what these scripts can make again."""
import json, pathlib, pickle, subprocess, sys, tomllib
import cv2, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from table import Dance, TableError  # noqa: E402

KP = 17                                                  # COCO joints: 0 nose, 1-2 eyes, 3-4 ears, 5-6 shoulders, 7-8 elbows, 9-10 wrists, 11-12 hips, 13-14 knees, 15-16 ankles; odd = left
SURE = .3                                                # a joint's confidence below this is a guess


class Film:
    def __init__(s, folder):
        s.dance = Dance(folder)
        s.conf = tomllib.load(open(s.dance.dir / 'film.toml', 'rb'))
        s.path = s.dance.dir / s.conf['film']
        s.work = s.dance.work / 'film'
        s.work.mkdir(parents=True, exist_ok=True)

    def need(s, name, maker):
        f = s.work / name
        if not f.exists():
            raise TableError(f'{f.name} is missing: run {maker} first')
        return f

    def pose(s):
        """per frame: pts, boxes (n, 4), joints (n, 17, 3)"""
        return pickle.load(open(s.need('pose.pkl', 'pose.py'), 'rb'))

    def people(s):
        """{name: per frame None or the number of the detection that is them}"""
        return json.load(open(s.need('people.json', 'people.py name')))

    def stab(s):
        return np.load(s.need('stab.npz', 'stabilise.py'))['M']

    def sync(s):
        q = json.load(open(s.need('sync.json', 'sync.py')))
        return q['speed'], q['offset']

    def to_film(s, t):
        sp, o = s.sync()
        return np.asarray(t) / sp + o

    def pts(s):
        """every frame's time from the container: phones vary their frame rate, so a frame's number divided by 30 is wrong"""
        f = s.work / 'pts.npy'
        if f.exists() and f.stat().st_mtime > s.path.stat().st_mtime:
            return np.load(f)
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'frame=pts_time', '-of', 'csv=p=0', str(s.path)], capture_output=True, text=True, check=True).stdout
        p = np.array([float(q.strip(',')) for q in r.split()])
        np.save(f, p)
        return p

    def nearest(s, film_t):
        p = s.pts()
        i = np.clip(np.searchsorted(p, film_t), 1, len(p) - 1)
        return np.where(np.abs(p[i - 1] - film_t) <= np.abs(p[i] - film_t), i - 1, i)


class Reader:
    """frames by number, decoded forward from the start: seeking in phone video can land on another frame"""

    def __init__(s, path):
        s.path, s.cap, s.k, s.im = str(path), None, -1, None

    def __call__(s, k):
        if s.cap is None or k < s.k:
            s.cap, s.k = cv2.VideoCapture(s.path), -1
        while s.k < k:
            ok, im = s.cap.read()
            if not ok:
                raise TableError(f'the film ends before frame {k}')
            s.im, s.k = im, s.k + 1
        return s.im


def warp(M, p):
    return np.asarray(p)[..., :2] @ M[:, :2].T + M[:, 2]


def sheet(cells, cols, out):
    """pictures of one size -> a contact sheet, or several when there are many"""
    cells = cells + [np.zeros_like(cells[0])] * (-len(cells) % cols)
    cv2.imwrite(str(out), np.vstack([np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print('wrote', out)


def run(main):
    try:
        sys.exit(main())
    except TableError as e:
        sys.exit(str(e))
