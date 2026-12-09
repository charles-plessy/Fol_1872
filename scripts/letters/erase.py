"""erase.py page out.tif: the TIFF of a page with its engraved reference letters erased, for tracing the SVGs again.
Each letter (lettermask.fullmask, which takes rather too much than too little) is filled piece by piece (22-px tiles, from the
edge inward) with patches of the same image taken beside it: for each piece, among shifts of 0.25-2.8 letter sizes in 24 directions,
the one whose surroundings best match the known surroundings of the piece (mean difference of the colour on a ring of 10 px,
plus 0.7 x the difference between the mean colour of the patch and that of the ring), and whose patch touches no letter;
the patch is shifted in colour by the difference between the mean colours of the two rings, at most 10 levels. Hatching and stipple go on under the letter in this way;
on blank paper the patch is blank paper. Writes a report of the shifts chosen (out.tif.json)."""
import sys, json, numpy as np, cv2
from PIL import Image
sys.path.insert(0, '/home/claude/letters'); import lettermask
Image.MAX_IMAGE_PIXELS = None
page, out = int(sys.argv[1]), sys.argv[2]
LAB = [l for l in json.load(open('/home/claude/letters/labels.json')) if l['page'] == page]
rgb = np.array(Image.open('/mnt/user-data/uploads/20220907-%04d.tif' % page).convert('RGB')); red = rgb[:, :, 0].copy(); H, W = red.shape
def gbox(l):
    bx = list(l['box']); n = l['text'].count('′')
    if n: h = bx[3] - bx[1]; bx = [bx[0], bx[1] - 0.25 * h, bx[2] + (0.25 + 0.3 * n) * h, bx[3]]
    return bx, n
masks = []
for l in LAB:
    bx, n = gbox(l); r = lettermask.fullmask(red, bx, primes=n)
    masks.append((l, r))
allc = np.zeros((H, W), np.uint8); D9 = np.ones((9, 9), np.uint8)       # number of letters (widened by 4 px) at each pixel
for l, r in masks:
    if r: m, x, y, _ = r; allc[y:y + m.shape[0], x:x + m.shape[1]] += cv2.dilate(m, D9)
K1 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)); K2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))
rep = {}
for l, r in masks:
    if not r: rep[l['id']] = None; continue
    m, x, y, _ = r; ys, xs = np.nonzero(m); P = 14
    x0, y0, x1, y1 = xs.min() - P, ys.min() - P, xs.max() + P + 1, ys.max() + P + 1
    mm = m[max(y0, 0):y1, max(x0, 0):x1]; x0, y0 = x + max(x0, 0), y + max(y0, 0); hh, ww = mm.shape
    ring = (cv2.dilate(mm, K2) > 0) & ~(cv2.dilate(mm, K1) > 0); inner = mm > 0
    own = np.zeros((H, W), np.uint8); own[y:y + m.shape[0], x:x + m.shape[1]] = cv2.dilate(m, D9)
    allm = (allc - own) > 0                                  # other letters; this letter's own pixels count while unfilled
    allm[y0:y0 + hh, x0:x0 + ww] |= cv2.dilate(inner.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; del own
    size = max(hh, ww) - 2 * P; todo = inner.copy(); shifts = []; T = 22
    while todo.any():
        # next piece: the 22-px tile of the remaining area with the most known pixels around it (the fill goes inward)
        ty, tx = np.nonzero(todo); best_t = None
        for cy in range(ty.min(), ty.max() + 1, T):
            for cx in range(tx.min(), tx.max() + 1, T):
                piece = np.zeros_like(todo); piece[cy:cy + T, cx:cx + T] = todo[cy:cy + T, cx:cx + T]
                if not piece.any(): continue
                rg = (cv2.dilate(piece.astype(np.uint8), K2) > 0) & ~todo
                if best_t is None or rg.sum() / piece.sum() > best_t[0]: best_t = (rg.sum() / piece.sum(), piece, rg)
        _, piece, rg = best_t
        reg = rgb[y0:y0 + hh, x0:x0 + ww]; tr = reg.astype(np.float32); tmean = tr[rg].mean(0); best = None
        for f in (0.25, 0.35, 0.5, 0.7, 0.9, 1.2, 1.6, 2.1, 2.8):
            for a in range(0, 360, 15):
                dx = int(round(np.cos(np.radians(a)) * f * size)); dy = int(round(np.sin(np.radians(a)) * f * size))
                sx, sy = x0 + dx, y0 + dy
                if sx < 0 or sy < 0 or sx + ww > W or sy + hh > H: continue
                if allm[sy:sy + hh, sx:sx + ww][piece | rg].any(): continue        # the source holds no letter
                sr = rgb[sy:sy + hh, sx:sx + ww].astype(np.float32)
                sc = float(np.abs(sr[rg] - tr[rg]).mean()) + 0.7 * float(np.abs(sr[piece].mean(0) - tmean).mean())
                if best is None or sc < best[0]: best = (sc, dx, dy)
        if best is None: break
        sc, dx, dy = best; src = rgb[y0 + dy:y0 + dy + hh, x0 + dx:x0 + dx + ww].copy()
        # tone: the patch is shifted by the difference between the mean colours of the two rings (known pixels only)
        off = np.clip(tr[rg].mean(0) - src.astype(np.float32)[rg].mean(0), -10, 10)
        reg[piece] = np.clip(src[piece].astype(np.float32) + off, 0, 255).astype(np.uint8)
        todo &= ~piece; shifts.append((dx, dy, round(sc, 1)))
        allm[y0:y0 + hh, x0:x0 + ww] &= ~(piece & ~(cv2.dilate(todo.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0))   # filled pixels may serve as source
    if todo.any(): rep[l['id']] = 'no patch'; continue
    allc[y:y + m.shape[0], x:x + m.shape[1]] -= cv2.dilate(m, D9)       # the filled letter is no longer a letter
    rep[l['id']] = dict(pieces=shifts)
Image.fromarray(rgb).save(out, compression='tiff_lzw')
json.dump(rep, open(out + '.json', 'w'), indent=0)
print(page, 'letters', len(LAB), 'erased', sum(isinstance(v, dict) for v in rep.values()), 'not', [k for k, v in rep.items() if not isinstance(v, dict)])
