"""First templates of the sorts from the samples cut on the 600-dpi pages: registration to the mean, rejection of outliers, mean."""
import sys, pickle, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import segment
S = 2; XS = segment.XH * S; H = int(round(2.05 * XS)) + int(round(0.85 * XS)); BASE_ROW = 2.05 * XS      # frame of a sample: rows relative to its top; baseline near BASE_ROW
def canvas_of(smp, Wc, pad=10):
    """Sample on a canvas: ink-left edge at column pad+6*S (the patch has a margin of 6*S), baseline shifted to the common row (integer shift)."""
    p = smp['patch'].astype(np.float32) / 190.0; c = np.zeros((H + 2 * pad, Wc), np.float32)
    dy = int(round((smp['ptop'] + BASE_ROW) - smp['base']))            # rows by which the sample's baseline lies above the common row
    y0 = pad + dy; x0 = pad + (6 * S - (smp['ix0'] - smp['px0']))
    ph, pw = p.shape; ys0, xs0 = max(0, y0), max(0, x0); ye, xe = min(c.shape[0], y0 + ph), min(Wc, x0 + pw)
    if ye > ys0 and xe > xs0: c[ys0:ye, xs0:xe] = p[ys0 - y0:ye - y0, xs0 - x0:xe - x0]
    return c
def register(c, T, r=6):
    """Integer shift (dx, dy) of canvas c that fits template T best (normalised correlation), and the score."""
    core = T[r:-r, r:-r]; res = cv2.matchTemplate(c, core, cv2.TM_CCOEFF_NORMED); _, mx, _, loc = cv2.minMaxLoc(res)
    return r - loc[0], r - loc[1], mx
def shift(c, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]]); return cv2.warpAffine(c, M, (c.shape[1], c.shape[0]), flags=cv2.INTER_NEAREST, borderValue=0)
def build(samples, rounds=2):
    Wc = max(s['patch'].shape[1] for s in samples) + 24; C = np.stack([canvas_of(s, Wc) for s in samples]); keep = np.ones(len(C), bool); sc = np.ones(len(C))
    T = np.median(C, axis=0) if len(C) >= 3 else C.mean(axis=0)
    for it in range(rounds):
        if len(C) < 3: break
        R = [register(c, T) for c in C]; C2 = np.stack([shift(c, dx, dy) for c, (dx, dy, _) in zip(C, R)]); sc = np.array([r[2] for r in R])
        med = np.median(sc); mad = np.median(np.abs(sc - med)) + 1e-6; keep = sc > max(0.6, med - 4 * 1.4826 * mad)
        T = C2[keep].mean(axis=0) if keep.sum() >= 2 else C2.mean(axis=0); C = C2
    return T, keep, sc
def crop_template(T, thr=0.2, pad=10):
    ys, xs = np.nonzero(T > thr)
    if len(ys) == 0: return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return dict(img=T[y0:y1, x0:x1].copy(), base=float(pad + BASE_ROW - y0), y0=int(y0), x0=int(x0), h=int(y1 - y0), w=int(x1 - x0))
if __name__ == '__main__':
    samples = pickle.load(open('/home/claude/font/boot600.pkl', 'rb')); out = {}
    for srt, ss in sorted(samples.items(), key=lambda q: -len(q[1])):
        T, keep, sc = build(ss); t = crop_template(T)
        if t is None: continue
        t.update(n=len(ss), kept=int(keep.sum()), score=float(np.median(sc))); out[srt] = t
    pickle.dump(out, open('/home/claude/font/T0.pkl', 'wb'), protocol=4)
    print(len(out), 'templates'); print(' '.join(f"{k}:{v['kept']}/{v['n']}({v['w']}x{v['h']},b{v['base']:.0f},{v['score']:.2f})" for k, v in out.items()))
    # contact sheet
    from PIL import Image, ImageDraw, ImageFont
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14); cell_h = 200; x = 4; y = 0; sh = Image.new('L', (1700, 3000), 255); d = ImageDraw.Draw(sh)
    for k, v in out.items():
        im = Image.fromarray((255 - np.clip(v['img'], 0, 1) * 255).astype(np.uint8)); w = max(im.width, 60)
        if x + w > 1690: x = 4; y += cell_h
        oy = y + 22 + int(round(150 - v['base'])); sh.paste(im, (x, oy)); d.line([x, y + 22 + 150, x + w, y + 22 + 150], fill=160); d.text((x, y + 2), f"{k} {v['kept']}", fill=0, font=F); x += w + 14
    sh.crop((0, 0, 1700, y + cell_h)).save('/home/claude/font/T0.png'); print('sheet', (1700, y + cell_h))
