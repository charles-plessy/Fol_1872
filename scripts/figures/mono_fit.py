"""Refine the hand-read strokes of each HF monogram on the scan: each stroke is shifted (within 4 px), then each of its points
(within 3 px), to the position where the mean darkness sampled along it is greatest. Writes mono_strokes_fit.json and the
stroke width of each monogram (dark area / stroke length)."""
import json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
b = json.load(open('/home/claude/svg/boxes.json')); MONO = json.load(open('/home/claude/svg/monograms.json')); ST = json.load(open('/home/claude/svg/mono_strokes.json'))
def samples(p):
    pts = []
    for (x0, y0), (x1, y1) in zip(p[:-1], p[1:]):
        n = max(2, int(np.hypot(x1 - x0, y1 - y0)))
        for t in np.linspace(0, 1, n, endpoint=False): pts.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0)))
    pts.append(p[-1]); return np.array(pts)
out = {}; widths = {}
for n, strokes in ST.items():
    nm, X0, Y0, X1, Y1 = MONO[n]; v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif'); m = 40
    a = np.array(Image.open(sp).convert('L'))[v['y'] + Y0 - m:v['y'] + Y1 + m, v['x'] + X0 - m:v['x'] + X1 + m].astype(np.float32)
    bg = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), (0, 0), 12); d = cv2.GaussianBlur(np.clip(bg - a, 0, None), (0, 0), 1.2)
    ox, oy = X0 - m, Y0 - m
    def score(p):
        s = samples(p); xs = np.clip(s[:, 0] - ox, 0, d.shape[1] - 1); ys = np.clip(s[:, 1] - oy, 0, d.shape[0] - 1)
        return cv2.remap(d, xs.astype(np.float32).reshape(1, -1), ys.astype(np.float32).reshape(1, -1), cv2.INTER_LINEAR).mean()
    res = []
    for p in strokes:
        p = np.array(p, float); best = (score(p), 0, 0)
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                sc = score(p + (dx, dy)); best = max(best, (sc, dx, dy))
        p = p + best[1:]
        for _ in range(2):
            for i in range(len(p)):
                bb = (score(p), 0, 0)
                for dx in range(-3, 4):
                    for dy in range(-3, 4):
                        q = p.copy(); q[i] += (dx, dy); bb = max(bb, (score(q), dx, dy))
                p[i] += bb[1:]
        res.append(p.round(1).tolist())
    out[n] = res
    # width: dark pixels (darkness > 40% of the stroke maximum) near the strokes / total length
    mask = np.zeros_like(d, np.uint8)
    for p in res: cv2.polylines(mask, [np.int32((np.array(p) - (ox, oy)))], False, 1, 9)
    thr = 0.4 * np.percentile(d[mask > 0], 95); area = ((d > thr) & (mask > 0)).sum()
    L = sum(np.hypot(*np.diff(np.array(p), axis=0).T).sum() for p in res); widths[n] = round(float(area / L), 2)
    print(n, 'width %.2f px' % widths[n])
json.dump(dict(strokes=out, widths=widths), open('/home/claude/svg/mono_strokes_fit.json', 'w'))
