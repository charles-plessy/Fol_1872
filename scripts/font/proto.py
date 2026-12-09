"""Letter shapes at 2400 dpi-equivalent: every placed instance of a sort is resampled onto a common fine grid at its measured
sub-pixel position, registered once more against the mean, and averaged robustly (trimmed mean per pixel)."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import ink, align
U6 = 4; MARG = 6                                   # fine-grid pixels per 600-dpi pixel; margin around the template (600-dpi px)
def canvas(D, s, xt, yt, w6, h6):
    """Resample the page around a template placed with its top-left corner at (xt, yt) (page px, sub-pixel). Returns (h6+2*MARG)*U6 x (w6+2*MARG)*U6."""
    U = U6 * 2 // s; ms = MARG * s / 2.0; W = int((w6 + 2 * MARG) * U6); H = int((h6 + 2 * MARG) * U6)
    # destination (u, v) -> source: x = xt - ms + (u + 0.5) / U - 0.5
    M = np.float32([[1.0 / U, 0, xt - ms + 0.5 / U - 0.5], [0, 1.0 / U, yt - ms + 0.5 / U - 0.5]])
    x0 = int(np.floor(xt - ms)) - 4; y0 = int(np.floor(yt - ms)) - 4; x1 = x0 + int(np.ceil(W / U)) + 10; y1 = y0 + int(np.ceil(H / U)) + 10
    if x0 < 0 or y0 < 0 or x1 > D.shape[1] or y1 > D.shape[0]: return None
    M[0, 2] -= x0; M[1, 2] -= y0
    return cv2.warpAffine(np.asarray(D[y0:y1, x0:x1], np.float32), M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
def refine(C, mean, r):
    """Integer shift on the fine grid that fits the mean best."""
    core = mean[r:-r, r:-r]; res = cv2.matchTemplate(C, core, cv2.TM_CCOEFF_NORMED); _, mx, _, loc = cv2.minMaxLoc(res); return r - loc[0], r - loc[1], mx
def trimmed(stack, lo=0.2, hi=0.2):
    n = stack.shape[0]
    if n < 3: return stack.mean(axis=0)
    if n < 8: return np.median(stack, axis=0)
    a, b = int(n * lo), n - int(n * hi); s = np.partition(stack, (a, b - 1), axis=0); return s[a:b].mean(axis=0)
def build(instances, T, pages, cap=1000, seed=3, rounds=2, vmin=0.82):
    """instances: placed glyphs of one key. Returns the prototype and statistics."""
    rng = np.random.default_rng(seed); hi = [g for g in instances if g['s'] == 2]; lo = [g for g in instances if g['s'] == 1]
    if len(lo) > cap: lo = [lo[i] for i in rng.choice(len(lo), cap, replace=False)]
    if len(hi) > cap: hi = [hi[i] for i in rng.choice(len(hi), cap, replace=False)]
    use = hi + lo; t6 = T[2]; h6, w6 = t6['img'].shape; Cs = []; meta = []
    for g in use:
        D = pages(g['pno']); t = T[g['s']]; c = canvas(D, g['s'], g['x'] - t['padl'], g['y'], w6, h6)
        if c is None: continue
        # baseline of the line at this glyph, as a row of the canvas
        Cs.append(c); meta.append(g)
    if not Cs: return None
    C = np.stack(Cs).astype(np.float32); is_hi = np.array([g['s'] == 2 for g in meta]); score = np.ones(len(C)); sh = np.zeros((len(C), 2), int)
    mean = trimmed(C[is_hi]) if is_hi.sum() >= 8 else trimmed(C)
    for it in range(rounds):
        r = 5
        for i in range(len(C)):
            dx, dy, v = refine(C[i], mean, r); score[i] = v
            if dx or dy: C[i] = np.roll(np.roll(C[i], dy, axis=0), dx, axis=1); sh[i] += (dx, dy)
        med = np.median(score); mad = np.median(np.abs(score - med)) + 1e-6; keep = score >= max(vmin, med - 5 * 1.4826 * mad)
        if keep.sum() < 2: keep[:] = True
        mean = trimmed(C[keep & is_hi]) if (keep & is_hi).sum() >= 8 else trimmed(C[keep])
    out = dict(n=len(C), n_hi=int((keep & is_hi).sum()), n_lo=int((keep & ~is_hi).sum()), score=float(np.median(score)), shift_rms=float(np.sqrt((sh ** 2).mean())))
    out['hi'] = trimmed(C[keep & is_hi]) if (keep & is_hi).sum() >= 1 else None
    out['lo'] = trimmed(C[keep & ~is_hi]) if (keep & ~is_hi).sum() >= 1 else None
    out['all'] = trimmed(C[keep]); out['keep'] = keep; out['shift'] = sh; out['meta'] = [(g['pno'], g['li'], g['wi'], g['k']) for g in meta]
    # baseline row on the fine grid: line baseline minus the placed top of the template, plus margin; corrected by the registration shifts
    rows = []
    for g, (dx, dy), k in zip(meta, sh, keep):
        if not k: continue
        rows.append(((g['base'] - g['y']) * 2 / g['s'] + MARG) * U6 + dy)       # template base position is the same for all; kept for reference
    out['base_tpl'] = float(np.median(rows)); out['w6'] = w6; out['h6'] = h6; out['padl'] = t6['padl']
    return out
class Pages:
    def __init__(self): self.cache = {}
    def __call__(self, pno): return ink.dark(pno)
def line_base_rows(res, T):
    """For every placed glyph: the row (fine grid, in the canvas of its template) of the baseline that the text layer gives for its line."""
    L = {P['pno']: P for P in ink.layers()}; out = {}
    for g in res:
        l = L[g['pno']]['lines'][g['li']]; t = T[g['key']][g['s']]; yb = ink.base_at(l, g['x'] + t['inkw'] / 2)
        out[(g['pno'], g['li'], g['wi'], g['k'])] = ((yb - g['y']) * 2 / g['s'] + MARG) * U6
    return out
if __name__ == '__main__':
    T1 = pickle.load(open('/home/claude/font/T1.pkl', 'rb')); T = align.prep(T1); res = pickle.load(open('/home/claude/font/align1.pkl', 'rb'))
    by = collections.defaultdict(list)
    for g in res:
        if g['ok']: by[g['key']].append(g)
    # process page by page would be faster for the cache; instead sort the instances of each key by page
    lb = line_base_rows(res, T); P = {}; keys = sys.argv[1:] or sorted(by, key=lambda k: -len(by[k]))
    for k in keys:
        inst = sorted(by[k], key=lambda g: g['pno']); p = build(inst, T[k], ink.dark)
        if p is None: continue
        rows = [lb[m] + dy for m, (dx, dy), kp in zip(p['meta'], p['shift'], p['keep']) if kp]; p['base'] = float(np.median(rows)); p['base_sd'] = float(np.std(rows)); P[k] = p
        print(f"{k:5s} n {p['n']:5d} kept hi {p['n_hi']:4d} lo {p['n_lo']:5d} score {p['score']:.3f} shift rms {p['shift_rms']:.2f} baseline row {p['base']:.1f} (sd {p['base_sd']:.1f})", flush=True)
    pickle.dump({k: {q: v for q, v in p.items() if q not in ('meta', 'shift', 'keep')} for k, p in P.items()}, open('/home/claude/font/P1.pkl', 'wb'), protocol=4)
