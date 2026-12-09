"""Plate I of Fol 1872 from the 600-dpi TIFF: (B) SVG with grey dots, one file per figure, and (C) cleaned grey images.
1. Darkness from the red channel: the ink is a neutral grey; foxing and mould stains (brown-orange) leave the red channel at the
   level of the paper. Paper level = closing + wide blur, never below the 99th percentile; darkness = paper - red.
2. Dots and lines (B): darker than their surroundings (blur LSIG px) by LOCAL and than the paper by DELTA, or than the paper by DARK;
   found on the grey image enlarged 2x (1200 dpi). Each connected dot gets the mean darkness of its pixels in the scan, mapped to
   one of the greys GREYS by the limits EDGES. One SVG path per grey; outlines simplified to polygons (EPS px at 1200 dpi).
3. Cleaned image (C): grey = 255 x (1 - (darkness / (paper - BLACK)) ^ GAMMA), BLACK = 0.1th percentile of the red channel in the frame;
   kept only near the dots of the figure (dilation of PAD px), white elsewhere. 600 dpi, JPEG quality Q.
4. Each dot goes to the figure whose region holds its centre. Regions were drawn on the plate of Fol_1872_FR_OCR.pdf (view 1500 px
   wide) and are carried to the TIFF by the transform found by feature matching (jpg2tif.npy).
Usage: plate3.py [key=value ...]"""
import sys, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
opt = dict(a.split('=') for a in sys.argv[1:])
SRC = opt.get('src', '/mnt/user-data/uploads/20220907-0057.tif'); OUT = opt.get('out', '/home/claude/plate/out3/'); PL = 'Fol_1872_pl1'
SIGMA = float(opt.get('sigma', 0.5)); LSIG = float(opt.get('lsig', 4)); LOCAL = float(opt.get('local', 4)); DELTA = float(opt.get('delta', 10))
DARK = float(opt.get('dark', 70)); EPS = float(opt.get('eps', 0.7)); MINA = float(opt.get('mina', 4)); PAD = int(opt.get('pad', 14)); Q = int(opt.get('q', 85))
EDGES = [float(v) for v in opt.get('edges', '22,38,58,85').split(',')]
GREYS = [int(v) for v in opt.get('greys', '170,135,100,62,26').split(',')]
UP = 2; K = 5506 / 1500
M = np.load('/home/claude/plate/jpg2tif.npy')
REG = {
 'fig1': [(205, 205), (705, 205), (705, 600), (600, 640), (575, 1010), (480, 1140), (350, 1140), (350, 1080), (340, 1080), (340, 1005), (205, 1005)],
 'fig5': [(195, 1005), (340, 1005), (340, 1080), (350, 1080), (350, 1135), (355, 1135), (355, 1630), (195, 1630)],
 'fig6': [(355, 1135), (480, 1135), (480, 1600), (355, 1600)],
 'fig3': [(480, 1140), (575, 1010), (600, 640), (705, 600), (705, 570), (898, 570), (898, 1000), (965, 1000), (965, 1505), (480, 1505)],
 'fig2': [(880, 200), (1268, 200), (1268, 1098), (965, 1098), (965, 1000), (898, 1000), (898, 570), (880, 570)],
 'fig4': [(965, 1098), (1268, 1098), (1268, 1615), (965, 1615)],
 'fig7': [(480, 1505), (898, 1505), (898, 1645), (480, 1645)],
 'frame': [(165, 125), (1295, 125), (1295, 1730), (165, 1730)],
}
def tif(pts): p = np.array([(a * K, b * K) for a, b in pts], np.float64); return (p @ M[:, :2].T + M[:, 2]).astype(np.float32)
POLY = {k: tif(v) for k, v in REG.items()}
FX0, FY0 = [int(v) for v in POLY['frame'].min(0)]; FX1, FY1 = [int(v) for v in POLY['frame'].max(0)]
im = np.array(Image.open(SRC))[:, :, 0]
FX1 = min(FX1, im.shape[1] - 1); FY1 = min(FY1, im.shape[0] - 1); m = 80
c = np.pad(im, m, mode='edge')[FY0:FY1 + 2 * m, FX0:FX1 + 2 * m].astype(np.float32)
bg = cv2.morphologyEx(c, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))); bg = cv2.GaussianBlur(bg, (0, 0), 30)
bg = np.maximum(bg, np.percentile(c, 99))
raw = (bg - c)[m:-m, m:-m]; BLACK = float(np.percentile(c[m:-m, m:-m], 0.1)); PAPER = float(np.percentile(c, 99))
GAMMA = float(opt.get('gamma', 1.4))
clean = (255 - 255 * np.clip(raw / (PAPER - BLACK), 0, 1) ** GAMMA).astype(np.uint8)      # 600 dpi; GAMMA > 1 keeps the light tones light
d = cv2.GaussianBlur(bg - c, (0, 0), SIGMA)[m:-m, m:-m]; del c, bg
d2 = cv2.resize(d, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC); del d
loc = cv2.GaussianBlur(d2, (0, 0), LSIG * UP)
bw = (((d2 > loc + LOCAL) & (d2 > DELTA)) | (d2 > DARK)).astype(np.uint8); del loc, d2
r2 = cv2.resize(raw, None, fx=UP, fy=UP, interpolation=cv2.INTER_LINEAR)
n, lab = cv2.connectedComponents(bw, connectivity=8)
mean = np.bincount(lab.ravel(), weights=r2.ravel(), minlength=n) / np.maximum(np.bincount(lab.ravel(), minlength=n), 1); del r2
level = np.digitize(mean, EDGES)                                                 # 0..len(EDGES)
# isolated light dots (paper grain, show-through) are dropped: lightest grey and few other dots within about 1 mm
dens = cv2.blur(bw.astype(np.float32), (51, 51)); ISO = float(opt.get('iso', 0.03))
cs, hier = cv2.findContours(bw, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE); hier = hier[0]
print('dots', n - 1, 'contours', len(cs)); sys.stdout.flush()
BIG = 0.25 * bw.shape[0] * bw.shape[1]
groups = {k: [] for k in REG}; comp_fig = {}
names = list(REG)
for i, ct in enumerate(cs):
    if hier[i][3] != -1: continue
    x, y, w, h = cv2.boundingRect(ct)
    if cv2.contourArea(ct) < MINA and w * h < 2 * MINA: continue
    rings = [ct]; j = hier[i][2]
    while j != -1: rings.append(cs[j]); j = hier[j][0]
    px, py = ct[0][0]; lv = int(level[lab[py, px]])
    if lv == 0 and dens[py, px] < ISO: continue
    cx, cy = (x + w / 2) / UP + FX0, (y + h / 2) / UP + FY0
    if w * h > BIG: k = 'frame'
    else: k = next((k for k in names if cv2.pointPolygonTest(POLY[k], (float(cx), float(cy)), False) >= 0), 'frame')
    if k == 'frame' and lv == 0: continue            # outside the figures, the lightest dots are grain and show-through of the paper
    groups[k].append((lv, rings)); comp_fig[lab[py, px]] = names.index(k)
def dpath(items, ox, oy):
    out = []
    for rings in items:
        for r in rings:
            r = r.reshape(-1, 2)
            p = cv2.approxPolyDP(r.reshape(-1, 1, 2), EPS, True).reshape(-1, 2) if len(r) > 4 else r
            if len(p) < 3: p = r
            p = p - (ox, oy); o = 'M%d %d' % tuple(p[0]); cur = p[0]
            for q in p[1:]:
                dx, dy = int(q[0] - cur[0]), int(q[1] - cur[1]); o += 'l%d%s%d' % (dx, '' if dy < 0 else ' ', dy); cur = q
            out.append(o + 'z')
    return ''.join(out)
def paths(items, ox, oy):
    s = ''
    for lv, g in enumerate(GREYS):
        sel = [r for l, r in items if l == lv]
        if sel: s += '<path fill="#%02x%02x%02x" fill-rule="evenodd" d="%s"/>' % (g, g, g, dpath(sel, ox, oy))
    return s
# map of components to figures, for the cleaned images
cf = np.full(n, -1, np.int16)
for comp, f in comp_fig.items(): cf[comp] = f
figmap = cf[lab]; del lab
info = {}
for k in names:
    items = groups[k]
    if not items: continue
    pts = np.vstack([r.reshape(-1, 2) for _, rings in items for r in rings]); x0, y0 = np.maximum(pts.min(0) - 6, 0); x1, y1 = np.minimum(pts.max(0) + 6, (bw.shape[1] - 1, bw.shape[0] - 1))
    w, h = int(x1 - x0), int(y1 - y0)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%gpt" height="%gpt" viewBox="0 0 %d %d"><title>Fol 1872 Plate I %s</title>%s</svg>\n'
           % (w * 0.06, h * 0.06, w, h, k, paths(items, x0, y0)))
    open('%s%s_%s.svg' % (OUT, PL, k), 'w').write(svg)
    # cleaned image of the figure: pixels near its dots (600 dpi box = 1200 dpi box / 2)
    X0, Y0, X1, Y1 = int(x0 // UP), int(y0 // UP), int(x1 // UP) + 1, int(y1 // UP) + 1
    sub = (figmap[Y0 * UP:Y1 * UP:UP, X0 * UP:X1 * UP:UP] == names.index(k)).astype(np.uint8)
    sub = cv2.dilate(sub, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (PAD + 1, PAD + 1)))
    sub = cv2.GaussianBlur(sub.astype(np.float32), (0, 0), 2)
    img = 255 - (255 - clean[Y0:Y1, X0:X1].astype(np.float32)) * np.clip(sub, 0, 1)
    Image.fromarray(img.astype(np.uint8)).save('%s%s_%s_clean.jpg' % (OUT, PL, k), quality=Q, dpi=(600, 600))
    info[k] = dict(dots=len(items), x=int(x0), y=int(y0), w=w, h=h, svg_bytes=len(svg))
    print(k, info[k]); sys.stdout.flush()
# whole plate
W, H = bw.shape[1], bw.shape[0]
body = ''.join(paths(groups[k], 0, 0) for k in names if groups[k])
open('%s%s_whole.svg' % (OUT, PL), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="%gpt" height="%gpt" viewBox="0 0 %d %d"><title>Fol 1872 Plate I</title>%s</svg>\n' % (W * 0.06, H * 0.06, W, H, body))
Image.fromarray(clean).save('%s%s_whole_clean.jpg' % (OUT, PL), quality=Q, dpi=(600, 600))
json.dump(dict(parts=info, frame_box_tif=[FX0, FY0, FX1, FY1], black=BLACK, paper=PAPER, edges=EDGES, greys=GREYS), open('%s%s_parts.json' % (OUT, PL), 'w'), indent=1)
