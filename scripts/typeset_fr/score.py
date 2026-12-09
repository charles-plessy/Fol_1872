"""A coarse agreement score between each typeset page and its scan: correlation of the blurred ink maps (tolerant to the small skew of the scans)."""
import sys, subprocess, glob, os, numpy as np, cv2, pickle
sys.path.insert(0, '/home/claude/font'); import ink
from PIL import Image
D = '/home/claude/repro/'
def run(pdf='repro.pdf', dpi=60):
    for g in glob.glob(D + 'sc_pg*.png'): os.remove(g)
    subprocess.run(['pdftoppm', '-r', str(dpi), '-gray', '-png', D + pdf, D + 'sc_pg'], check=True); files = sorted(glob.glob(D + 'sc_pg*.png')); out = []
    lo = pickle.load(open(D + 'layout.pkl', 'rb')); pnos = sorted(lo)
    for f, pno in zip(files, pnos):
        new = 1 - np.asarray(Image.open(f).convert('L'), np.float32) / 255; dk = np.asarray(ink.dark(pno), np.float32); sc = cv2.resize(np.clip(dk, 0, 1), (new.shape[1], new.shape[0]), interpolation=cv2.INTER_AREA)
        # only inside the text block (the scan has dark borders)
        m = lo[pno]['model']; pt = lo[pno]['pt']; k = dpi / 72 * pt; x0, x1 = int((m['XL'] - 40) * k), int((m['XR'] + 40) * k); ys = [l['y'] for l in lo[pno]['lines']]; y0, y1 = int((min(ys) - 80) * k), int((max(ys) + 60) * k)
        a = cv2.GaussianBlur(new[y0:y1, x0:x1], (0, 0), 3.0); b = cv2.GaussianBlur(sc[y0:y1, x0:x1], (0, 0), 3.0); c = float(np.corrcoef(a.ravel(), b.ravel())[0, 1]); out.append((pno, round(c, 3)))
    for g in glob.glob(D + 'sc_pg*.png'): os.remove(g)
    return out
if __name__ == '__main__':
    out = run(); print(' '.join(f'{p}:{c}' for p, c in out)); print('lowest:', sorted(out, key=lambda q: q[1])[:10])
