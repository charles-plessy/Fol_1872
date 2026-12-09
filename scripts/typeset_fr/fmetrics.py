"""Widths of words in the font (font units per em = 1000), as XeTeX will set them: ligatures ffi ff fi fl, a small space after f before tall glyphs."""
import sys, pickle
sys.path.insert(0, '/home/claude/font'); import pipe
R = pipe.load('R1.pkl'); R.pop('_info', None)
TALL = set('bhklïî’”‘“)?') | {k for k in R if len(k) == 1 and k.isalpha() and k.isupper()}
def keys_of(text):
    out = []; i = 0; t = text.replace('‐', '-')
    while i < len(t):
        for lig in ('ffi', 'ff', 'fi', 'fl'):
            if t.startswith(lig, i) and lig in R: out.append(lig); i += len(lig); break
        else: out.append(t[i]); i += 1
    return out
def width(text, sc=False):
    """(advance sum, left bearing of the first glyph, right bearing of the last) in font units; None if a glyph is missing."""
    if sc: ks = [(c.upper() + '.sc') if (c.isalpha() and (c.islower() or sc == 'all')) else c for c in text.replace('‐', '-')]
    else: ks = keys_of(text)
    tot = 0.0
    for i, k in enumerate(ks):
        if k == '\xa0': tot += 125.0; continue
        if k == ' ': tot += 333.0; continue
        if k not in R: return None
        tot += R[k]['adv']
        if k in ('f', 'ff') and i + 1 < len(ks) and ks[i + 1] in TALL and R[k]['rsb'] < 0: tot += round(-R[k]['rsb'] + 25)
    known = [k for k in ks if k in R]
    if not known: return tot, 0.0, 0.0                       # spaces only
    return tot, R[known[0]]['lsb'], R[known[-1]]['rsb']
