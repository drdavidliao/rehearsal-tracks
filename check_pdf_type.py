#!/usr/bin/env python3
"""Tell whether a score PDF is vector (extractable) or a scan (needs OMR).
Also names each music font it finds and where its glyphs are mapped."""
import sys, pdfplumber
# music font name -> where its code points are read (SKILL.md Step 0)
FONTS = {'Opus': 'SKILL appendix (Opus)', 'Helsinki': 'SKILL appendix (Opus, via Mac Roman)',
         'Maestro': 'music_fonts.py', 'Petrucci': 'music_fonts.py',
         'Sonata': 'music_fonts.py', 'AloisenNew': 'music_fonts.py (by glyph name)',
         'Bravura': 'SMuFL code points', 'Leland': 'SMuFL code points', 'Emmentaler': 'glyph names in the encoding',
         'November': 'not mapped'}
def verdict(path):
    with pdfplumber.open(path) as pdf:
        pages = pdf.pages[:4]
        glyphs = sum(len(p.chars) for p in pages)
        paths  = sum(len(p.lines) + len(p.curves) + len(p.rects) for p in pages)
        images = sum(len(p.images) for p in pages)
        found  = {}
        for p in pages:
            for c in p.chars:
                k = next((k for k in FONTS if k in c['fontname']), None)
                if k: found[c['fontname'].split('+')[-1]] = FONTS[k]
        music  = sum(1 for p in pages for c in p.chars if any(k in c['fontname'] for k in FONTS))
        lyr    = glyphs - music
    if music > 200 and paths > 200:
        v = 'VECTOR - fully extractable, OMR adds nothing'
    elif glyphs > 200 and paths > 200:
        v = 'VECTOR (unrecognised music font) - probably extractable'
    elif images and glyphs < 50:
        v = 'SCAN - pixels only, OMR is the only option'
    else:
        v = 'MIXED / uncertain - inspect by hand'
    return dict(file=path.split('/')[-1], music_glyphs=music, text_glyphs=lyr,
                vector_paths=paths, embedded_images=images, verdict=v, fonts=found)
for f in sys.argv[1:]:
    r = verdict(f)
    print(f"{r['file']}\n  music glyphs {r['music_glyphs']:6d} | other text {r['text_glyphs']:6d} | "
          f"vector paths {r['vector_paths']:6d} | images {r['embedded_images']}\n  -> {r['verdict']}")
    for name, how in sorted(r['fonts'].items()): print(f"     {name}: {how}")
    print()
