"""Assemble an OpenType font (CFF outlines) from glyph outlines and metrics in font units."""
import sys, pickle, numpy as np
sys.path.insert(0, '/home/claude/font'); import outline
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.recordingPen import RecordingPen
NAMES = {'.': 'period', ',': 'comma', '-': 'hyphen', '’': 'quoteright', '‘': 'quoteleft', '(': 'parenleft', ')': 'parenright', '—': 'emdash', '–': 'endash', ';': 'semicolon', ':': 'colon',
         '?': 'question', '!': 'exclam', '*': 'asterisk', '°': 'degree', 'º': 'ordmasculine', '′': 'minute', '″': 'second', '«': 'guillemotleft', '»': 'guillemotright', '“': 'quotedblleft', '”': 'quotedblright',
         '[': 'bracketleft', ']': 'bracketright', '/': 'slash', '=': 'equal', '+': 'plus', '×': 'multiply', '§': 'section', '&': 'ampersand', '%': 'percent', "'": 'quotesingle', '"': 'quotedbl',
         '0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine',
         'é': 'eacute', 'è': 'egrave', 'ê': 'ecircumflex', 'ë': 'edieresis', 'à': 'agrave', 'â': 'acircumflex', 'ä': 'adieresis', 'î': 'icircumflex', 'ï': 'idieresis', 'ô': 'ocircumflex', 'ö': 'odieresis',
         'ù': 'ugrave', 'û': 'ucircumflex', 'ü': 'udieresis', 'ç': 'ccedilla', 'œ': 'oe', 'æ': 'ae', 'É': 'Eacute', 'È': 'Egrave', 'Ê': 'Ecircumflex', 'À': 'Agrave', 'Â': 'Acircumflex', 'Ç': 'Ccedilla', 'Œ': 'OE', 'Æ': 'AE',
         'Ô': 'Ocircumflex', 'Î': 'Icircumflex', 'Ù': 'Ugrave', 'Û': 'Ucircumflex', 'ffi': 'f_f_i', 'ffl': 'f_f_l', 'ff': 'f_f', 'fi': 'f_i', 'fl': 'f_l',
         'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta', 'ε': 'epsilon', 'ζ': 'zeta', 'η': 'eta', 'θ': 'theta', 'ι': 'iota', 'κ': 'kappa', 'λ': 'lambda', 'μ': 'mu', 'ν': 'nu', 'ξ': 'xi', 'ο': 'omicron',
         'π': 'pi', 'ρ': 'rho', 'σ': 'sigma', 'ς': 'sigmafinal', 'τ': 'tau', 'υ': 'upsilon', 'φ': 'phi', 'χ': 'chi', 'ψ': 'psi', 'ω': 'omega'}
LIGCP = {'ff': 0xFB00, 'fi': 0xFB01, 'fl': 0xFB02, 'ffi': 0xFB03, 'ffl': 0xFB04}
def gname(key):
    base, _, suf = key.partition('.') if (len(key) > 1 and '.' in key[1:]) else (key, '', '')
    n = NAMES.get(base) or (base if (len(base) == 1 and base.isascii() and base.isalpha()) else None) or ('uni%04X' % ord(base) if len(base) == 1 else base)
    return n + ('.' + suf if suf else '')
def codepoints(key):
    if key in LIGCP: return [LIGCP[key]]
    if len(key) == 1:
        cps = [ord(key)]
        if key == '-': cps += [0x2010, 0x2011, 0x00AD]
        if key == '’': cps += [0x27]
        if key == 'μ': cps += [0xB5]
        return cps
    return []
def make(glyphs, path, family='Appendiculaires', style='Regular', version='1.0', upm=1000, space=333, asc=740, desc=-260, gap=234, xh=460, caph=690, fea=None, notes='', spaces=None, extra_cmap=None, italic_angle=0.0, hhea=None):
    """glyphs: key -> dict(contours=[...], adv=advance, dx=shift applied to the outline so that x = 0 is the origin of the sort)."""
    spaces = spaces or {}; snames = {cp: 'uni%04X' % cp for cp in spaces}
    order = ['.notdef', 'space', 'uni00A0'] + list(snames.values()) + [gname(k) for k in glyphs]; cmap = {0x20: 'space', 0xA0: 'uni00A0'}; cmap.update(snames); cs = {}; met = {}; boxes = {}
    def cstr(draw, adv):
        pen = T2CharStringPen(adv, None); draw(pen); return pen.getCharString()
    def nd(pen):
        for (x0, y0, x1, y1), rev in (((60, 0, 440, 700), False), ((110, 50, 390, 650), True)):
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; pts = pts[::-1] if rev else pts; pen.moveTo(pts[0]); [pen.lineTo(p) for p in pts[1:]]; pen.closePath()
    cs['.notdef'] = cstr(nd, 500); met['.notdef'] = (500, 60); cs['space'] = cstr(lambda p: None, space); met['space'] = (space, 0); cs['uni00A0'] = cstr(lambda p: None, space); met['uni00A0'] = (space, 0)
    for cp, adv in spaces.items(): cs[snames[cp]] = cstr(lambda p: None, adv); met[snames[cp]] = (adv, 0)
    ymax = 0; ymin = 0
    for k, g in glyphs.items():
        n = gname(k); adv = int(round(g['adv'])); cs[n] = cstr(lambda p: outline.draw(g['contours'], p, dx=g.get('dx', 0.0), dy=g.get('dy', 0.0)), adv)
        l, b, r, t = g['box']; l += g.get('dx', 0.0); r += g.get('dx', 0.0); b += g.get('dy', 0.0); t += g.get('dy', 0.0); met[n] = (adv, int(round(l))); boxes[n] = (l, b, r, t); ymax = max(ymax, t); ymin = min(ymin, b)
        for cp in codepoints(k): cmap.setdefault(cp, n)
    for cp, k in (extra_cmap or {}).items():
        if k in glyphs: cmap.setdefault(cp, gname(k))
    fb = FontBuilder(unitsPerEm=upm, isTTF=False); fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); ps = (family + '-' + style).replace(' ', '')
    fb.setupCFF(ps, {'FullName': family + ' ' + style, 'FamilyName': family, 'Weight': style, 'Notice': notes}, cs, {})
    fb.setupHorizontalMetrics(met); ha, hd, hg = hhea or (asc, desc, gap); fb.setupHorizontalHeader(ascent=ha, descent=hd, lineGap=hg)
    fb.setupNameTable({'familyName': family, 'styleName': style, 'uniqueFontIdentifier': f'{family} {style} {version}', 'fullName': family + ' ' + style, 'psName': ps, 'version': 'Version ' + version, 'description': notes})
    fb.setupOS2(version=4, sTypoAscender=asc, sTypoDescender=desc, sTypoLineGap=gap, usWinAscent=int(np.ceil(max(ymax, asc))) + 12, usWinDescent=int(np.ceil(max(-ymin, -desc))) + 5, sxHeight=xh, sCapHeight=caph, fsSelection=0x40 | 0x80, achVendID='NONE', fsType=0)
    fb.setupPost(underlinePosition=-120, underlineThickness=40, italicAngle=italic_angle)
    if fea: fb.addOpenTypeFeatures(fea)
    fb.save(path); return order, boxes

def to_ttf(otf_path, ttf_path, max_err=0.8):
    """TrueType (quadratic) copy of a CFF font: same tables, outlines converted with a tolerance in font units."""
    from fontTools.ttLib import TTFont
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    src = TTFont(otf_path); gs = src.getGlyphSet(); order = src.getGlyphOrder(); glyf = {}
    for n in order:
        pen = TTGlyphPen(None); gs[n].draw(Cu2QuPen(pen, max_err, reverse_direction=True)); glyf[n] = pen.glyph()
    fb = FontBuilder(unitsPerEm=src['head'].unitsPerEm, isTTF=True); fb.setupGlyphOrder(order); fb.setupCharacterMap(src.getBestCmap()); fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics({n: (src['hmtx'][n][0], glyf[n].xMin if glyf[n].numberOfContours else 0) for n in order}); h = src['hhea']; fb.setupHorizontalHeader(ascent=h.ascent, descent=h.descent, lineGap=h.lineGap)
    fb.setupNameTable({}); fb.setupOS2(); fb.setupPost(underlinePosition=src['post'].underlinePosition, underlineThickness=src['post'].underlineThickness, italicAngle=src['post'].italicAngle)
    fb.font['name'] = src['name']; fb.font['OS/2'] = src['OS/2']
    for t in ('GSUB', 'GPOS', 'GDEF'):
        if t in src: fb.font[t] = src[t]
    fb.save(ttf_path); return len(order)
