"""Verification tiles for chosen candidates and for letters located by hand; region zooms."""
import sys, json
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
_c = {}
def page(k):
    if k not in _c: _c[k] = (Image.open(f'/home/claude/batch/p{55 + 2 * k:02d}.jpg').convert('RGB'), np.load(f'/home/claude/plates/pl{k:02d}_ink.npy'))
    return _c[k]
def clip_box(ink, c):
    x0, y0, x1, y1 = [int(v) for v in c]; win = ink[y0:y1, x0:x1]
    lab, n = ndimage.label(win, structure=np.ones((3, 3))); keep = np.zeros_like(win)
    for q, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = sl
        if not (ys.start == 0 or xs.start == 0 or ys.stop == win.shape[0] or xs.stop == win.shape[1]): keep |= lab == q
    if keep.sum() < 40: return None
    yy, xx = np.nonzero(keep); return [int(x0 + xx.min()), int(y0 + yy.min()), int(x0 + xx.max() + 1), int(y0 + yy.max() + 1)]
def snap_point(k, cx, cy, r=48):
    """Box of the letter near a point: the ink components that lie wholly inside a window around it (nearest group to the centre)."""
    im, ink = page(k); x0, y0 = int(cx - r), int(cy - r); win = ink[y0:y0 + 2 * r, x0:x0 + 2 * r]
    lab, n = ndimage.label(win, structure=np.ones((3, 3))); best = None
    for q, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = sl
        if ys.start == 0 or xs.start == 0 or ys.stop == win.shape[0] or xs.stop == win.shape[1]: continue
        if (lab[sl] == q).sum() < 30: continue
        d = abs((xs.start + xs.stop) / 2 - r) + abs((ys.start + ys.stop) / 2 - r)
        if best is None or d < best[0]: best = (d, [x0 + xs.start, y0 + ys.start, x0 + xs.stop, y0 + ys.stop])
    return best[1] if best else None
def tiles(k, items, name, cols=10, t=150, hh=75):
    """items: list of (label, box or None, centre)"""
    im, ink = page(k); rows = (len(items) + cols - 1) // cols
    sh = Image.new('RGB', (cols * (t + 2), rows * (t + 20)), 'white'); d = ImageDraw.Draw(sh)
    for q, (lab, box, (cx, cy)) in enumerate(items):
        cr = im.crop((cx - hh, cy - hh, cx + hh, cy + hh)).resize((t, t), Image.LANCZOS); dd = ImageDraw.Draw(cr); z = t / (2 * hh)
        if box: dd.rectangle([(box[0] - cx + hh) * z - 2, (box[1] - cy + hh) * z - 2, (box[2] - cx + hh) * z + 2, (box[3] - cy + hh) * z + 2], outline=(230, 0, 0), width=1)
        X, Y = (q % cols) * (t + 2), (q // cols) * (t + 20); sh.paste(cr, (X, Y + 18)); d.text((X + 3, Y + 1), lab, fill=(0, 0, 160), font=F)
    sh.save(name); return sh.size
def region(k, x0, y0, x1, y1, name, width=1500):
    im, ink = page(k); c = im.crop((x0, y0, x1, y1)); z = width / c.width; c = c.resize((width, round(c.height * z)), Image.LANCZOS); d = ImageDraw.Draw(c)
    step = 100 if (x1 - x0) > 900 else 50
    for gx in range((x0 // step + 1) * step, x1, step):
        d.line([((gx - x0) * z, 0), ((gx - x0) * z, 8)], fill=(160, 0, 160), width=1); d.text(((gx - x0) * z + 2, 1), str(gx), fill=(160, 0, 160), font=F)
    for gy in range((y0 // step + 1) * step, y1, step):
        d.line([(0, (gy - y0) * z), (8, (gy - y0) * z)], fill=(160, 0, 160), width=1); d.text((10, (gy - y0) * z - 7), str(gy), fill=(160, 0, 160), font=F)
    c.save(name); return c.size

_g = {}
def gray(k):
    if k not in _g: _g[k] = np.asarray(Image.open(f'/home/claude/batch/p{55 + 2 * k:02d}.jpg').convert('L')).astype(np.int16)
    return _g[k]
def snap_dark(k, cx, cy, r=60, reach=34, hmax=64, wmax=80):
    """Box of a letter printed over shading: the ink that is clearly darker than its surroundings, nearest to the point.
    The threshold is taken from the window itself (Otsu on the darkness), then raised until the blob at the point has the size of a letter."""
    import cv2
    g = gray(k); x0, y0 = int(cx - r), int(cy - r); win = g[y0:y0 + 2 * r, x0:x0 + 2 * r]
    bg = np.percentile(win, 90); dark = np.clip(bg - win, 0, 255).astype(np.uint8)
    t0, _ = cv2.threshold(dark, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU); best = None
    for t in range(int(max(30, t0)), 200, 6):
        m = dark > t; lab, n = ndimage.label(m, structure=np.ones((3, 3))); cand = []
        for q, sl in enumerate(ndimage.find_objects(lab), 1):
            ys, xs = sl; a = int((lab[sl] == q).sum())
            if a < 12: continue
            d = np.hypot((xs.start + xs.stop) / 2 - r, (ys.start + ys.stop) / 2 - r)
            if d <= reach: cand.append((d, ys.start, ys.stop, xs.start, xs.stop, a))
        if not cand: continue
        cand.sort(); c = cand[0]; bx = [c[3], c[1], c[4], c[2]]
        for d in cand[1:]:                                    # other pieces of the same letter: close to the box
            if d[3] < bx[2] + 5 and d[4] > bx[0] - 5 and d[1] < bx[3] + 5 and d[2] > bx[1] - 5: bx = [min(bx[0], d[3]), min(bx[1], d[1]), max(bx[2], d[4]), max(bx[3], d[2])]
        w, h = bx[2] - bx[0], bx[3] - bx[1]; edge = bx[0] <= 0 or bx[1] <= 0 or bx[2] >= 2 * r or bx[3] >= 2 * r
        if w <= wmax and h <= hmax and not edge and h >= 14: best = (t, [x0 + bx[0], y0 + bx[1], x0 + bx[2], y0 + bx[3]]); break
    return best

def zooms(k, pts, name, half=50, z=3.6, cols=4):
    """Enlarged cells with a 10-px grid (full-resolution coordinates) to read the box of a letter by eye."""
    im, ink = page(k); c = int(2 * half * z); m = 34; rows = (len(pts) + cols - 1) // cols
    sh = Image.new('RGB', (cols * (c + m + 6), rows * (c + m + 6)), 'white'); d = ImageDraw.Draw(sh)
    for q, (cx, cy, t) in enumerate(pts):
        X, Y = (q % cols) * (c + m + 6), (q // cols) * (c + m + 6)
        cr = im.crop((cx - half, cy - half, cx + half, cy + half)).resize((c, c), Image.LANCZOS); sh.paste(cr, (X + m, Y + m))
        for g in range((cx - half) // 10 * 10 + 10, cx + half, 10):
            x = X + m + (g - cx + half) * z; d.line([x, Y + m, x, Y + m + c], fill=(255, 120, 120) if g % 50 else (255, 0, 0), width=1)
            if g % 20 == 0: d.text((x - 12, Y + m - 14), str(g), fill=(120, 0, 120), font=F)
        for g in range((cy - half) // 10 * 10 + 10, cy + half, 10):
            y = Y + m + (g - cy + half) * z; d.line([X + m, y, X + m + c, y], fill=(255, 120, 120) if g % 50 else (255, 0, 0), width=1)
            if g % 20 == 0: d.text((X, y - 7), str(g), fill=(120, 0, 120), font=F)
        d.text((X + 2, Y + 2), t, fill=(0, 0, 160), font=F)
    sh.save(name); return sh.size

def bigzoom(cells, name, half=30, z=9, cols=4, stretch=True):
    """cells: (k, label, cx, cy). Enlarged cells with stretched contrast, for telling similar glyphs apart."""
    from PIL import ImageOps
    cw = 2 * half * z; rows = (len(cells) + cols - 1) // cols; sh = Image.new('RGB', (cols * (cw + 8), rows * (cw + 24)), 'white'); d = ImageDraw.Draw(sh)
    for q, (k, lab, cx, cy) in enumerate(cells):
        im, ink = page(k); cr = im.crop((cx - half, cy - half, cx + half, cy + half)).convert('L')
        if stretch: cr = ImageOps.autocontrast(cr, cutoff=1)
        cr = cr.resize((cw, cw), Image.BICUBIC); X, Y = (q % cols) * (cw + 8), (q // cols) * (cw + 24); sh.paste(cr, (X, Y + 20)); d.text((X + 2, Y + 2), f'pl {k} {lab} @{cx},{cy}', fill=(0, 0, 150), font=F)
    sh.save(name); return sh.size
