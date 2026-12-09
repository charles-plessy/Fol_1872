"""Find the HF monogram of the draughtsman in each figure scan by template matching (template: figure 8)."""
import json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
b = json.load(open('/home/claude/svg/boxes.json'))
FIGS = {'p06_f0': 1, 'p06_f1': 2, 'p06_f2': 3, 'p08_f0': 4, 'p10_f0': 5, 'p15_f0': 6, 'p23_f0': 7, 'p23_f1': 8, 'p24_f0': 9, 'p47_f0': 10}
def box(nm, pad=0):
    v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif')
    im = np.array(Image.open(sp).convert('L')).astype(np.float32)
    return im[v['y'] - pad:v['y'] + v['h'] + pad, v['x'] - pad:v['x'] + v['w'] + pad]
def dark(a):
    bg = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), (0, 0), 15)
    return np.clip(bg - a, 0, 255)
t = dark(box('p23_f1'))[410:505, 730:845]
res = {}
for nm, n in FIGS.items():
    d = dark(box(nm)); best = None
    for s in np.arange(0.6, 1.45, 0.05):
        for ang in range(-20, 21, 4):
            tt = cv2.resize(t, None, fx=s, fy=s); h, w = tt.shape
            M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1); tt = cv2.warpAffine(tt, M, (w, h))
            if tt.shape[0] >= d.shape[0] or tt.shape[1] >= d.shape[1]: continue
            r = cv2.matchTemplate(d, tt, cv2.TM_CCOEFF_NORMED); _, v, _, loc = cv2.minMaxLoc(r)
            if best is None or v > best[0]: best = (float(v), float(s), ang, loc[0] + w / 2, loc[1] + h / 2)
    res[n] = best; print(n, nm, 'score %.2f scale %.2f angle %d centre %.0f %.0f' % best)
json.dump(res, open('/home/claude/svg/mono_found.json', 'w'))
