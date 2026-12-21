#!/usr/bin/env python3
"""Writes a dark copy of a vector score PDF, element by element, for the player's dark mode.

    python3 player/dark_score.py "score.pdf" "score (dark).pdf"

Symbols are known by their font, or, in Verovio's PDFs, which have none, by their outline.

Notes and rests, with their stems, beams, flags, dots and accidentals, come out warm; staves, barlines, clefs, time signatures,
slurs and words come out cool. Every other color (the lesson marks, say) keeps its hue with its lightness turned over.
"""
import colorsys, math, re, sys
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, ContentStream, FloatObject, NameObject, TextStringObject, ByteStringObject

BACKGROUND = (0.118, 0.118, 0.125)
NOTE = (0.957, 0.898, 0.706)      # a slightly yellow white
OTHER = (0.620, 0.682, 0.776)     # a grey with some blue in it

# in Bravura: note heads (Dorico's own at F4BC-F4BE, the rest standard), flags, accidentals, the augmentation dot, rests
NOTE_GLYPHS = [(0xE0A0, 0xE0FF), (0xF4BC, 0xF4BE), (0xE240, 0xE25F), (0xE260, 0xE26F), (0xE1E7, 0xE1E7), (0xE4E0, 0xE4FF)]
# in the Sonata layout of Sibelius's Opus and Finale's Maestro and Helsinki: black, half and whole heads; eighth and 16th flags;
# flat, sharp, natural, double sharp and flat; the dot; whole, half, quarter, eighth, 16th and 32nd rests
SONATA_NOTES = {0xCF, 0xFA, 0x77, 0x6A, 0x4A, 0x72, 0x52, 0x62, 0x23, 0x6E, 0xDC, 0xBA, 0x2E, 0xB7, 0xEE, 0xCE, 0xE4, 0xC5, 0xA8}
SONATA_FONTS = ('Opus', 'Maestro', 'Helsinki')
# fonts that number their own characters, read off player/glyph_sheet.py's picture of them: heads, flags, accidentals, rests, dots.
# (Overture's Aloisen; its subsets that carry a ToUnicode map are renumbered and hold only clefs and barlines)
OWN_CODES = {'AloisenNew': {0x21, 0x22, 0x23, 0x41, 0x43, 0x49, 0x59, 0x61, 0x62, 0x63, 0x64, 0x74, 0x7C, 0x82},
             'AAAAAI+font000000002b56e7ea': {0x25, 0x2A, 0x2B, 0x2C, 0x2D, 0x2E, 0x2F}, 'AAAAAC+font000000002b56e7ea': {0x24},
             'AAAAAG+font000000002b56e7ea': {0x2E, 0x71}}
PATH = {b'm', b'l', b'c', b'v', b'y', b'h', b're'}
PAINT = {b'S', b's', b'f', b'F', b'f*', b'B', b'B*', b'b', b'b*', b'n'}


def flipped(rgb):
    """a color for a dark page: the same hue, its lightness turned over and kept off the extremes"""
    h, l, s = colorsys.rgb_to_hls(*rgb)
    return colorsys.hls_to_rgb(h, 0.12 + 0.8 * (1 - l), s)


def is_note_glyph(u):
    return any(a <= u <= b for a, b in NOTE_GLYPHS)


def sonata_code(u):
    """the Sonata byte of a glyph from its Unicode: a symbol font's private-use copy, or the Mac Roman character of the "Std" fonts"""
    if 0xF000 <= u < 0xF100: return u - 0xF000
    if u >= 0x80:
        try: return chr(u).encode('mac_roman')[0]
        except UnicodeEncodeError: return -1
    return u


def emmentaler_names(font):
    """LilyPond's font: code to glyph name, from its encoding"""
    enc = font.get('/Encoding')
    enc = enc.get_object() if enc is not None else None
    names, code = {}, 0
    for d in (enc.get('/Differences', []) if hasattr(enc, 'get') else []):
        if isinstance(d, (int, float)): code = int(d)
        else: names[code] = str(d).lstrip('/'); code += 1
    return names


def own_codes(base, font):
    """the font's characters that are notes, when it numbers its own"""
    if 'Aloisen' in base and '/ToUnicode' in font: return None
    return next((v for k, v in OWN_CODES.items() if k in base), None)


_shapes = None


def outline(cmds):
    """a drawn outline's corner points, in a unit box, and the box's shape (height over width); None if it's too simple to know"""
    pts = []
    for p in cmds:
        if not pts or max(abs(p[0] - pts[-1][0]), abs(p[1] - pts[-1][1])) > 1e-6: pts.append(p)
    if len(pts) < 4: return None
    x, y = [a for a, _ in pts], [b for _, b in pts]; w, h = max(x) - min(x), max(y) - min(y)
    if w <= 0 or h <= 0: return None
    return h / w, [((a - min(x)) / w, (b - min(y)) / h) for a, b in pts]


def shapes():
    """the outline of every symbol in Verovio's fonts: [(is it a note's, outline)]. Verovio's PDFs draw symbols as outlines, with no font"""
    global _shapes
    if _shapes is None:
        import glob, os, verovio
        from fontTools.pens.recordingPen import RecordingPen
        from fontTools.svgLib.path import parse_path
        _shapes = []
        for f in glob.glob(os.path.join(os.path.dirname(verovio.__file__), 'data', '*', 'E*.xml')):
            d = re.search(r' d="([^"]+)"', open(f).read())
            if not d: continue
            pen = RecordingPen(); parse_path(d.group(1), pen)
            o = outline([a[-1] for _, a in pen.value if a])
            if o: _shapes.append((is_note_glyph(int(os.path.basename(f)[:4], 16)), o))
    return _shapes


def drawn_symbol(path, ctm):
    """True: a note's symbol, False: another symbol, None: not a symbol of Verovio's"""
    if not any(op == b'c' for _, op in path): return None
    pts = [points([o], ctm)[-1] for o in path if o[0]]
    while len(path) > 1 and path[-1][1] == b'm': path, pts = path[:-1], pts[:-1]
    if [op for _, op in path if op != b'h'] == [b'm', b'c', b'c'] and len(pts) == 3:      # a dot: two half circles
        return abs(pts[0][1] - pts[1][1]) < 0.05 and math.dist(pts[0], pts[2]) < 0.05 and 0.8 < abs(pts[0][0] - pts[1][0]) < 4 or None
    o = outline(pts)
    if o is None: return None
    best, note = 0.03, None
    for n, (ratio, q) in shapes():
        if abs(ratio / o[0] - 1) > 0.06 or abs(len(q) - len(o[1])) > 2: continue
        far = max(min(max(abs(a - c), abs(b - d)) for c, d in q) for a, b in o[1])
        if n: far -= 0.005      # a whole note's head is also the tempo mark's
        if far < best: best, note = far, n
    return note


def is_note(base, uni):
    if 'Emmentaler' in base: return str(uni).startswith(('noteheads.', 'rests.', 'flags.', 'accidentals.', 'dots.'))
    if any(k in base for k in OWN_CODES): return uni == 0xE0A4
    if 'Bravura' in base or 'Leland' in base or 'FinaleMaestro' in base: return is_note_glyph(uni)
    if any(m in base for m in SONATA_FONTS) and not any(t in base for t in ('Text', 'Chord', 'Special')): return sonata_code(uni) in SONATA_NOTES
    return False


def to_unicode(font):
    """character code to Unicode, from a font's ToUnicode map"""
    if '/ToUnicode' not in font: return {}
    text = font['/ToUnicode'].get_object().get_data().decode('latin1')
    out = {}
    for block in re.findall(r'beginbfchar(.*?)endbfchar', text, re.S):
        for a, b in re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', block):
            out[int(a, 16)] = int(b[:4], 16)
    for block in re.findall(r'beginbfrange(.*?)endbfrange', text, re.S):
        # a range's target is a first code counted up from, or a list of one code each
        for a, z, b, listed in re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(?:<([0-9A-Fa-f]+)>|\[([^\]]*)\])', block):
            first = int(a, 16)
            if listed:
                for i, u in enumerate(re.findall(r'<([0-9A-Fa-f]+)>', listed)): out[first + i] = int(u[:4], 16)
            else:
                for i in range(first, int(z, 16) + 1): out[i] = int(b[:4], 16) + i - first
    return out


def embedded_unicode(font):
    """character code to Unicode from the glyph names inside an embedded TrueType font. Ghostscript renumbers a symbol font's
    characters and writes no ToUnicode (Maestro's black head, 0xCF, comes out as 0xFA, its half head's code); the names stay."""
    d = font.get('/FontDescriptor')
    data = d.get_object().get('/FontFile2') if d is not None else None
    if data is None or '/ToUnicode' in font or '/Encoding' in font: return {}
    import io
    from fontTools import agl
    from fontTools.ttLib import TTFont
    out = {}
    for table in TTFont(io.BytesIO(data.get_object().get_data()))['cmap'].tables:
        for code, name in table.cmap.items():
            u = agl.toUnicode(name)
            if u: out[code - 0xF000 if code >= 0xF000 else code] = ord(u[0])
    return out


def mul(a, b):
    return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
            a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5])


def subpaths(ops):
    out = []
    for o in ops:
        if o[1] in (b'm', b're') or not out: out.append([])
        out[-1].append(o)
    return out


def points(sub, ctm):
    pts = []
    for args, op in sub:
        v = [float(x) for x in args]
        if op == b're': v = [v[0], v[1], v[0] + v[2], v[1], v[0] + v[2], v[1] + v[3], v[0], v[1] + v[3]]
        for i in range(0, len(v) - 1, 2):
            pts.append((v[i] * ctm[0] + v[i + 1] * ctm[2] + ctm[4], v[i] * ctm[1] + v[i + 1] * ctm[3] + ctm[5]))
    return pts


def staff_ends(ops):
    """(tops and bottoms of the page's staves, y of its one-line staves), from its long level lines"""
    ys, ctm, stack, path = set(), (1, 0, 0, 1, 0, 0), [], []
    for args, op in ops:
        if op in PATH: path.append((args, op)); continue
        if op in PAINT and path:
            for sub in subpaths(path) if op != b'n' else []:
                p = points(sub, ctm); x, y = [a for a, _ in p], [b for _, b in p]
                if max(x) - min(x) > 20 and max(y) - min(y) < 0.8: ys.add(round((max(y) + min(y)) / 2, 2))
            path = []
        elif op == b'q': stack.append(ctm)
        elif op == b'Q' and stack: ctm = stack.pop()
        elif op == b'cm': ctm = mul(tuple(float(v) for v in args), ctm)
    ys = sorted(ys); ends, used = [], set()
    near = lambda y: min(ys, key=lambda v: abs(v - y))
    for a in ys:
        for b in [v for v in ys if 2.5 < v - a < 9]:
            five = [near(a + k * (b - a)) for k in range(5)]
            if len(set(five)) == 5 and all(abs(v - a - k * (b - a)) < 0.12 for k, v in enumerate(five)):
                ends += [five[0], five[-1]]; used |= set(five); break
    return ends, [v for v in ys if v not in used]


def is_barline(pts, staves):
    """a vertical line from the top or bottom of a staff to the top or bottom of a staff, or centred on a one-line staff"""
    lo, hi = min(p[1] for p in pts), max(p[1] for p in pts); ends, ones = staves
    at = lambda y: any(abs(y - e) < 0.3 for e in ends)
    return at(lo) and at(hi) or any(abs((lo + hi) / 2 - y) < 0.15 for y in ones)


def is_note_path(sub, paint, ctm, width, lily=False, staves=((), ()), big=1.0):
    """a stem (a thin vertical line) or a beam (a filled four-sided shape of a beam's thickness at both ends)"""
    pts = points(sub, ctm)
    curved = any(op in (b'c', b'v', b'y') for _, op in sub)
    if len(pts) < 2 or curved: return False
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if lily == 'gs' and paint in (b'S', b's'):
        # LilyPond through Ghostscript: a stem or beam is a box filled and then outlined, a barline a plain stroke
        if len(pts) not in (4, 5): return False
        paint = b'f'
    if paint in (b'S', b's'):
        scale = math.sqrt(abs(ctm[0] * ctm[3] - ctm[1] * ctm[2]))
        return len(pts) == 2 and max(xs) - min(xs) < 0.3 and 4 < max(ys) - min(ys) < 55 * big and width * scale < 0.55 and not is_barline(pts, staves)
    # LilyPond draws a stem as a thin filled rectangle (its systems' opening lines are the same, but much taller)
    if lily and paint in (b'f', b'F', b'f*') and len(pts) in (4, 5) and max(xs) - min(xs) < 0.5:
        return 6 < max(ys) - min(ys) < 45 * big
    if paint in (b'f', b'F', b'f*') and len(pts) in (4, 5) and max(xs) - min(xs) > 2:
        left = [p[1] for p in pts if abs(p[0] - min(xs)) < 0.3]
        right = [p[1] for p in pts if abs(p[0] - max(xs)) < 0.3]
        return len(left) >= 2 and len(right) >= 2 and 1.0 < max(left) - min(left) < 2.6 * big and 1.0 < max(right) - min(right) < 2.6 * big
    return False


def is_overture_beam(sub, paint, ctm, width):
    """Overture rules a level beam as thick lines side by side, and fills a sloping one as six-sided slices"""
    pts = points(sub, ctm); xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if any(op == b'c' for _, op in sub) or max(xs) - min(xs) > 250: return False
    if paint in (b'S', b's'): return len(pts) == 2 and max(ys) - min(ys) < 0.3 and max(xs) - min(xs) > 2 and 0.7 < width * abs(ctm[0]) < 1.3
    return paint in (b'f', b'f*') and len(pts) == 6 and max(xs) - min(xs) > 2


def recolor_form(form, writer):
    """a drawing placed on the page, such as the shop's order line on its white band: its colors turned over"""
    cs = ContentStream(form, writer); out = []
    for args, op in cs.operations:
        if op in (b'sc', b'SC', b'scn', b'SCN', b'rg', b'RG', b'g', b'G') and len(args) in (1, 3) and all(isinstance(a, (int, float)) for a in args):
            rgb = tuple(float(a) for a in args) * (3 if len(args) == 1 else 1)
            args, op = rgb_op(BACKGROUND if min(rgb) > 0.99 else OTHER if max(rgb) < 0.01 else flipped(rgb), op in (b'SC', b'SCN', b'RG', b'G'))
        out.append((args, op))
    cs.operations = out
    form.set_data(cs.get_data())


def rgb_op(rgb, stroke):
    return ([FloatObject(round(c, 4)) for c in rgb], b'RG' if stroke else b'rg')


def recolor(page, writer, lily=False):
    fonts = {}
    res = page['/Resources'].get_object()
    for k, v in (res.get('/Font') or {}).items():
        f = v.get_object()
        base = str(f.get('/BaseFont', ''))
        sonata, own = any(m in base for m in SONATA_FONTS), own_codes(base, f)
        fonts[k] = (base, {c: 0xE0A4 if c in own else 0 for c in range(256)} if own else emmentaler_names(f) if 'Emmentaler' in base else to_unicode(f) or (embedded_unicode(f) if sonata else {}),
                    2 if f.get('/Subtype') == '/Type0' else 1)
    for x in (res.get('/XObject') or {}).values():
        if x.get_object().get('/Subtype') == '/Form': recolor_form(x.get_object(), writer)
    overture = any('Aloisen' in f[0] for f in fonts.values())
    lily = lily or any('Emmentaler' in f[0] for f in fonts.values())
    cs = ContentStream(page.get_contents(), writer)
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    out = [([], b'q'), rgb_op(BACKGROUND, False),
           ([FloatObject(0), FloatObject(0), FloatObject(w), FloatObject(h)], b're'), ([], b'f'), ([], b'Q'),
           rgb_op(OTHER, False), rgb_op(OTHER, True)]      # a page that names no color draws in black
    drawn = not any(is_note(b, u) for b, uni, _ in fonts.values() for u in uni.values())      # no music font: symbols as outlines
    staves = staff_ends(cs.operations)      # (a page larger than Letter has thicker beams: `big`)
    ctm = (1, 0, 0, 1, 0, 0)
    fill, stroke = rgb_op(OTHER, False), rgb_op(OTHER, True)
    line = 1.0
    font = None
    stack = []
    path = []
    counts = {'note glyphs': 0, 'stems': 0, 'beams': 0}
    for args, op in cs.operations:
        if op in PATH:
            path.append((args, op))
            continue
        if op in PAINT and path:
            if op == b'n' or len(path) == 0:
                out += path; out.append((args, op))
            else:
                paint = b'f' if op == b'F' or drawn and op == b'B' else op
                symbol = drawn_symbol(path, ctm) if drawn and op == b'B' else None
                if symbol: counts['note glyphs'] += 1
                if symbol is not None:
                    new = NOTE if symbol else OTHER
                    out += [rgb_op(new, False), rgb_op(new, True), *path, (args, op), fill, stroke]; path = []
                    continue
                notes, others = [], []
                for sub in subpaths(path):
                    (notes if is_note_path(sub, paint, ctm, line, lily, staves, max(1.0, h / 792)) or overture and is_overture_beam(sub, paint, ctm, line) else others).append(sub)
                if others:
                    out += [o for s in others for o in s]
                    out.append((args, op))
                if notes:
                    counts['stems' if paint in (b'S', b's') else 'beams'] += len(notes)
                    out += [rgb_op(NOTE, paint in (b'S', b's'))] + ([rgb_op(NOTE, True)] if op == b'B' and drawn else [])
                    out += [o for s in notes for o in s]
                    out.append((args, op))
                    out += [stroke if paint in (b'S', b's') else fill] + ([stroke] if op == b'B' and drawn else [])
            path = []
            continue
        if op == b'q': stack.append((ctm, fill, stroke, line, font))
        elif op == b'Q' and stack: ctm, fill, stroke, line, font = stack.pop()
        elif op == b'cm': ctm = mul(tuple(float(x) for x in args), ctm)
        elif op == b'w': line = float(args[0])
        elif op == b'Tf': font = str(args[0])
        elif op in (b'cs', b'CS') and str(args[0]) != '/Pattern':
            # a newly named color space starts at black, with no color set
            new = rgb_op(OTHER, op == b'CS')
            if op == b'CS': stroke = new
            else: fill = new
            out += [(args, op), new]
            continue
        elif op in (b'scn', b'SCN', b'sc', b'SC', b'rg', b'RG') and len(args) == 3:
            rgb = tuple(float(x) for x in args)
            new = rgb_op(OTHER if max(rgb) < 0.01 else flipped(rgb), op in (b'SCN', b'SC', b'RG'))
            if new[1] == b'RG': stroke = new
            else: fill = new
            out.append(new)
            continue
        # one value is a grey: g/G, or sc/scn in a DeviceGray space (Sibelius's /CSpg). Left alone, it stays black on the
        # dark page, and once a note's colour has set RGB it is an error that viewers skip
        elif (op in (b'g', b'G') or (op in (b'sc', b'scn', b'SC', b'SCN') and isinstance(args[0], (int, float)))) \
                and len(args) == 1:
            v = float(args[0])
            new = rgb_op(OTHER if v < 0.01 else flipped((v, v, v)), op in (b'G', b'SC', b'SCN'))
            if new[1] == b'RG': stroke = new
            else: fill = new
            out.append(new)
            continue
        elif op in (b'Tj', b"'") and font in fonts:
            base, uni, width = fonts[font]
            raw = args[0]
            data = raw.original_bytes if hasattr(raw, 'original_bytes') else bytes(raw)
            codes = [int.from_bytes(data[i:i + width], 'big') for i in range(0, len(data) - width + 1, width)]
            if codes and all(is_note(base, uni.get(c, c if width == 1 else 0)) for c in codes):
                counts['note glyphs'] += 1
                out += [rgb_op(NOTE, False), (args, op), fill]
                continue
        elif op == b'TJ' and font in fonts:
            # characters with the spaces between them: cut into runs of notes and of other things, drawn one after another
            base, uni, width = fonts[font]
            runs = []
            for item in args[0]:
                if isinstance(item, (int, float)):
                    if runs: runs[-1][1].append(item)
                    else: runs.append([None, [item]])
                    continue
                data = item.original_bytes if hasattr(item, 'original_bytes') else bytes(item)
                for i in range(0, len(data) - width + 1, width):
                    c = int.from_bytes(data[i:i + width], 'big')
                    note = is_note(base, uni.get(c, c if width == 1 else 0))
                    if not runs or runs[-1][0] not in (None, note): runs.append([note, []])
                    runs[-1][0] = note
                    runs[-1][1].append(ByteStringObject(data[i:i + width]))
            if any(n for n, _ in runs):
                for n, items in runs:
                    if n: counts['note glyphs'] += 1
                    out += [rgb_op(NOTE, False) if n else fill, ([ArrayObject(items)], b'TJ')]
                out.append(fill)
                continue
        out.append((args, op))
    cs.operations = out
    page.replace_contents(cs)
    return counts


def make(src, dst):
    writer = PdfWriter(clone_from=src)
    total = {}
    made = PdfReader(src).metadata or {}
    # with another music font than its own, only the file's maker tells that LilyPond wrote it
    lily = 'LilyPond' in str(made.get('/Creator', '')) and ('gs' if 'Ghostscript' in str(made.get('/Producer', '')) else True)
    for page in writer.pages:
        for k, v in recolor(page, writer, lily).items(): total[k] = total.get(k, 0) + v
    writer.compress_identical_objects()
    with open(dst, 'wb') as f: writer.write(f)
    return total


if __name__ == '__main__':
    print(make(sys.argv[1], sys.argv[2]))
