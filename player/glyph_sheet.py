#!/usr/bin/env python3
"""Draws every symbol a PDF uses from its embedded TrueType fonts, with its code and how often it's used, to see which are notes
when dark_score.py doesn't know the music font:  DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python3 player/glyph_sheet.py score.pdf out.png"""
import io, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pypdf import PdfWriter
from pypdf.generic import ContentStream
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
import cairosvg
w = PdfWriter(clone_from=sys.argv[1]); C = collections.Counter(); O = {}; items = []
for p in w.pages:
    F = {k: v.get_object() for k, v in p['/Resources'].get_object()['/Font'].items()}; font = None; st = []
    for a, op in ContentStream(p.get_contents(), w).operations:
        if op == b'q': st.append(font)
        elif op == b'Q' and st: font = st.pop()
        elif op == b'Tf': font = str(a[0])
        elif op in (b'Tj', b"'", b'TJ'):
            o = F[font]; b = str(o['/BaseFont'])
            if 'Times' in b or 'Helvetica' in b or 'Arial' in b: continue
            O[b] = o
            for r in (a[0] if op == b'TJ' else [a[0]]):
                if not isinstance(r, (int, float)):
                    for c in (r.original_bytes if hasattr(r, 'original_bytes') else bytes(r)): C[b, c] += 1
for b, o in O.items():
    d = o['/FontDescriptor'].get_object()
    if '/FontFile2' not in d: print(b, 'has no TrueType file inside'); continue
    t = TTFont(io.BytesIO(d['/FontFile2'].get_object().get_data())); gs = t.getGlyphSet(); cm = {}
    for tb in t['cmap'].tables: cm.update({(k - 0xF000 if k >= 0xF000 else k): v for k, v in tb.cmap.items()})
    cs = [(c, n) for (bb, c), n in sorted(C.items()) if bb == b]; print(b, len(cs), 'codes')
    for c, n in cs:
        pen = SVGPathPen(gs)
        if c in cm: gs[cm[c]].draw(pen)
        items.append((f'{b[1:7]} {c:#x} x{n}', pen.getCommands(), t['head'].unitsPerEm))
W, h = 12, 110; svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 110}" height="{h * (len(items) // W + 1)}"><rect width="100%" height="100%" fill="white"/>'
for i, (l, p, u) in enumerate(items):
    x, y = i % W * 110, i // W * h; k = 36 / u
    svg += f'<rect x="{x}" y="{y}" width="110" height="{h}" fill="none" stroke="#ccc"/><g transform="translate({x + 40},{y + 62}) scale({k},{-k})"><path d="{p}"/></g><text x="{x + 3}" y="{y + h - 5}" font-size="11" fill="red">{l}</text>'
cairosvg.svg2png(bytestring=(svg + '</svg>').encode(), write_to=sys.argv[2])
