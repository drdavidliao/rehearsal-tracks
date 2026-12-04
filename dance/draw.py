"""Shared drawing: colours, fonts, the shoe, anti-aliased shapes on numpy pictures (RGB throughout)."""
import functools, subprocess, sys
import cv2, numpy as np
from PIL import ImageFont
from table import fwd, right

LEFT, RIGHT = (60, 200, 255), (255, 150, 40)             # left foot cyan, right foot orange, in every picture
FOOT = {'L': LEFT, 'R': RIGHT}
YELLOW, WHITE, GREEN, PINK = (255, 214, 70), (245, 245, 250), (120, 225, 110), (255, 120, 110)
DARK, PANEL = (30, 28, 34), (18, 17, 22)


@functools.lru_cache(None)
def _font_file(bold):
    for fam in ('Carlito', 'Lato', 'Liberation Sans', 'Arial', 'DejaVu Sans'):
        try:
            r = subprocess.run(['fc-match', '-f', '%{family}|%{file}', f'{fam}:style={"Bold" if bold else "Regular"}'], capture_output=True, text=True).stdout
        except FileNotFoundError:
            break
        if fam.lower() in r.split('|')[0].lower():
            return r.split('|')[1]
    for f in (f'/System/Library/Fonts/Supplemental/Arial{" Bold" if bold else ""}.ttf', f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if bold else ""}.ttf'):
        try:
            ImageFont.truetype(f, 10)
            return f
        except OSError:
            pass
    sys.exit('no font: install Carlito, Lato, Liberation Sans, Arial or DejaVu Sans')


@functools.lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype(_font_file(bold), size)


def mix(c, a, b=DARK):
    """colour c at strength a over b"""
    return tuple(int(round(a * u + (1 - a) * v)) for u, v in zip(c, b))


def _smooth(p):
    for _ in range(3):
        p = np.stack([.75 * p + .25 * np.roll(p, -1, 0), .25 * p + .75 * np.roll(p, -1, 0)], 1).reshape(-1, 2)
    return p


# the right sole, feet: x to the outside, y towards the toes; 1.06 ft long
SOLE = _smooth(1.06 * np.array([(-.10, -.47), (0, -.50), (.10, -.47), (.145, -.36), (.135, -.15), (.14, .05), (.185, .24), (.175, .38), (.10, .48),
                                (-.02, .50), (-.12, .44), (-.165, .30), (-.155, .10), (-.12, -.10), (-.135, -.33)]))


def on_foot(q, pts, f='R'):
    """points given on the sole (outside, forward) -> room, for a foot at q = (x, y, angle, ...)"""
    pts = np.atleast_2d(pts) * ([1, 1] if f == 'R' else [-1, 1])
    return np.asarray(q[:2]) + pts[:, :1] * right(q[2]) + pts[:, 1:] * fwd(q[2])


def sole(f, q, scale=1.0):
    return on_foot(q, SOLE * scale, f)


def ip(p):
    return np.round(np.asarray(p) * 16).astype(np.int32)


def poly(im, p, col, a=1.0):
    if a >= 1:
        cv2.fillPoly(im, [ip(p)], col, cv2.LINE_AA, 4)
    elif a > 0:
        h, w = im.shape[:2]
        x0, y0 = np.clip(p.min(0).astype(int) - 3, 0, [w, h])
        x1, y1 = np.clip(p.max(0).astype(int) + 4, 0, [w, h])
        if x1 > x0 and y1 > y0:
            roi = im[y0:y1, x0:x1]
            o = roi.copy()
            cv2.fillPoly(o, [ip(p - [x0, y0])], col, cv2.LINE_AA, 4)
            cv2.addWeighted(o, a, roi, 1 - a, 0, roi)


def line(im, p, col, w, closed=False):
    cv2.polylines(im, [ip(p)], closed, col, w, cv2.LINE_AA, 4)


def dashed(im, p, col, w, dash=14):
    p = np.vstack([p, p[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for a in np.arange(0, d[-1], 2 * dash):
        u = np.linspace(a, min(a + dash, d[-1]), 5)
        line(im, np.column_stack([np.interp(u, d, p[:, 0]), np.interp(u, d, p[:, 1])]), col, w)


def arrow_head(p, size, wide=.65):
    """triangle at the end of the line p, pointing along it"""
    u = p[-1] - p[-min(4, len(p))]
    u = u / max(np.linalg.norm(u), 1e-6)
    n = np.array([-u[1], u[0]])
    return np.array([p[-1] + u * size, p[-1] + n * size * wide, p[-1] - n * size * wide])


def circle(c, r, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def mid(d, x, y, s, f, col):
    d.text((x - d.textlength(s, font=f) / 2, y), s, font=f, fill=col)


def fit(d, s, width, sizes, bold=True):
    """the largest of the sizes at which s is no wider than width"""
    return next((font(q, bold) for q in sizes if d.textlength(s, font=font(q, bold)) <= width), font(sizes[-1], bold))
