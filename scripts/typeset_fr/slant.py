"""Slant of every word in the scans: the shear at which the vertical strokes line up best (sharpest column profile).
Upright type gives a shear near 0, italic type about 0.25 to 0.35 (tangent of the angle)."""
import sys, json, pickle, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import ink
SH = np.arange(-0.10, 0.4501, 0.025)
def word_slant(D, l, w, s):
    asc = max(l['asc'], 20 * s); yb = ink.base_at(l, (w['x0'] + w['x1']) / 2); top = int(yb - 1.0 * asc); bot = int(yb + 0.12 * asc); pad = int(0.5 * asc)
    x0 = int(w['x0']) - pad; x1 = int(w['x1']) + pad
    if top < 0 or x0 < 0 or x1 >= D.shape[1] or bot >= D.shape[0] or bot - top < 8: return None
    c = np.asarray(D[top:bot, x0:x1], np.float32); c[:, :pad - 2 * s] *= 0.0; c[:, c.shape[1] - pad + 2 * s:] *= 0.0; H, Wd = c.shape; best = None; vals = []
    for sh in SH:
        M = np.float32([[1, sh, -sh * (H - 1)], [0, 1, 0]])          # x' = x + sh * (y - bottom): moves the top to the left for positive slant
        p = cv2.warpAffine(c, M, (Wd, H), flags=cv2.INTER_LINEAR).sum(axis=0); vals.append(float((np.diff(p) ** 2).sum()))
    vals = np.array(vals); k = int(vals.argmax()); return float(SH[k]), float(vals[k] / (np.median(vals) + 1e-6))
if __name__ == '__main__':
    out = {}
    for P in ink.layers():
        D = ink.dark(P['pno']); s = ink.scale(P['pno'])
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter': continue
            for wi, w in enumerate(l['words']):
                r = word_slant(D, l, w, s)
                if r: out[(P['pno'], li, wi)] = r
    pickle.dump(out, open('/home/claude/repro/slant.pkl', 'wb')); print(len(out))
