"""Compare the cuts of the different text sizes: outlines of each size at natural scale, measured in 600-dpi px."""
import sys, pickle, numpy as np
sys.path.insert(0, '/home/claude/font'); import glyphs, outline, pipe
def measure(cls, tag='1'):
    sfx = '' if (cls == 'A' and tag == '1') else f'_{cls}'
    P = pipe.load(f'P{tag}{sfx}.pkl'); T = pipe.load(f'T{tag}{sfx}.pkl'); off = pipe.load(f'baseline{tag}{sfx}.pkl')['off']
    G = glyphs.all_glyphs({k: p for k, p in P.items() if p['n'] >= 8}, T, off); U = outline.U600; M = {}
    for k, g in G.items():
        l, b, r, t = g['box']; M[k] = dict(w=(r - l) / U, b=b / U, t=t / U, n=g['n'])
    return M, G, P
def stem(P, k, frac=0.5):
    """Width (600-dpi px) of the widest ink run on the row at a fraction of the x-height above the baseline... by area of the row profile peak."""
    import shape
    d = shape.normalise(P[k]['all']); rows = np.nonzero((d > 0.5).any(axis=1))[0]; r = int(rows.min() + (rows.max() - rows.min()) * (1 - frac)); v = d[r - 3:r + 4].mean(axis=0)
    runs = []; on = False; a = 0
    for i, x in enumerate(v > 0.5):
        if x and not on: on = True; a = i
        if on and (not x or i == len(v) - 1): on = False; runs.append((a, i))
    return [round(float(v[a - 6:b + 6].sum()) / 4, 2) for a, b in runs]
if __name__ == '__main__':
    out = {}
    for c in sys.argv[1:]:
        M, G, P = measure(c); out[c] = (M, P)
        xh = np.median([M[k]['t'] - M[k]['b'] for k in 'xzvu' if k in M]); base = np.median([M[k]['b'] for k in 'nmilhr' if k in M])
        asc = np.median([M[k]['t'] - base for k in 'lbdhk' if k in M]); desc = np.median([base - M[k]['b'] for k in 'pq' if k in M]); cap = np.median([M[k]['t'] - base for k in 'ILPEDT' if k in M])
        print(f"{c}: x-height {xh:.2f} px(600), ascender {asc:.2f}, descender {desc:.2f}, capitals {cap:.2f} | ratios to x: asc {asc/xh:.3f} desc {desc/xh:.3f} cap {cap/xh:.3f}")
        print('   stems (row at half x-height):', {k: stem(P, k) for k in 'nilo' if k in P}, '| I:', stem(P, 'I') if 'I' in P else None)
        print('   widths / x-height:', ' '.join(f"{k}:{M[k]['w']/xh:.3f}" for k in 'aeonmdpstulcrgvIL.,' if k in M))
