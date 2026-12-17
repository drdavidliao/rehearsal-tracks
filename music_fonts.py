#!/usr/bin/env python3
"""What each glyph of a non-SMuFL music font in a vector PDF is: a SMuFL glyph name for every char pdfplumber reports.

    import music_fonts
    mf = music_fonts.Fonts('score.pdf')          # reads the PDF's font resources once
    mf.symbol(c['fontname'], c['text'])            # 'noteheadBlack', 'rest8th', 'gClef8vb', ... or None
    music_fonts.HEADS, music_fonts.RESTS           # the symbol names that are noteheads / rests

Families (the font's base name, after the subset prefix):
  sonata     Opus, Helsinki (Sibelius), Maestro, Petrucci (Finale): one byte layout. Codes are bytes:
             the old fonts write them at U+F0xx, the others come back through the Mac Roman table (U+0153 = 0xCF).
  maestroperc  MaestroPercussion (Finale's percussion noteheads).
  aloisen    AloisenNew (Overture). Read by the glyph's name in the embedded font: a PDF writer that puts glyphs its
             encoding lacks in a second, symbolic subset numbers them from 0x21 in order of first use and gives them a
             made-up text ("#" there was a bass clef, in the next subset "#" is a natural), so the text alone is
             ambiguous. The name ("c129") is the same in every subset.
Every entry was identified by rendering the glyph from the embedded font and from a crop of the page (2026-12-16;
two Finale exports, one Overture 4 export), except the few marked as taken from the repo's earlier tables. A code
not in a table gives None: add it after looking at it, never guess. Other Sonata-like fonts (Engraver, Sonata) are
not assumed to share the layout until looked at.
SMuFL fonts (Bravura, Leland, ...) are not here: their code points are SMuFL's own. Dorico: dorico_reader.py.
"""
import io, re

# ------------------------------------------------------------------ the maps
# Seen and looked at in two Finale exports (Maestro, Petrucci): the glyph drawn from the embedded font and a page crop.
SONATA = {
    0x23: 'accidentalSharp', 0x62: 'accidentalFlat', 0x6E: 'accidentalNatural',
    0x26: 'gClef', 0x3F: 'fClef', 0x56: 'gClef8vb', 0x8B: 'unpitchedPercussionClef1',
    0xCF: 'noteheadBlack', 0xFA: 'noteheadHalf', 0x77: 'noteheadWhole',
    0xB7: 'restWhole', 0xEE: 'restHalf', 0xCE: 'restQuarter', 0xE4: 'rest8th', 0xC5: 'rest16th',
    0x6A: 'flag8thUp', 0x4A: 'flag8thDown', 0x72: 'flag16thUp', 0x52: 'flag16thDown',
    0x2E: 'augmentationDot',     # also a staccato: told apart by place (over/under a head vs 1.6-2 SP right of it)
    0x32: 'timeSig2', 0x34: 'timeSig4',
    0x55: 'fermataAbove', 0x3E: 'articAccentAbove', 0x2C: 'breathMarkComma',
    0x70: 'dynamicPiano', 0x66: 'dynamicForte', 0x50: 'dynamicMP', 0x46: 'dynamicMF',
    0x25: 'segno', 0xDE: 'coda', 0xBE: 'tremolo3',
    0x68: 'metNoteHalfUp',       # the note of a metronome mark, set small
    0x7E: 'wiggleTrill',         # a wavy-line segment: a run draws a trill line, or a glissando (seen)
    0x2B: 'csymAugmented',       # the small "+" of a chord symbol (G+/E)
}
# Earlier identifications kept in the repo (SKILL.md's Opus appendix; completeness_check.py's tables, 2026-11-14),
# not seen in this run's PDFs:
SONATA.update({0x33: 'timeSig3', 0x75: 'fermataBelow', 0x5E: 'articMarcatoAbove', 0x2D: 'articTenutoAbove',
               0x22: 'caesura', 0xC0: 'noteheadXBlack', 0xC4: 'dynamicFF', 0xA7: 'dynamicSforzato',
               0xF9: 'articAccentStaccatoAbove', 0xDF: 'articAccentStaccatoBelow'})
# MaestroPercussion: its own layout for the heads it has
MAESTRO_PERCUSSION = {0xCF: 'noteheadBlack', 0x77: 'noteheadWhole', 0x78: 'noteheadXBlack',
                      # both draw a circled X; by their use in the Finale export read so far (B, 16 Dec 2026): 'X' a
                      # stemmed half-value head (bars filling only as half notes), 'Y' a stemless whole
                      0x58: 'noteheadCircleXHalf', 0x59: 'noteheadCircleXWhole', 0x66: 'noteheadCircledBlack'}
# AloisenNew (Overture 4), by glyph name; seen and looked at in one export
ALOISEN = {
    'exclam': 'accidentalSharp', 'quotedbl': 'accidentalFlat', 'numbersign': 'accidentalNatural',
    'c128': 'gClef', 'c129': 'fClef', 'dagger': 'gClef8vb',
    'three': 'timeSig3', 'four': 'timeSig4',
    't': 'noteheadBlack', 'bar': 'noteheadHalf', 'A': 'noteheadWhole',
    'a': 'restWhole', 'b': 'restHalf', 'c': 'restQuarter', 'd': 'rest8th',
    'I': 'flag8thUp', 'Y': 'flag8thDown',
    'Ccedilla': 'augmentationDot', 'oacute': 'tuplet3',
    'bullet': 'dynamicForte', 'trademark': 'dynamicMF',
    'C': 'metNoteQuarterUp',
    'onequarter': 'bracket', 'semicolon': 'bracketTop', 'less': 'bracketBottom',   # the system bracket and its hooks
    'greater': 'brace', 'question': 'brace',          # the two halves of a piano brace, set at any size
    '.null': 'noGlyph',     # an empty glyph (no outline) set at the page's corner: nothing printed
}
ALOISEN_MACROMAN = {0x21: 'exclam', 0x22: 'quotedbl', 0x23: 'numbersign', 0x33: 'three', 0x34: 'four',
                    0x3B: 'semicolon', 0x3C: 'less', 0x3E: 'greater', 0x3F: 'question', 0x41: 'A', 0x43: 'C',
                    0x49: 'I', 0x59: 'Y', 0x61: 'a', 0x62: 'b', 0x63: 'c', 0x64: 'd', 0x74: 't', 0x7C: 'bar',
                    0x82: 'Ccedilla', 0x97: 'oacute', 0xA0: 'dagger', 0xA5: 'bullet', 0xAA: 'trademark'}

HEADS = {'noteheadBlack', 'noteheadHalf', 'noteheadWhole', 'noteheadDoubleWhole'}
X_HEADS = {'noteheadXBlack', 'noteheadXHalf', 'noteheadXWhole'}
RESTS = {'restWhole', 'restHalf', 'restQuarter', 'rest8th', 'rest16th', 'rest32nd'}


def family(fontname):
    f = fontname.split('+')[-1]
    if f.startswith('AloisenNew'): return 'aloisen'
    if f.startswith('MaestroPercussion'): return 'maestroperc'
    if f.startswith('Maestro') and not any(k in f for k in ('Times', 'Text', 'Wide', 'Timpani')): return 'sonata'
    for fam in ('Opus', 'Helsinki', 'Petrucci'):
        if f.startswith(fam):
            rest = f[len(fam):]
            if rest in ('', 'Std'): return 'sonata'
    return None


def sonata_byte(text):
    cp = ord(text[0])
    if 0xF000 <= cp <= 0xF0FF: return cp - 0xF000
    try: return text[0].encode('mac_roman')[0]
    except UnicodeEncodeError: return None


# ------------------------------------------------------------------ reading the PDF's subsets
def _fonts_of(res, out, seen):
    if res is None: return
    res = res.get_object()
    for v in (res.get('/Font') or {}).values():
        f = v.get_object(); base = str(f.get('/BaseFont', '')).lstrip('/')
        if base not in out: out[base] = f
    for v in (res.get('/XObject') or {}).values():
        x = v.get_object()
        if x.get('/Subtype') == '/Form' and id(x) not in seen:
            seen.add(id(x)); _fonts_of(x.get('/Resources'), out, seen)


def _tounicode(f):
    """{code: text} from a font's ToUnicode CMap (bfchar and bfrange)"""
    tu = f.get('/ToUnicode')
    if tu is None: return {}
    s = tu.get_object().get_data().decode('latin-1')
    out = {}
    for blk in re.findall(r'beginbfchar(.*?)endbfchar', s, re.S):
        for a, b in re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            out[int(a, 16)] = bytes.fromhex(b).decode('utf-16-be')
    for blk in re.findall(r'beginbfrange(.*?)endbfrange', s, re.S):
        for a, b, c in re.findall(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            u = int(c, 16)
            for k in range(int(a, 16), int(b, 16) + 1): out[k] = chr(u + k - int(a, 16))
    return out


def subset_tables(pdf):
    """{subset font name: {text pdfplumber reports: (code, glyph name, Sonata byte or None)}} for the music-font
    subsets in a PDF whose glyph names are needed (AloisenNew), read from the embedded fonts"""
    import pypdf
    from fontTools.ttLib import TTFont
    fonts, seen = {}, set()
    for pg in pypdf.PdfReader(pdf).pages:
        _fonts_of(pg.get('/Resources'), fonts, seen)
    out = {}
    for base, f in fonts.items():
        if family(base) is None: continue
        fd = f.get('/FontDescriptor')
        ff = fd and fd.get_object().get('/FontFile2')
        if ff is None: continue
        try: tt = TTFont(io.BytesIO(ff.get_object().get_data()), lazy=True)
        except Exception: continue
        cmap = {}
        for t in tt['cmap'].tables:
            for k, g in t.cmap.items():
                cmap.setdefault(k & 0xFF if (t.platformID, t.platEncID) == (3, 0) else k, g)
        enc = str(f.get('/Encoding'))
        tu = _tounicode(f)
        tab = {}
        for code in range(int(f.get('/FirstChar', 0)), int(f.get('/LastChar', 255)) + 1):
            g = cmap.get(code)
            if g is None and enc == '/MacRomanEncoding':
                # a Mac Roman subset may carry a (3,1) table keyed by Unicode instead
                try: g = cmap.get(ord(bytes([code]).decode('mac_roman')))
                except Exception: g = None
            if g is None or g == '.notdef' and code not in tu: continue
            if code in tu: text = tu[code]
            elif enc == '/MacRomanEncoding': text = bytes([code]).decode('mac_roman')
            elif enc == '/WinAnsiEncoding': text = bytes([code]).decode('cp1252', 'replace')
            else: text = chr(code)
            tab[text] = (code, g, sonata_byte(text))
        out[base] = tab
    return out


class Fonts:
    """the glyphs of one PDF's music fonts"""
    def __init__(self, pdf):
        self.tables = {}
        self.pdf = pdf
        self._read = False

    def _load(self):
        if not self._read:
            self._read = True
            try: self.tables = subset_tables(self.pdf)
            except Exception: self.tables = {}

    def symbol(self, fontname, text):
        fam = family(fontname)
        if fam is None or not text: return None
        if fam == 'sonata':
            b = sonata_byte(text)
            return SONATA.get(b)
        if fam == 'maestroperc':
            return MAESTRO_PERCUSSION.get(sonata_byte(text))
        if fam == 'aloisen':
            self._load()
            e = self.tables.get(fontname, {}).get(text)
            if e: return ALOISEN.get(e[1])
            b = sonata_byte(text)       # no embedded names: a Mac Roman subset's byte
            return ALOISEN.get(ALOISEN_MACROMAN.get(b))
        return None
