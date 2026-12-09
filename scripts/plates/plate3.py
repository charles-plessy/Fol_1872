"""A plate of Fol 1872 from its 600-dpi TIFF (plate I by default; another plate with cfg=plateN.json): (B) SVG with grey dots, one file per figure, and (C) cleaned grey images.
1. Darkness from the red channel: the ink is a neutral grey; foxing and mould stains (brown-orange) leave the red channel at the
   level of the paper. Paper level = closing + wide blur, never below the 99th percentile; darkness = paper - red.
   Stains that still darken the red channel (darker brown spots, fibres) are recognised by colour. Excess = mean optical density
   of a dot in blue minus that expected of the ink (1.08 x red + 0.03, measured on plate XI); ratio = blue / red density.
   A dot no longer than SL px at 1200 dpi is a stain if ratio >= 2.2 and excess > 0.025, or ratio >= 1.9 and excess > 0.065,
   or excess > 0.08; a longer one only if ratio >= 2.4 and excess > 0.08 (long light lines of some plates have ratio about 2).
   Where dots are dense (share of dot pixels within about 2 mm >= SD), a dot is a stain only if its excess is 0.15 above the mean
   excess of the dots around it, or 0.05 above it with ratio >= 2.8: ink dots tinted by a stain lying over hatching have
   ratio 1.6-2.6 and are kept, as are faint brown specks of that colour within hatching.
   Stains are dropped from B and filled from their surroundings in C (stain=0 turns this off).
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
ROMAN = 'I'
if 'cfg' in opt:                                     # a plate described by a file: TIFF, name, and regions given in TIFF pixels
    C = json.load(open(opt['cfg'])); SRC = opt.get('src', C['src']); PL = C['name']; ROMAN = C['roman']
    REG = C['regions']; POLY = {k: np.array(v, np.float32) for k, v in REG.items()}
FX0, FY0 = [int(v) for v in POLY['frame'].min(0)]; FX1, FY1 = [int(v) for v in POLY['frame'].max(0)]
rgb = np.array(Image.open(SRC))[:, :, :3]; im = rgb[:, :, 0]
FX1 = min(FX1, im.shape[1] - 1); FY1 = min(FY1, im.shape[0] - 1); m = 80
def odc(ch):                                         # optical density of one channel against the local paper, smoothed
    x = np.pad(rgb[:, :, ch], m, mode='edge')[FY0:FY1 + 2 * m, FX0:FX1 + 2 * m].astype(np.float32) + 1
    b = cv2.GaussianBlur(cv2.morphologyEx(x, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))), (0, 0), 30)
    return cv2.GaussianBlur(np.log(np.maximum(b, x) / x), (0, 0), 1)[m:-m, m:-m]
ODR, ODB = odc(0), odc(2); del rgb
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
n, lab, STA, CEN = cv2.connectedComponentsWithStats(bw, connectivity=8)
mean = np.bincount(lab.ravel(), weights=r2.ravel(), minlength=n) / np.maximum(np.bincount(lab.ravel(), minlength=n), 1); del r2
cnt = np.maximum(np.bincount(lab.ravel(), minlength=n), 1)
mR = np.bincount(lab.ravel(), weights=cv2.resize(ODR, None, fx=UP, fy=UP).ravel(), minlength=n) / cnt
mB = np.bincount(lab.ravel(), weights=cv2.resize(ODB, None, fx=UP, fy=UP).ravel(), minlength=n) / cnt
# excess of blue over the ink in the dots around each point (Gaussian of NSIG px at 600 dpi), and the share of dots there
m6 = bw[::UP, ::UP].astype(np.float32); NSIG = float(opt.get('nsig', 40))
DN = cv2.GaussianBlur(m6, (0, 0), NSIG); NX = cv2.GaussianBlur((ODB - 1.08 * ODR - 0.03) * m6, (0, 0), NSIG) / np.maximum(DN, 1e-4); del ODR, ODB, m6
iy = np.clip((CEN[:, 1] / UP).astype(int), 0, DN.shape[0] - 1); ix = np.clip((CEN[:, 0] / UP).astype(int), 0, DN.shape[1] - 1)
dn, nx = DN[iy, ix], NX[iy, ix]; del DN, NX
if 'dump' in opt: np.savez(opt['dump'], mR=mR, mB=mB, cnt=cnt, mean=mean, cx=CEN[:, 0] / UP + FX0, cy=CEN[:, 1] / UP + FY0, w=STA[:, 2], h=STA[:, 3], dn=dn, nx=nx)
# stains: dots whose blue density exceeds that of the ink (blue = 1.08 x red + 0.03 in optical density) by much
STAIN = int(opt.get('stain', 1)); SL = float(opt.get('sl', 160))
ex = mB - (1.08 * mR + 0.03); ratio = mB / np.maximum(mR, 1e-3); small = np.maximum(STA[:, 2], STA[:, 3]) <= SL
stain = (STAIN > 0) & (cnt >= 4) & ((small & (((ratio >= 2.2) & (ex > 0.025)) | ((ratio >= 1.9) & (ex > 0.065)) | (ex > 0.08))) | ((ratio >= 2.4) & (ex > 0.08)))
# in dense dots, a dot is a stain only if it differs in colour from the dots around it (a stain over hatching tints all its dots,
# which are ink and are kept); where dots are sparse (share < SD), the colour of the dot alone decides
SD = float(opt.get('sd', 0.1)); stain &= (dn < SD) | (ex - nx > 0.15) | ((ratio >= 2.8) & (ex - nx > 0.05))
stain[0] = False
print('stain dots', int(stain.sum()))
if stain.any():                                      # in the cleaned image, stains are filled from their surroundings
    sm = cv2.dilate(stain[lab[::UP, ::UP]].astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    clean = cv2.inpaint(clean, sm, 5, cv2.INPAINT_TELEA); del sm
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
    if stain[lab[py, px]]: continue
    cx, cy = (x + w / 2) / UP + FX0, (y + h / 2) / UP + FY0
    def onbox(ct, x, y, w, h, tol=30):           # share of the outline lying on its own bounding box: about 1 for straight frame lines
        p = ct.reshape(-1, 2); return float(np.mean((np.abs(p[:, 0] - x) < tol) | (np.abs(p[:, 0] - x - w) < tol) | (np.abs(p[:, 1] - y) < tol) | (np.abs(p[:, 1] - y - h) < tol)))
    if max(w, h) > 1500 and (x < 400 or y < 400 or x + w > bw.shape[1] - 400 or y + h > bw.shape[0] - 400) and onbox(ct, x, y, w, h, max(40, 0.015 * max(w, h))) > 0.8: k = 'frame'      # tolerance for the slight tilt of the scan      # the frame lines, whole or in long pieces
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
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%gpt" height="%gpt" viewBox="0 0 %d %d"><title>Fol 1872 Plate %s %s</title>%s</svg>\n'
           % (w * 0.06, h * 0.06, w, h, ROMAN, k, paths(items, x0, y0)))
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
open('%s%s_whole.svg' % (OUT, PL), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="%gpt" height="%gpt" viewBox="0 0 %d %d"><title>Fol 1872 Plate %s</title>%s</svg>\n' % (W * 0.06, H * 0.06, W, H, ROMAN, body))
Image.fromarray(clean).save('%s%s_whole_clean.jpg' % (OUT, PL), quality=Q, dpi=(600, 600))
json.dump(dict(parts=info, frame_box_tif=[FX0, FY0, FX1, FY1], black=BLACK, paper=PAPER, edges=EDGES, greys=GREYS), open('%s%s_parts.json' % (OUT, PL), 'w'), indent=1)
