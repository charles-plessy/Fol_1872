"""Averaged picture of a sort from roughly located instances, possibly of different text sizes: every instance is resampled onto the
fine grid (2400 dpi-equivalent of the main size) with its own zoom, registered to the running mean, and the trimmed mean is taken."""
import sys, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import ink, proto
U6 = proto.U6
def sample(D, s, x, y, zoom, W, H, ox, oy):
    """Resample the page so that the page point (x, y) (page px, pixel-centre coordinates) falls on canvas position (ox, oy); zoom = enlargement relative to natural size."""
    U = U6 * zoom * 2.0 / s                                   # canvas px per page px
    # canvas (u, v) -> page: px = x + (u + 0.5 - ox) / U - 0.5 + 0.5  (ox, oy are continuous canvas coordinates; x, y pixel-centre coordinates)
    ax = x - (ox - 0.5) / U; ay = y - (oy - 0.5) / U; x0 = int(np.floor(ax)) - 4; y0 = int(np.floor(ay)) - 4; x1 = int(np.ceil(ax + W / U)) + 5; y1 = int(np.ceil(ay + H / U)) + 5
    if x0 < 0 or y0 < 0 or x1 > D.shape[1] or y1 > D.shape[0]: return None
    M = np.float32([[1.0 / U, 0, ax - x0], [0, 1.0 / U, ay - y0]])
    return cv2.warpAffine(np.asarray(D[y0:y1, x0:x1], np.float32), M, (W, H), flags=(cv2.INTER_CUBIC if U >= 1 else cv2.INTER_AREA) | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
def register(c, ref, r):
    core = ref[r:-r, r:-r]; res = cv2.matchTemplate(c, core, cv2.TM_CCOEFF_NORMED); _, mx, _, loc = cv2.minMaxLoc(res); return r - loc[0], r - loc[1], float(mx)
def build(inst, W, H, ox, oy, r=14, rounds=3, mask=None, vmin=0.6, first=None):
    """inst: dicts with pno, s, x (ink-left, page px), base (baseline, page px), zoom. Canvas W x H fine px; the ink-left edge goes to column ox, the baseline to row oy.
    mask: optional weights (canvas) that limit the registration to the sort itself. Returns dict(img, n, score, shifts)."""
    C = []; use = []
    for g in inst:
        c = sample(ink.dark(g['pno']), g['s'], g['x'], g['base'], g.get('zoom', 1.0), W, H, ox, oy)
        if c is not None: C.append(c); use.append(g)
    if not C: return None
    C = np.stack(C); n = len(C); sh = np.zeros((n, 2), int); sc = np.ones(n)
    if n == 1: return dict(img=C[0], n=1, score=1.0, shifts=sh, keep=np.ones(1, bool), inst=use, stack=C)
    ref = C[first] if first is not None else np.median(C, axis=0)
    for it in range(rounds):
        for i in range(n):
            if mask is None: dx, dy, v = register(C[i], ref, r)
            else:
                xs = np.nonzero(mask[0] > 0)[0]; a0, a1 = max(0, xs.min() - r), min(mask.shape[1], xs.max() + 1 + r); dx, dy, v = register(C[i][:, a0:a1], ref[:, a0:a1], r)
            sc[i] = v
            if dx or dy: C[i] = np.roll(np.roll(C[i], dy, axis=0), dx, axis=1); sh[i] += (dx, dy)
        keep = sc >= max(vmin, np.median(sc) - 0.15)
        if keep.sum() < 2: keep[:] = True
        ref = proto.trimmed(C[keep]) if keep.sum() >= 5 else (np.median(C[keep], axis=0) if keep.sum() >= 3 else C[keep].mean(axis=0))
    # put the mean shift back to zero, so that the reference point keeps its meaning
    m = np.round(sh[keep].mean(axis=0)).astype(int)
    if m.any(): ref = np.roll(np.roll(ref, -m[1], axis=0), -m[0], axis=1); sh = sh - m
    return dict(img=ref, n=int(keep.sum()), score=float(np.median(sc)), shifts=sh, keep=keep, inst=use, zoom=float(np.mean([g.get('zoom', 1.0) for g, k in zip(use, keep) if k])))
