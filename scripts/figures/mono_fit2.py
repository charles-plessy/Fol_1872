"""Fit each straight piece of the HF monograms to the scan.
Each piece (two points read by hand from enlarged views) is moved (midpoint within 7 px) and turned (within 14 degrees) to where the
mean darkness along it is greatest; its ends are then set where the darkness along its line falls below 35 % of its peak.
The crossbar is extended or cut to the first and third stems, the top of the long stem and the start of the hook to the top bar."""
import json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
b = json.load(open('/home/claude/svg/boxes.json')); MONO = json.load(open('/home/claude/svg/monograms.json')); ST = json.load(open('/home/claude/svg/mono_strokes.json'))
def line_int(p, q, r, s):
    p, q, r, s = map(np.array, (p, q, r, s)); d1 = q - p; d2 = s - r; den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-9: return None
    t = ((r - p)[0] * d2[1] - (r - p)[1] * d2[0]) / den; return (p + t * d1).tolist()
out = {}; widths = {}
for n, strokes in ST.items():
    nm, X0, Y0, X1, Y1 = MONO[n]; v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif'); m = 40
    a = np.array(Image.open(sp).convert('L'))[v['y'] + Y0 - m:v['y'] + Y1 + m, v['x'] + X0 - m:v['x'] + X1 + m].astype(np.float32)
    bg = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), (0, 0), 12)
    d = cv2.GaussianBlur(np.clip(bg - a, 0, None), (0, 0), 1.5); ox, oy = X0 - m, Y0 - m
    def samp(xs, ys): return cv2.remap(d, (np.asarray(xs) - ox).astype(np.float32).reshape(1, -1), (np.asarray(ys) - oy).astype(np.float32).reshape(1, -1), cv2.INTER_LINEAR).ravel()
    def fit(p, q):
        p, q = np.array(p, float), np.array(q, float); mid = (p + q) / 2; L = np.hypot(*(q - p)); th0 = np.arctan2(*(q - p)[::-1])
        best = None
        for dth in np.radians(np.arange(-14, 14.5, 1)):
            u = np.array([np.cos(th0 + dth), np.sin(th0 + dth)]); t = np.linspace(-L / 2 * 0.8, L / 2 * 0.8, max(5, int(L)))
            for dx in range(-7, 8):
                for dy in range(-7, 8):
                    c = mid + (dx, dy); sc = samp(c[0] + t * u[0], c[1] + t * u[1]).mean()
                    if best is None or sc > best[0]: best = (sc, c, u)
        sc, c, u = best; t = np.arange(-L / 2 - 14, L / 2 + 14.01, 0.5); prof = samp(c[0] + t * u[0], c[1] + t * u[1])
        pk = np.percentile(prof[(abs(t) < L / 2 * 0.8)], 80); on = prof > 0.35 * pk
        i0 = np.argmin(abs(t)); lo = i0; hi = i0
        while lo > 0 and (on[lo - 1] or (lo > 6 and on[lo - 6:lo - 1].any())): lo -= 1     # bridge gaps of up to 3 px (dotted strokes)
        while hi < len(t) - 1 and (on[hi + 1] or (hi < len(t) - 6 and on[hi + 2:hi + 7].any())): hi += 1
        return [(c + t[lo] * u).tolist(), (c + t[hi] * u).tolist()]
    segs = []
    for s in strokes:
        for p, q in zip(s[:-1], s[1:]): segs.append(fit(p, q))
    # stroke width: full width at half maximum of the darkness across each piece, median over the pieces
    fw = []
    for p, q in segs:
        p, q = np.array(p), np.array(q); u = (q - p) / max(np.hypot(*(q - p)), 1e-6); nrm = np.array([-u[1], u[0]]); t = np.arange(-8, 8.01, 0.25)
        for f in (0.3, 0.5, 0.7):
            c = p + f * (q - p); prof = samp(c[0] + t * nrm[0], c[1] + t * nrm[1]); pk = prof.max()
            if pk > 15: fw.append((prof > pk / 2).sum() * 0.25)
    widths[n] = round(float(np.median(fw)), 2)
    out[n] = segs
    print(n, len(segs), 'pieces, width %.2f px' % widths[n])
# figures 4 and 6: the print is faint and broken, the line search does not hold; the pieces are as read by hand on enlarged views
out['4'] = [[[1000, 1757], [1006, 1690]], [[1002, 1690], [1010, 1689]], [[994, 1759], [1003, 1757]], [[1017, 1771], [1029, 1678]], [[1012, 1771], [1023, 1772]],
            [[1031, 1753], [1043, 1692]], [[1004, 1720], [1037, 1717]], [[1013, 1678], [1070, 1675]], [[1070, 1675], [1068, 1686]]]
out['6'] = [[[549, 268], [546, 307]], [[563, 253], [556, 322]], [[577, 268], [571, 311]], [[546, 286], [575, 288]], [[553, 252], [588, 252]], [[588, 252], [597, 262]]]
json.dump(dict(segs=out, widths=widths), open('/home/claude/svg/mono_segs.json', 'w'))
