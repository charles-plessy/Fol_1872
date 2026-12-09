"""Fonts that stand in for what Fol 1872 Regular lacks, and the width a styled word will have when set (in em of the line's size).
Styles: r roman, s and S small capitals (Fol 1872), i italic, B bold italic (fat face), b bold (slab serif), x other missing glyphs, g Greek, u superior."""
import sys, functools
sys.path.insert(0, '/home/claude/font'); sys.path.insert(0, '/home/claude/repro'); import fmetrics
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
ST = '/home/claude/repro/stand/'; PORSON = '/usr/share/texlive/texmf-dist/fonts/opentype/public/gfsporson/'
XH = 0.459                                       # x-height of Fol 1872 Regular, em
# file, x-height of the stand-in relative to that of the roman, horizontal stretch. The stretch is the median ratio of the printed width of
# words of that style to their width in the stand-in at equal x-height (italic: 15 words, 0.82-0.91; fat face: 34 words, 1.22-1.33).
STYLE = {
    'i': dict(path=ST, file='OldStandard-Italic', ext='.ttf', xh=1.00, stretch=0.865),
    'B': dict(path=ST, file='PlayfairDisplay-BlackItalic', ext='.ttf', xh=1.02, stretch=1.27),
    'b': dict(path=ST, file='Besley-Bold', ext='.ttf', xh=1.06, stretch=1.00),
    'x': dict(path=ST, file='OldStandard-Regular', ext='.ttf', xh=1.00, stretch=1.00),
    'g': dict(path=PORSON, file='GFSPorson', ext='.otf', scale=0.90, stretch=1.00),
}
@functools.lru_cache(None)
def _font(style):
    d = STYLE[style]; f = TTFont(d['path'] + d['file'] + d['ext']); cm = f.getBestCmap(); upm = f['head'].unitsPerEm; gs = f.getGlyphSet()
    if 'scale' not in d:
        p = BoundsPen(gs); gs[cm[ord('x')]].draw(p); d['scale'] = XH * d['xh'] / (p.bounds[3] / upm)
    return cm, f['hmtx'], upm, d
def scale(style): return _font(style)[3]['scale']
def stretch(style): return _font(style)[3]['stretch']
def run_width(text, style):
    """Width in em of a run of characters of one style."""
    if style == 'r': w = fmetrics.width(text); return None if w is None else w[0] / 1000.0
    if style == 's': w = fmetrics.width(text, sc=True); return None if w is None else w[0] / 1000.0
    if style == 'S': w = fmetrics.width(text, sc='all'); return None if w is None else w[0] / 1000.0
    if style == 'u': w = fmetrics.width({'¹': '1', '²': '2'}.get(text, text)); return None if w is None else 0.62 * w[0] / 1000.0
    cm, hm, upm, d = _font(style); tot = 0.0
    for c in text:
        if c == '\xa0': tot += 0.125 / (d['scale'] * d['stretch']); continue
        if ord(c) not in cm: return None
        tot += hm[cm[ord(c)]][0] / upm
    return tot * d['scale'] * d['stretch']
def natural(chars):
    """Width in em of a word given as [(character, style)]; None if a glyph is unknown."""
    tot = 0.0; i = 0
    while i < len(chars):
        st = chars[i][1]; j = i
        while j < len(chars) and chars[j][1] == st: j += 1
        t = ''.join(c for c, _ in chars[i:j])
        if st in 'rsS':
            w = 0.0; k = 0                                      # no-break spaces inside roman runs are thin spaces
            for part in t.split('\xa0'):
                if part:
                    pw = run_width(part, st)
                    if pw is None: return None
                    w += pw
                k += 1
            w += 0.125 * (k - 1)
        else: w = run_width(t, st)
        if w is None: return None
        tot += w; i = j
    return tot
if __name__ == '__main__':
    for s in STYLE: print(s, STYLE[s]['file'], 'scale %.3f' % scale(s))
    print(natural([(c, 'r') for c in 'pharynx']), natural([(c, 'B') for c in 'pharynx']), natural([(c, 'i') for c in 'Tribu']))
