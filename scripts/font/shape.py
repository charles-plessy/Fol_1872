"""From the averaged (blurred) picture of a sort to its ink shape: sharpen by the measured blur, then take the half-level contour.
With sharpening amount 1 and radius equal to the blur, strokes wider than 1.25 times the blur keep their true width within 7 %
(calibrated on synthetic lines); thinner strokes come out too thin or vanish."""
import numpy as np, cv2
SIGMA = 7.0            # blur of the averaged pictures, fine-grid px (1.75 px at 600 dpi)
INK = 0.70             # darkness of solid ink in the averaged pictures
def normalise(d, ink=INK):
    b = np.concatenate([d[:3].ravel(), d[-3:].ravel(), d[:, :3].ravel(), d[:, -3:].ravel()]); paper = float(np.percentile(b, 30))
    return (d - paper) / (ink - paper)
def sharpen(dn, sigma=SIGMA, alpha=1.0, pre=0.0):
    d = dn.astype(np.float32)
    if pre: d = cv2.GaussianBlur(d, (0, 0), pre)
    return d + alpha * (d - cv2.GaussianBlur(d, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE))
def ink_shape(d, up=2, alpha=1.0, pre=0.0, post=1.2, level=0.5, sigma=SIGMA):
    """Smooth 'ink amount' image on a grid 'up' times finer than the fine grid; the outline is its contour at 'level'."""
    s = sharpen(normalise(d), sigma=sigma, alpha=alpha, pre=pre); s = cv2.resize(s, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    if post: s = cv2.GaussianBlur(s, (0, 0), post * up)
    return s

def _disk(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
def ink_mask(d, n=1000, up=2, post=1.2, level=0.5, thin=True, sigma=SIGMA):
    """Ink of a sort as a binary image on a grid 'up' times the fine grid.
    Base: sharpening amount 1 (right widths for strokes wider than 1.4 times the blur). Strokes that vanish there are added from
    stronger sharpening (amount 2: right for widths near 1.0 times the blur; amount 3: near 0.8), only where the base has nothing nearby.
    The stronger amounts raise the noise, so they are used only when enough instances were averaged."""
    base = ink_shape(d, up=up, alpha=1.0, post=post, sigma=sigma) > level; ink = base.copy()
    if not thin: return ink
    r = int(round(0.8 * 4 * up)); amin = 2.5 * (4 * up) ** 2
    for alpha, nmin in ((2.0, 8), (3.0, 20)):
        if n < nmin: break
        sa = ink_shape(d, up=up, alpha=alpha, post=post * (1.15 if alpha == 2 else 1.3), sigma=sigma) > level
        extra = sa & ~cv2.dilate(ink.astype(np.uint8), _disk(r)).astype(bool)
        k, lab, st, _ = cv2.connectedComponentsWithStats(extra.astype(np.uint8), connectivity=8); keep = np.zeros_like(extra)
        for i in range(1, k):
            if st[i, cv2.CC_STAT_AREA] >= amin: keep |= lab == i
        if keep.any(): ink |= cv2.dilate(keep.astype(np.uint8), _disk(r + 3)).astype(bool) & sa
    return ink
