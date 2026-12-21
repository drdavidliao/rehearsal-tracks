#!/usr/bin/env python3
"""Pages of the print that have no staves (a note about the song, a title page), set line for line, and put before the score.

    python3 engrave/front.py engrave.json            -> ly/front.pdf, and ly/full.pdf = those pages + ly/score.pdf
    python3 engrave/front.py engrave.json --against  also says how far each line stands from the scan's (baseline and both ends)

Config "front": [{"font": "palatino", "size": 14, "lines": [[y, x0, x1, "text with <b> and <i>", align], ...]}, ...], one entry per page, in
points from the page's top left. align: "j" the line is spread from x0 to x1, "l", "r" or "c" it keeps its own spaces. A line may carry a
size of its own as a sixth item. finish: the delivered PDF is ly/full.pdf when the config has "front"."""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FONTS = {'palatino': ('/System/Library/Fonts/Palatino.ttc', (0, 2, 1, 3)), 'times': ('/System/Library/Fonts/Times.ttc', (0, 1, 2, 3))}


def face(font, b, i):
    from reportlab.pdfbase import pdfmetrics; from reportlab.pdfbase.ttfonts import TTFont
    from PIL import ImageFont
    n = f'{font}-{int(b)}{int(i)}'
    if n not in pdfmetrics.getRegisteredFontNames():
        path = FONTS[font][0]; want = {(False, False): {'Regular', 'Roman'}, (True, False): {'Bold'}, (False, True): {'Italic'}, (True, True): {'Bold Italic', 'BoldItalic'}}[(b, i)]
        k = next(k for k in range(4) if ImageFont.truetype(path, 10, index=k).getname()[1] in want); pdfmetrics.registerFont(TTFont(n, path, subfontIndex=k))
    return n


def line(c, H, font, size, y, x0, x1, text, al, dry=False):
    import engrave as E
    from reportlab.pdfbase.pdfmetrics import stringWidth as W
    words = [[]]                                                                   # words, each of one or more runs
    for t, b, i in E.runs(text):
        for k, w in enumerate(t.split(' ')):
            if k: words.append([])
            if w: words[-1].append((w, face(font, b, i)))
    ws = [sum(W(t, f, size) for t, f in w) for w in words]; sp = W(' ', face(font, False, False), size); full = sum(ws) + sp * (len(ws) - 1)
    if al == 'j': sp = (x1 - x0 - sum(ws)) / (len(ws) - 1); x = x0
    else: x = {'l': x0, 'r': x1 - full, 'c': (x0 + x1 - full) / 2}[al]
    if dry: return full
    for w, wd in zip(words, ws):
        u = x
        for t, f in w: c.setFont(f, size); c.drawString(u, H - y, t); u += W(t, f, size)
        x += wd + sp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('config'); ap.add_argument('--against', action='store_true'); a = ap.parse_args()
    from reportlab.pdfgen.canvas import Canvas; from pypdf import PdfReader, PdfWriter
    d = os.path.dirname(os.path.realpath(a.config)); cfg = json.load(open(a.config)); W, H = cfg['page']; out = os.path.join(d, 'ly', 'front.pdf'); c = Canvas(out, pagesize=(W, H))
    for p in cfg['front']:
        for y, x0, x1, text, al, *z in p['lines']: line(c, H, p.get('font', 'palatino'), z[0] if z else p['size'], y, x0, x1, text, al)
        c.showPage()
    c.save(); w = PdfWriter()
    for f in (out, os.path.join(d, 'ly', 'score.pdf')):
        for p in PdfReader(f).pages: w.add_page(p)
    w.write(os.path.join(d, 'ly', 'full.pdf')); print(f"{len(cfg['front'])} pages before the score; {len(w.pages)} in all")
    if a.against:
        import numpy as np; from measure import page_image
        Q = 200 / 72
        for n, p in enumerate(cfg['front']):
            s, m = ((page_image(f, n + 1, 200) < 130) for f in (os.path.join(d, cfg['pdf']), out))
            for y, x0, x1, text, al, *z in p['lines']:
                r = []
                for im in (s, m):
                    b = im[int((y - 11) * Q):int((y + 5) * Q), int((x0 - 12) * Q):int((x1 + 12) * Q)]; xs = np.flatnonzero(b.sum(0) > 1); r.append((b.sum(1).astype(float), xs[0] / Q if len(xs) else 0, xs[-1] / Q if len(xs) else 0))
                sh = max(range(-10, 11), key=lambda k: np.dot(r[0][0], np.roll(r[1][0], k))); print(f'  page {n + 1} y {y}: down {sh / Q:+.1f}, left end {r[0][1] - r[1][1]:+.1f}, right end {r[0][2] - r[1][2]:+.1f}  {text[:30]}')


if __name__ == '__main__': main()
