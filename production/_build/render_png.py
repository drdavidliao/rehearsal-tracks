#!/usr/bin/env python3
"""Render lighting-safety-card.html to a PNG with headless Chrome.

Usage: render_png.py [dark|light] [width_css_px]
Writes ../lighting-safety-card-<theme>.png, cropped to the card plus a margin.
"""
import subprocess, sys, tempfile, pathlib
from PIL import Image, ImageChops

here = pathlib.Path(__file__).resolve().parent
src = here.parent / "lighting-safety-card.html"
theme = sys.argv[1] if len(sys.argv) > 1 else "dark"
width = int(sys.argv[2]) if len(sys.argv) > 2 else 940
out = here.parent / f"lighting-safety-card-{theme}.png"
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

page = (f'<!doctype html><html data-theme="{theme}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width"></head><body>'
        + src.read_text() + '</body></html>')
with tempfile.TemporaryDirectory() as td:
    tmp = pathlib.Path(td) / "card.html"; tmp.write_text(page)
    raw = pathlib.Path(td) / "raw.png"
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", f"--window-size={width},3000",
                    "--virtual-time-budget=8000", f"--screenshot={raw}", tmp.as_uri()],
                   check=True, capture_output=True)
    im = Image.open(raw).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((2, 2)))
    box = ImageChops.difference(im, bg).getbbox()
    pad = 32
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    im.crop(box).save(out)
print(out)
