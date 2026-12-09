"""Averaged pictures of sorts gathered outside the regular chain (small capitals of names and heads, rare capitals pooled over the text sizes)."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import pipe, pool, proto, shape
U6 = proto.U6; MX = 8                                       # margin left of the ink-left edge, 600-dpi px
import initials
def maxw(key):
    """Upper bound of the ink width of a capital or small capital, 600-dpi px."""
    sc = key.endswith('.sc'); ch = key[0]; base = {'É': 'E', 'È': 'E', 'Ê': 'E', 'À': 'A', 'Â': 'A', 'Ü': 'U', 'Ç': 'C', 'Å': 'A', 'Ô': 'O'}.get(ch, ch)
    return (initials.WREL.get(base, 0.9) + (0.16 if sc else 0.12)) * (56.5 if sc else 73.4)
def canvas_for(key):
    sc = key.endswith('.sc'); up = 86 if not sc else 80; wide = 110 if key[0] in 'MWÆŒ' else 92
    if sc: wide = int(wide * 0.8)
    return (wide + 2 * MX) * U6, (up + 34) * U6, MX * U6, up * U6          # W, H, ox, oy
def build(key, inst, rounds=3, r=14):
    W, H, ox, oy = canvas_for(key); mw = maxw(key) if key[0].isalpha() and key[0].isupper() else None; mask = None
    if mw:
        mask = np.zeros((H, W), np.float32); mask[:, int(ox - 3 * U6):int(ox + (mw + 2) * U6)] = 1.0
    p = pool.build(inst, W, H, ox, oy, r=r, rounds=rounds, mask=mask)
    if p is None: return None
    return dict(all=p['img'], n=p['n'], n_in=len(inst), score=p['score'], xr=float(ox), br=float(oy), zoom=p.get('zoom', 1.0), pooled=True, maxw=mw, key=key)
def to_template(p, thr=0.2, pad=3):
    """Template on the 600-dpi grid from a pooled picture (frame: ink box plus a margin)."""
    a = p['all']; h, w = a.shape; im = cv2.resize(a, (w // U6, h // U6), interpolation=cv2.INTER_AREA); d = shape.normalise(im) * 0.7
    n, lab, st, _ = cv2.connectedComponentsWithStats((d > thr).astype(np.uint8), connectivity=8); keep = np.zeros(d.shape, bool); x_ref = p['xr'] / U6
    for i in range(1, n):
        x, y, cw, ch, ar = st[i]
        if ar >= 6 and x > 1 and x + cw < d.shape[1] - 1 and x >= x_ref - 4 and (not p.get('maxw') or x + cw <= x_ref + p['maxw'] + 2): keep |= lab == i
    if not keep.any(): return None
    ys, xs = np.nonzero(keep); y0, y1, x0, x1 = max(0, ys.min() - pad), min(d.shape[0], ys.max() + 1 + pad), max(0, xs.min() - pad), min(d.shape[1], xs.max() + 1 + pad)
    return dict(img=np.ascontiguousarray(im[y0:y1, x0:x1], np.float32), base=float(p['br'] / U6 - y0), padl=int(xs.min() - x0), inkw=int(xs.max() + 1 - xs.min()), inkh=int(ys.max() + 1 - ys.min()), padt=int(ys.min() - y0), n=p['n'], real=True)
if __name__ == '__main__':
    # small capitals: instances from the running heads and from the names
    H = [g for g in pipe.load('align1_H.pkl') if g['ok'] and g['key'].endswith('.sc')]; N = pipe.load(sys.argv[1] if len(sys.argv) > 1 else 'sc_inst_1.00.pkl'); by = collections.defaultdict(list)
    for g in H: by[g['key']].append(dict(pno=g['pno'], s=g['s'], x=g['x'], base=g['base'], zoom=1.0))
    for g in N:
        if g['key'].endswith('.sc') and (g.get('resid') or g.get('blind') or g['v'] >= 0.6): by[g['key']].append(dict(pno=g['pno'], s=g['s'], x=g['x'], base=g['base'], zoom=g.get('zoom', 1.0)))
    P = {}
    for k, v in sorted(by.items()):
        p = build(k, v, r=24 if k in ('W.sc',) else 14)
        if p: P[k] = p; print(k, 'instances', len(v), 'kept', p['n'], 'score', round(p['score'], 3), flush=True)
    pipe.save(P, 'Psc1.pkl')
