"""First font from the size-A prototypes: outlines, gauges, measured spacing with simple fallbacks."""
import sys, pickle, numpy as np
sys.path.insert(0, '/home/claude/font'); import outline, fontbuild
D = '/home/claude/font/'; U = outline.U600
G = pickle.load(open(D + 'G1.pkl', 'rb')); S = pickle.load(open(D + 'spacing1.pkl', 'rb')); A, L, nA, nL = S['A'], S['L'], S['nA'], S['nL']
C = 2.4                                                         # gauge of the side bearings (600-dpi px), from the symmetric sorts
dy = -float(np.median([G[k]['box'][1] for k in 'nmihlrfxzILPE'])); print('vertical gauge', round(dy, 2))
out = {}
for k, g in G.items():
    l, b, r, t = g['box']; okL = nL.get(k, 0) >= 5; okA = nA.get(k, 0) >= 5
    lsb = (L[k] + C) * U + l if okL else None; rsb = (A[k] - C) * U - r if okA else None
    if lsb is None and rsb is None: lsb = rsb = 45.0
    elif lsb is None: lsb = rsb
    elif rsb is None: rsb = lsb
    out[k] = dict(contours=g['contours'], box=g['box'], dx=lsb - l, dy=dy, adv=lsb + (r - l) + rsb, lsb=lsb, rsb=rsb, n=g['n'])
fea = 'languagesystem DFLT dflt; languagesystem latn dflt;\nfeature liga {\n' + ''.join(f'  sub {" ".join(k)} by {fontbuild.gname(k)};\n' for k in ('ffi', 'ff', 'fi', 'fl') if k in out) + '} liga;\n'
order, boxes = fontbuild.make(out, D + 'A0.otf', fea=fea, style='Regular'); pickle.dump(out, open(D + 'A0.pkl', 'wb')); print(len(order), 'glyphs')
print(' '.join(f"{k}:{v['lsb']:.0f}/{v['adv']:.0f}/{v['rsb']:.0f}" for k, v in out.items() if len(k) == 1 and k.isalpha() and k.isascii()))
