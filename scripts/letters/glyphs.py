"""Letters drawn from fonts as SVG outlines: Latin and Greek letters in GFS Didot Italic (Greek Font Society, OFL), whose Latin is a
Didot italic and whose φ has the open form engraved on the plates; primes (absent from it) in Old Standard Italic (OFL).
'lat' and 'grc' are kept apart so that the two alphabets get their own size (relabel.py)."""
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
FONTS = {'lat': TTFont('/usr/share/fonts/opentype/didot/GFSDidotItalic.otf'), 'grc': TTFont('/usr/share/fonts/opentype/didot/GFSDidotItalic.otf'),
         'prime': TTFont('/home/claude/repro/stand/OldStandard-Italic.ttf')}
CMAP = {k: f.getBestCmap() for k, f in FONTS.items()}; GS = {k: f.getGlyphSet() for k, f in FONTS.items()}
UPM = {k: f['head'].unitsPerEm for k, f in FONTS.items()}
def font_of(ch): return 'prime' if ch in '′″‴' else 'grc' if 0x370 <= ord(ch) <= 0x3ff else 'lat'
def run(text):
    """glyphs of the text on one line, in em units (y up): list of (font, glyph name, x offset), total advance."""
    x = 0.0; out = []
    for ch in text:
        if ch == ' ': x += 0.25; continue
        f = font_of(ch); g = CMAP[f][ord(ch)]
        if f == 'prime': x -= 0.04 if not out or out[-1][0] != 'prime' else 0.13      # primes set close, as engraved
        out.append((f, g, x)); x += GS[f][g].width / UPM[f]
    return out, x
def bounds(text):
    gl, _ = run(text); b = None
    for f, g, x in gl:
        bp = BoundsPen(GS[f]); GS[f][g].draw(TransformPen(bp, (1 / UPM[f], 0, 0, 1 / UPM[f], x, 0)))
        if bp.bounds:
            x0, y0, x1, y1 = bp.bounds; b = (x0, y0, x1, y1) if b is None else (min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1))
    return b      # em units, y up
def path(text, size, cx, cy, fmt=lambda v: '%.1f' % v):
    """SVG path data of the text at size (units per em), its ink box centred on (cx, cy) in SVG coordinates (y down)."""
    x0, y0, x1, y1 = bounds(text); ox = cx - size * (x0 + x1) / 2; oy = cy + size * (y0 + y1) / 2
    gl, _ = run(text); d = ''
    for f, g, x in gl:
        sp = SVGPathPen(GS[f], ntos=fmt); k = size / UPM[f]
        GS[f][g].draw(TransformPen(sp, (k, 0, 0, -k, ox + size * x, oy))); d += sp.getCommands()
    return d
def main_font(text): return font_of(next(c for c in text if c.isalpha()))
