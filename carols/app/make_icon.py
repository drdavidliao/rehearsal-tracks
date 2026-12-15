#!/usr/bin/env python3
"""Draws Carol Slides' icon, kin to the Rehearsal Player's (player/make_icon.py): the dark score with its blue-grey staff
and warm notes, a chord symbol above in the chyron's amber, and a sprig of holly. Writes AppIcon.icns here. Needs Pillow
and macOS's iconutil."""
import math, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 4096; K = S / 1024     # drawn large, in 1024ths, then scaled down
def px(*v): return [x * K for x in v]

AMBER, NOTE, STAFF = (242, 181, 68, 255), (255, 240, 200, 255), (122, 134, 168, 255)
GREEN, GREEN2, RED = (46, 140, 74, 255), (30, 104, 54, 255), (214, 32, 44, 255)


def leaf(d, cx, cy, length, width, angle):
    """a holly leaf: a pointed oval with three spines a side"""
    pts = []
    n = 60
    for i in range(n + 1):
        t = i / n
        x = (t - 0.5) * length
        w = width / 2 * math.sin(math.pi * t) * (1 + 0.22 * math.cos(6 * math.pi * t))   # the spines
        pts.append((x, w))
    pts += [(x, -w) for x, w in reversed(pts)]
    a = math.radians(angle)
    poly = [((cx + x * math.cos(a) - y * math.sin(a)) * K, (cy + x * math.sin(a) + y * math.cos(a)) * K) for x, y in pts]
    d.polygon(poly, fill=GREEN)
    # the midrib
    d.line([((cx - length / 2 * math.cos(a)) * K, (cy - length / 2 * math.sin(a)) * K),
            ((cx + length / 2 * math.cos(a)) * K, (cy + length / 2 * math.sin(a)) * K)], fill=GREEN2, width=int(7 * K))


def icon():
    body = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    grad = Image.linear_gradient('L').resize((S, S))
    top, bottom = (52, 54, 74), (24, 25, 36)
    fill = Image.merge('RGB', [grad.point(lambda g, a=a, b=b: a + (b - a) * g / 255) for a, b in zip(top, bottom)])
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle(px(100, 100, 924, 924), 185 * K, fill=255)
    body.paste(fill, (0, 0), mask)
    d = ImageDraw.Draw(body)
    # the chyron's amber strip down the left edge
    d.rectangle(px(100, 100, 150, 924), fill=AMBER)
    # the staff
    for i in range(5):
        y = 452 + i * 64
        d.rectangle(px(150, y - 6, 924, y + 6), fill=STAFF)
    # a chord symbol above it, in amber
    font = None
    for f in ('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'):
        if os.path.exists(f): font = ImageFont.truetype(f, int(230 * K)); break
    d.text(px(250, 175), 'G', font=font, fill=AMBER)
    # two quarter notes, in the notes' warm white
    for x, y, top in ((330, 676, 430), (560, 612, 370)):
        h = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(h).ellipse(px(x - 70, y - 48, x + 70, y + 48), fill=NOTE)
        h = h.rotate(22, center=(x * K, y * K), resample=Image.BICUBIC)
        body.alpha_composite(h)
        d.rectangle(px(x + 48, top, x + 68, y - 12), fill=NOTE)
    # holly at the top right: two leaves and three berries
    holly = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(holly)
    leaf(hd, 700, 250, 300, 128, -28)
    leaf(hd, 820, 360, 270, 116, 62)
    for x, y in ((770, 300), (820, 268), (812, 330)):
        hd.ellipse(px(x - 34, y - 34, x + 34, y + 34), fill=RED)
        hd.ellipse(px(x - 16, y - 22, x - 2, y - 8), fill=(255, 150, 150, 255))
    shadow = holly.getchannel('A').filter(ImageFilter.GaussianBlur(10 * K))
    sh = Image.new('RGBA', (S, S), (0, 0, 0, 0)); sh.putalpha(shadow.point(lambda a: a * 0.5))
    body.alpha_composite(sh, (0, int(6 * K)))
    body.alpha_composite(holly)
    # nothing outside the rounded square, then its shadow
    body.putalpha(Image.composite(body.getchannel('A'), Image.new('L', (S, S), 0), mask))
    out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    shadow = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 110), (0, int(12 * K)), mask)
    out.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14 * K)))
    out.alpha_composite(body)
    return out


here = os.path.dirname(os.path.abspath(__file__))
art = icon()
with tempfile.TemporaryDirectory() as t:
    folder = os.path.join(t, 'AppIcon.iconset'); os.mkdir(folder)
    for size in (16, 32, 128, 256, 512):
        art.resize((size, size), Image.LANCZOS).save(f'{folder}/icon_{size}x{size}.png')
        art.resize((size * 2, size * 2), Image.LANCZOS).save(f'{folder}/icon_{size}x{size}@2x.png')
    subprocess.run(['iconutil', '-c', 'icns', folder, '-o', os.path.join(here, 'AppIcon.icns')], check=True)
