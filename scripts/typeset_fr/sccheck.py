"""Second test for small capitals, independent of letter shapes: the height profile of the word.
A word in small capitals has no ascenders and no descenders; the same word in lower case has them.
The upper and lower limits of the ink of the letters after the first one are compared with the limits both settings would have in the font.
Dots, accents and the thin tops of t are not relied on: a verdict needs a real ascender (b d f h k l) or, failing that, a descender (g j p q y)."""
import sys, pickle, unicodedata, numpy as np
sys.path.insert(0, '/home/claude/font'); import ink, pipe
import lay, fmetrics
D = '/home/claude/repro/'
R = fmetrics.R
ASC = set('bdfhkl'); DESC = set('gjpqy')
base = lambda c: unicodedata.normalize('NFD', c)[0]
def measure(pno, l, xa, xb, size):
    """Upper and lower limit (font units from the baseline) of the ink band of the line between xa and xb; None where the band runs into other ink."""
    Dk = ink.dark(pno); s = ink.scale(pno); xs = np.arange(int(round(xa)), int(round(xb)) + 1)
    if len(xs) < 3: return None
    yb = ink.base_at(l, xs); up = int(0.90 * size); dn = int(0.45 * size); rows = np.arange(-up, dn + 1); S = np.zeros(len(rows))
    for i, r in enumerate(rows):
        yy = np.clip(np.round(yb + r).astype(int), 0, Dk.shape[0] - 1); S[i] = (np.asarray(Dk[yy, xs], np.float32) >= 0.40).sum()
    on = S >= 2 * s
    core = np.nonzero(on & (rows <= 0) & (rows >= -0.40 * size))[0]
    if len(core) == 0: return None
    top = core[0]; gap = 0; i = top - 1
    while i >= 0:
        if on[i]: top = i; gap = 0
        else:
            gap += 1
            if gap > 0.13 * size: break
        i -= 1
    bot = core[-1]; gap = 0; i = bot + 1
    while i < len(rows) and rows[i] <= 0.40 * size:
        if on[i]: bot = i; gap = 0
        else:
            gap += 1
            if gap > 0.12 * size: break
        i += 1
    t = -rows[top] / size * 1000; b = -rows[bot] / size * 1000
    return (None if t >= 850 else t), b
def verdict(pno, l, w, size):
    """'sc', 'lc' or None for the letters after the first letter of the word."""
    t = w['text'].replace('​', '').replace('‐', '-'); idx = [i for i, c in enumerate(t) if c.isalpha()]
    if len(idx) < 3: return None
    i0, i1 = idx[0], idx[-1]; rest = t[i0 + 1:i1 + 1]
    if any(not c.isalpha() for c in rest): return None                      # apostrophes, hyphens inside: not used
    head = fmetrics.width(t[:i0 + 1]); tail = fmetrics.width(t[i1 + 1:]) if i1 + 1 < len(t) else (0, 0, 0)
    if head is None or tail is None: return None
    xa = w['x0'] + (head[0] - 15) * size / 1000; xb = w['x1'] - max(0, tail[0] - 30) * size / 1000
    m = measure(pno, l, xa, xb, size)
    if m is None: return None
    low = [base(c).lower() for c in rest]; has_asc = any(c in ASC for c in low); has_desc = any(c in DESC for c in low); accents = any(base(c) != c for c in rest)
    out = dict(m=m, v=None)
    if rest.isupper():                                                      # text in capitals: full capitals (700) or small capitals (490) after the first letter
        if m[0] is not None and not accents: out['v'] = 'sc' if m[0] < 595 else 'lc'
        return out
    if has_asc and m[0] is not None:
        if m[0] >= (680 if accents else 620): out['v'] = 'lc'                # an accent on a small capital reaches about 650
        elif m[0] <= 560 and not accents: out['v'] = 'sc'
    elif has_desc and not any(c in 'qj' for c in low):
        if m[1] <= -150: out['v'] = 'lc'
        elif m[1] >= -50 and (m[0] is None or m[0] <= 560): out['v'] = 'sc*'       # weaker: only the missing descender
    return out
def run():
    L = lay.layers(); LO = pickle.load(open(D + 'layout.pkl', 'rb')); out = {}
    for P in L:
        pno = P['pno']; sizes = {l['li']: l['size'] for l in LO[pno]['lines']}
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter' or li not in sizes: continue
            for wi, w in enumerate(l['words']):
                v = verdict(pno, l, w, sizes[li] * ink.scale(pno))             # layout sizes are in 300-dpi units
                if v: out[(pno, li, wi)] = v
    pickle.dump(out, open(D + 'sccheck.pkl', 'wb')); return out
if __name__ == '__main__':
    import collections
    out = run(); print(len(out), collections.Counter(v['v'] for v in out.values()))
