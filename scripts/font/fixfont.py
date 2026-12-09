"""fixfont.py in.otf out.otf: OikoFol Regular (formerly Fol 1872 Regular) with one Unicode value per glyph, so that a PDF can map every glyph back to its
character without ActualText (ActualText spans break the drawing of text selections in Poppler-based viewers such as Evince):
- glyphs that served several characters are copied: one glyph per character (hyphen U+002D/00AD/2010/2011, en dash / minus,
  straight / curly quotes);
- the small capitals reached from lower case (smcp) become copies named a.sc, b.sc ..., so that they read as lower case;
  those reached from capitals (c2sc) keep the names A.sc ... and read as capitals."""
import sys, copy
from fontTools.ttLib import TTFont
from fontTools.agl import UV2AGL
f = TTFont(sys.argv[1]); cff = f['CFF '].cff; td = cff[0]; cs = td.CharStrings; order = f.getGlyphOrder()
def dup(src, new):
    c = copy.deepcopy(cs[src]); cs.charStringsIndex.append(c); cs.charStrings[new] = len(cs.charStringsIndex) - 1
    order.append(new) if order is not td.charset else None; td.charset.append(new) if new not in td.charset else None; f['hmtx'].metrics[new] = f['hmtx'].metrics[src]
cmap = f.getBestCmap(); byg = {}
for u, g in sorted(cmap.items()): byg.setdefault(g, []).append(u)
remap = {}
for g, us in byg.items():
    if len(us) < 2: continue
    keep = 0x2d if 0x2d in us else 0x2013 if 0x2013 in us else min(u for u in us if u > 0x7f) if any(u > 0x7f for u in us) else us[0]
    for u in us:
        if u == keep: continue
        new = 'uni%04X' % u
        dup(g, new); remap[u] = new
for t in f['cmap'].tables:
    if t.isUnicode():
        for u, n in remap.items():
            if u in t.cmap: t.cmap[u] = n
gsub = f['GSUB'].table; smcp = next(fr.Feature for fr in gsub.FeatureList.FeatureRecord if fr.FeatureTag == 'smcp')
for li in smcp.LookupListIndex:
    for st in gsub.LookupList.Lookup[li].SubTable:
        m = st.mapping
        for k, v in list(m.items()):
            new = k + '.sc' if k != v.split('.')[0] else v
            if new not in cs.charStrings: dup(v, new)
            m[k] = new
f.setGlyphOrder(order); f['maxp'].numGlyphs = len(order)
if 'post' in f and hasattr(f['post'], 'extraNames'): f['post'].formatType = 3.0
f.save(sys.argv[2]); print('copies', len(order) - len(TTFont(sys.argv[1]).getGlyphOrder()), 'remapped', {hex(k): v for k, v in remap.items()})
