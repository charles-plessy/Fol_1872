"""Plate I of Fol 1872 as SVG: one file per figure, one for the frame and lettering, and one of the whole plate.
Source: the plate image of Fol_1872_FR_OCR.pdf (page 57, 600-dpi JPEG).
1. Darkness from the red channel only: the ink is a neutral grey and lowers the three channels, the foxing and mould stains
   (brown-orange) leave the red channel at the level of the paper (paper 242, stains 240, ink 150-235 on a 0-255 scale).
2. Paper level = closing and wide blur, never below the 99th percentile of the region; darkness = paper - red.
3. Ink = darker than the surroundings (blur of LSIG px) by LOCAL and darker than the paper by DELTA, or darker than the paper
   by DARK (solid lines). So each engraved dot stays a dot also in shaded areas, and tone is rendered by the density of the dots,
   as in the engraving itself.
4. Grey image enlarged 2x before the threshold; outlines are the contours of the dots simplified to polygons (EPS px at 1200 dpi).
5. Each closed outline (with its holes) goes to the figure whose region (polygon below) holds its centre.
Usage: plate2.py [key=value ...]"""
import sys, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
opt = dict(a.split('=') for a in sys.argv[1:])
SRC = opt.get('src', '/home/claude/plate/src/p57-000.jpg'); OUT = opt.get('out', '/home/claude/plate/out/'); PL = opt.get('plate', 'pl1')
SIGMA = float(opt.get('sigma', 0.5)); LSIG = float(opt.get('lsig', 4)); LOCAL = float(opt.get('local', 8)); DELTA = float(opt.get('delta', 15))
DARK = float(opt.get('dark', 70)); EPS = float(opt.get('eps', 0.7)); MINA = float(opt.get('mina', 6)); INK = opt.get('ink', '#1a1a1a'); UP = 2
K = 5506 / 1500                                     # regions below are given on a view of the plate 1500 px wide
REG = {                                             # polygons (view px); the first that holds the centre of a shape takes it
 'fig1': [(205, 205), (705, 205), (705, 600), (600, 640), (575, 1010), (480, 1140), (350, 1140), (350, 1080), (340, 1080), (340, 1005), (205, 1005)],
 'fig5': [(195, 1005), (340, 1005), (340, 1080), (350, 1080), (350, 1135), (355, 1135), (355, 1630), (195, 1630)],
 'fig6': [(355, 1135), (480, 1135), (480, 1600), (355, 1600)],
 'fig3': [(480, 1140), (575, 1010), (600, 640), (705, 600), (705, 570), (898, 570), (898, 1000), (965, 1000), (965, 1505), (480, 1505)],
 'fig2': [(880, 200), (1268, 200), (1268, 1098), (965, 1098), (965, 1000), (898, 1000), (898, 570), (880, 570)],
 'fig4': [(965, 1098), (1268, 1098), (1268, 1580), (965, 1580)],
 'fig7': [(480, 1505), (898, 1505), (898, 1600), (480, 1600)],
 'frame': [(165, 125), (1295, 125), (1295, 1730), (165, 1730)],
}
im = np.array(Image.open(SRC))
def ink(x0, y0, x1, y1, m=80):
    c = im[y0 - m:y1 + m, x0 - m:x1 + m, 0].astype(np.float32)
    bg = cv2.morphologyEx(c, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))); bg = cv2.GaussianBlur(bg, (0, 0), 30)
    bg = np.maximum(bg, np.percentile(c, 99))
    d = cv2.GaussianBlur(bg - c, (0, 0), SIGMA)[m:-m, m:-m]
    d = cv2.resize(d, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC); loc = cv2.GaussianBlur(d, (0, 0), LSIG * UP)
    return ((d > loc + LOCAL) & (d > DELTA)) | (d > DARK)
# the whole frame region at once (about 2 GB of memory), contours in 1200-dpi px of the plate image
FX0, FY0 = int(165 * K), int(125 * K); FX1, FY1 = int(1295 * K), int(1730 * K)
bw = ink(FX0, FY0, FX1, FY1).astype(np.uint8)
cs, hier = cv2.findContours(bw, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE); hier = hier[0]; del bw
shapes = []; off = np.array([FX0 * UP, FY0 * UP])
for i, c in enumerate(cs):
    if hier[i][3] != -1: continue                   # holes are taken with their outer contour
    x, y, w, h = cv2.boundingRect(c)
    if cv2.contourArea(c) < MINA and w * h < 2 * MINA: continue
    ring = [c]; j = hier[i][2]
    while j != -1: ring.append(cs[j]); j = hier[j][0]
    shapes.append(((x + w / 2) / UP + FX0, (y + h / 2) / UP + FY0, [r.reshape(-1, 2) + off for r in ring], w * h))
print('shapes', len(shapes))
def inside(poly, x, y): return cv2.pointPolygonTest(np.array([(a * K, b * K) for a, b in poly], np.float32), (float(x), float(y)), False) >= 0
groups = {k: [] for k in REG}
BIG = (1268 - 183) * K * UP * (1655 - 160) * K * UP * 0.5   # a contour whose box covers half the plate is the frame line
assign = []
for cx, cy, rings, area in shapes:
    if area > BIG: groups['frame'].append(rings); assign.append((cx, cy, -1)); continue
    for i_, (k, poly) in enumerate(REG.items()):
        if inside(poly, cx, cy): groups[k].append(rings); assign.append((cx, cy, i_)); break
    else: assign.append((cx, cy, -2))
np.save(OUT + PL + '_assign.npy', np.array(assign))
def d_of(rings_list, ox, oy):
    out = []
    for rings in rings_list:
        for r in rings:
            p = cv2.approxPolyDP(r.reshape(-1, 1, 2).astype(np.int32), EPS, True).reshape(-1, 2) if len(r) > 4 else r
            if len(p) < 3: p = r
            p = p - (ox, oy); o = 'M%d %d' % tuple(p[0]); cur = p[0]
            for q in p[1:]:
                dx, dy = int(q[0] - cur[0]), int(q[1] - cur[1]); o += 'l%d%s%d' % (dx, '' if dy < 0 else ' ', dy); cur = q
            out.append(o + 'z')
    return ''.join(out)
info = {}
for k, poly in REG.items():
    rl = groups[k]
    if not rl: continue
    pts = np.vstack([r for rings in rl for r in rings]); bx0, by0 = pts.min(0) - 4; bx1, by1 = pts.max(0) + 4
    w, h = int(bx1 - bx0), int(by1 - by0)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%gpt" height="%gpt" viewBox="0 0 %d %d"><title>Fol 1872 Plate I %s</title>'
           '<path fill="%s" fill-rule="evenodd" d="%s"/></svg>\n') % (w * 0.06, h * 0.06, w, h, k, INK, d_of(rl, bx0, by0))
    fn = '%s%s_%s.svg' % (OUT, PL, k); open(fn, 'w').write(svg)
    info[k] = dict(shapes=len(rl), x=int(bx0), y=int(by0), w=w, h=h, bytes=len(svg)); print(k, info[k])
# whole plate: the figure files placed at their positions
X0 = FX0 * UP; Y0 = FY0 * UP; W = (FX1 - FX0) * UP; H = (FY1 - FY0) * UP
body = ''.join('<path fill="%s" fill-rule="evenodd" d="%s"/>' % (INK, d_of(groups[k], X0, Y0)) for k in REG if groups[k])
open('%s%s_whole.svg' % (OUT, PL), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="%gpt" height="%gpt" viewBox="0 0 %d %d"><title>Fol 1872 Plate I</title>%s</svg>\n' % (W * 0.06, H * 0.06, W, H, body))
json.dump(info, open('%s%s_parts.json' % (OUT, PL), 'w'), indent=1)
