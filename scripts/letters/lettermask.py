"""Ink of one engraved letter in the 600-dpi scan: dark connected components inside the box of the label (red channel; paper level
= 90th percentile around the box; threshold = Otsu, at least 25 below the paper). A component counts if it overlaps the box and
has at least half of its pixels within the box widened by GROW px (a line crossing the box is not taken; a letter touching a leader is),
and if that part is at least 8 % of the largest such one; for a label with primes, also as many small upright components
to the upper right of the letter (at least 2 %); the mask is cut to the widened box."""
import numpy as np, cv2
GROW = 10
def mask(red, box, grow=GROW, primes=0):
    x0, y0, x1, y1 = [int(round(v)) for v in box]; M = 40
    X0, Y0 = max(x0 - M, 0), max(y0 - M, 0); X1, Y1 = min(x1 + M, red.shape[1]), min(y1 + M, red.shape[0])
    c = red[Y0:Y1, X0:X1].astype(np.float32); paper = np.percentile(c, 90); d = np.clip(paper - c, 0, 255).astype(np.uint8)
    core = d[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]
    t, _ = cv2.threshold(core, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU); t = max(t, 25)
    bw = (d > t).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(bw, connectivity=8)
    win = np.zeros(bw.shape, bool); win[max(y0 - grow - Y0, 0):y1 + grow - Y0, max(x0 - grow - X0, 0):x1 + grow - X0] = True
    inwin = np.bincount(lab[win], minlength=n); keep = []
    for i in range(1, n):
        a, b_, w, h, area = st[i]; ax, ay = a + X0, b_ + Y0
        over = ax < x1 and ax + w > x0 and ay < y1 and ay + h > y0
        if over and inwin[i] >= 0.5 * area: keep.append((inwin[i], i))     # mostly within the widened box: a letter, perhaps touching a leader
    if not keep: return None
    amax = max(a for a, _ in keep); main = [i for a, i in keep if a >= 0.08 * amax]
    if primes:                                         # primes: the largest small components to the upper right of the letter
        mm = np.isin(lab, main); ys, xs = np.nonzero(mm); h = ys.max() - ys.min() + 1; xr = xs.max(); yt = ys.min()
        cand = sorted(((a, i) for a, i in keep if i not in main and a >= 0.02 * amax and st[i][0] + st[i][2] / 2 > xr - 0.15 * h
                       and st[i][1] + st[i][3] / 2 < yt + 0.5 * h and st[i][3] > 1.5 * st[i][2]), reverse=True)[:primes]
        main += [i for a, i in cand]
    m = (np.isin(lab, main) & win).astype(np.uint8)
    ys, xs = np.nonzero(m); ink = (xs.min() + X0, ys.min() + Y0, xs.max() + X0 + 1, ys.max() + Y0 + 1)
    return dict(mask=m, x=X0, y=Y0, ink=ink, thr=float(t))

NEAR = 17
def fullmask(red, box, primes=0):
    """The whole engraved letter, for erasing it: the dark core of mask() grown to the fainter pixels joined to it
    (darkness above 40 % of the threshold, within 8 px of the core), then widened by 2 px. Returns (mask, x, y) or None."""
    m = mask(red, box, primes=primes)
    if m is None: return None
    X0, Y0 = m['x'], m['y']; h, w = m['mask'].shape
    c = red[Y0:Y0 + h, X0:X0 + w].astype(np.float32); paper = np.percentile(c, 90); d = paper - c
    near = cv2.dilate(m['mask'], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (NEAR, NEAR)))
    weak = ((d > 0.4 * m['thr']) & (near > 0)).astype(np.uint8)
    n, lab = cv2.connectedComponents(weak, connectivity=8)
    full = np.isin(lab, np.unique(lab[(m['mask'] > 0) & (lab > 0)])).astype(np.uint8) | m['mask']
    # also every faint component lying mostly within the widened box (primes, hairlines, dots of the stipple under the letter:
    # erasing a little too much costs nothing, since the erased area is filled with the texture beside it)
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    win = np.zeros((h, w), bool); win[max(y0 - 6 - Y0, 0):y1 + 6 - Y0, max(x0 - 6 - X0, 0):x1 + 6 - X0] = True
    wk = (d > 0.4 * m['thr']).astype(np.uint8); n2, lab2, st2, _ = cv2.connectedComponentsWithStats(wk, connectivity=8)
    inw = np.bincount(lab2[win], minlength=n2); ok = np.nonzero(inw >= 0.7 * st2[:, 4])[0]; ok = ok[ok > 0]
    full |= (np.isin(lab2, ok) & win).astype(np.uint8)
    full = cv2.dilate(full, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return full, X0, Y0, m
