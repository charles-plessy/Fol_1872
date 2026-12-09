"""Glyph outlines in font units from the prototypes, with baseline and reference column of each sort."""
import sys, pickle, numpy as np
sys.path.insert(0, '/home/claude/font'); import outline, proto
D = '/home/claude/font/'
def area(c):
    """Signed area of a contour (polygon through its on-curve and control points; the sign is what matters)."""
    pts = [c[0]] + [q for t in c[1] for q in t[1:]]; a = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]): a += x0 * y1 - x1 * y0
    return a / 2
def reverse(c):
    start, segs = c; pts = [start] + [t[-1] for t in segs]; out = []
    for i in range(len(segs) - 1, -1, -1):
        t = segs[i]; out.append(('line', pts[i]) if t[0] == 'line' else ('curve', t[2], t[1], pts[i]))
    return (pts[-1], out)
def orient(cs):
    """Outer contours counter-clockwise (y up), holes clockwise. Potrace gives opposite orientations to the two kinds; the largest contour is an outer one."""
    if not cs: return cs
    a = [area(c) for c in cs]; big = int(np.argmax(np.abs(a)))
    return [reverse(c) for c in cs] if a[big] < 0 else cs
def bounds(cs):
    xs = []; ys = []
    for start, segs in cs:
        xs.append(start[0]); ys.append(start[1])
        for t in segs: xs.append(t[-1][0]); ys.append(t[-1][1])
    return min(xs), min(ys), max(xs), max(ys)
BRIDGE = {'X': (58, 7)}                          # hairlines with small gaps in the averaged picture: direction (degrees) and largest gap closed (600-dpi px)
def post_for(n): return 1.2 if n >= 30 else 1.5 if n >= 15 else 2.0 if n >= 8 else 3.0
def all_glyphs(P, T, off, which='all', post=None, **kw):
    """Outlines of all sorts of one size. The smoothing before the contour is stronger for sorts with few instances."""
    G = {}
    for k, p in P.items():
        if p.get(which) is None or k not in T: continue
        t = T[k]; br = (proto.MARG + t['base'] - off.get(k, 0.0)) * proto.U6; xr = (proto.MARG + t['padl']) * proto.U6; h, w = t['img'].shape
        box = ((proto.MARG + t['padl'] - 1) * proto.U6, (proto.MARG + t.get('padt', 3) - 1) * proto.U6, (proto.MARG + t['padl'] + t['inkw'] + 1) * proto.U6, (proto.MARG + t.get('padt', 3) + t['inkh'] + 1) * proto.U6)
        g = outline.glyph(p[which], br, xr, post=post or post_for(p['n']), box=box, n=p['n'], bridge=BRIDGE.get(k), **kw)
        if g is None: continue
        cs = orient(g['contours']); G[k] = dict(contours=cs, box=bounds(cs), n=p['n'], npts=sum(len(c[1]) for c in cs), br=br, xr=xr)
    return G

def own_width(ink, x_ref_px, gap_px):
    """Extent (in pixels of the ink image) of the sort that starts at the reference column: up to the first run of empty columns of length gap_px."""
    cols = ink.any(axis=0); x = int(max(0, x_ref_px)); n = len(cols); empty = 0; last = x
    # start at the first inked column at or after the reference (within a small distance)
    for i in range(x, n):
        if cols[i]: empty = 0; last = i
        else:
            empty += 1
            if empty >= gap_px and last > x + gap_px: break
    return last + 1
def trace_pooled(P, post=None, thin=True):
    """Outlines of pooled pictures (they carry their own reference column 'xr' and baseline row 'br', fine px)."""
    import shape
    G = {}
    for k, p in P.items():
        up = outline.UP; sig = shape.SIGMA * p.get('zoom', 1.0); po = post or post_for(p['n'])
        raw = shape.ink_mask(p['all'], n=p['n'], up=up, post=po, thin=thin, sigma=sig); raw = outline.clean(raw)
        x1 = own_width(raw, (p['xr'] - 2 * proto.U6) * up, int(3.0 * proto.U6 * up))
        if p.get('maxw'): x1 = min(x1, (p['xr'] + (p['maxw'] + 1.5) * proto.U6) * up)
        box = ((p['xr'] - 3 * proto.U6), 0, x1 / up + 1, raw.shape[0] / up)
        g = outline.glyph(p['all'], p['br'], p['xr'], post=po, box=box, n=p['n'], thin=thin, sigma=sig)
        if g is None: continue
        # pieces right of the sort's own extent are neighbours
        cs = orient(g['contours']); b = bounds(cs); G[k] = dict(contours=cs, box=b, n=p['n'], npts=sum(len(c[1]) for c in cs), br=p['br'], xr=p['xr'], pooled=True)
    return G
if __name__ == '__main__':
    P = pickle.load(open(D + 'P1.pkl', 'rb')); T = pickle.load(open(D + 'T1.pkl', 'rb')); B = pickle.load(open(D + 'baseline1.pkl', 'rb'))
    G = all_glyphs(P, T, B['off']); pickle.dump(G, open(D + 'G1.pkl', 'wb'))
    print(len(G), 'glyphs traced; points per glyph: median', int(np.median([g['npts'] for g in G.values()])))
    f = lambda k: ' '.join(f'{v:7.1f}' for v in G[k]['box'])
    print('box (left, bottom, right, top) in font units, before the gauges:')
    for grp in ('nmihlrfkxz', 'uadbtvwy', 'oecsg', 'pqj', 'ILPETDFHMNKBRAVX', 'OCSGQUJ', '0123456789', '.,-’()'):
        for k in grp:
            if k in G: print(' ', k, f(k), ' n', G[k]['n'], ' contours', len(G[k]['contours']))
        print()
