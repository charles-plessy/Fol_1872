"""Plates of Fol 1872 as SVG, one file per figure. Pilot.
Source: plate images of Fol_1872_FR_OCR.pdf (600-dpi JPEG).
Darkness is taken from the red channel: the ink is a neutral grey and lowers all three channels, while the foxing (brown-orange
stains of the paper) leaves the red channel almost unchanged (paper 242, foxing 240, ink 150-235).
Modes:
  adots - as dots, with a threshold that follows the surroundings, so that dots stay separate in toned areas
  dots  - every engraved dot and line traced as a black shape (the engraving as printed)
  tones - N grey levels, each traced as a filled region, stacked lightest first (a wash; the dots are not kept)
Usage: plate.py mode plate.jpg name x0 y0 x1 y1 [options as key=value]"""
import sys, numpy as np, cv2, potrace
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
mode, src, name = sys.argv[1:4]; x0, y0, x1, y1 = map(int, sys.argv[4:8])
opt = dict(a.split('=') for a in sys.argv[8:])
DELTA = float(opt.get('delta', 12)); SIGMA = float(opt.get('sigma', 0.7)); TURD = int(opt.get('turd', 3)); OPT = float(opt.get('opttol', 0.4))
LEVELS = [float(v) for v in opt.get('levels', '10,25,45,70').split(',')]
UP = int(opt.get('up', 2))
im = np.array(Image.open(src))
m = 60
c = im[y0 - m:y1 + m, x0 - m:x1 + m, 0].astype(np.float32)           # red channel
bg = cv2.morphologyEx(c, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))); bg = cv2.GaussianBlur(bg, (0, 0), 30)
bg = np.maximum(bg, np.percentile(c, 99))                              # the paper is never darker than its lightest part
d = cv2.GaussianBlur(bg - c, (0, 0), SIGMA)[m:-m, m:-m]
if UP > 1: d = cv2.resize(d, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
h, w = (y1 - y0), (x1 - x0)
def cpath(bw, turd, eps):
    # fast outlines for many small shapes: contours (with holes) simplified to polygons; for dots of a few pixels a polygon is enough
    cs, hier = cv2.findContours(bw.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    parts = []; n = 0
    for c in cs:
        if cv2.contourArea(c) < turd and len(c) < 6: continue
        p = cv2.approxPolyDP(c, eps, True).reshape(-1, 2) if len(c) > 4 else c.reshape(-1, 2)
        if len(p) < 3: p = c.reshape(-1, 2)
        o = 'M%d %d' % tuple(p[0]); cur = p[0]
        for q in p[1:]:
            dx, dy = int(q[0] - cur[0]), int(q[1] - cur[1]); o += 'l%d%s%d' % (dx, '' if dy < 0 else ' ', dy); cur = q
        parts.append(o + 'z'); n += 1
    return ''.join(parts), n
def path(bw, turd):
    plist = potrace.Bitmap(~bw).trace(turdsize=turd, alphamax=1.0, opticurve=True, opttolerance=OPT)
    parts = []; R = lambda v: int(round(v))
    for curve in plist:
        s = curve.start_point; cur = [R(s.x), R(s.y)]; parts.append('M%d %d' % tuple(cur))
        def rel(*pts):
            o = ''
            for i in range(0, len(pts), 2):
                for v in (pts[i] - cur[0], pts[i + 1] - cur[1]): o += (str(v) if v < 0 or not o else ' ' + str(v))
            return o
        for seg in curve.segments:
            e = [R(seg.end_point.x), R(seg.end_point.y)]
            if seg.is_corner:
                cc = [R(seg.c.x), R(seg.c.y)]; parts.append('l' + rel(*cc)); cur = cc; parts.append('l' + rel(*e))
            else: parts.append('c' + rel(R(seg.c1.x), R(seg.c1.y), R(seg.c2.x), R(seg.c2.y), *e))
            cur = e
        parts.append('z')
    return ''.join(parts), len(plist)
layers = []
if mode == 'dots':
    p, n = path(d > DELTA, TURD * UP * UP); layers.append(('#1a1a1a', p)); print('shapes', n)
elif mode == 'adots':
    # a dot or line is ink where it is darker than its surroundings by LOCAL, or darker than the paper by DARK (solid lines)
    loc = cv2.GaussianBlur(d, (0, 0), float(opt.get('lsig', 3)) * UP)
    bw = ((d > loc + float(opt.get('local', 4))) & (d > DELTA)) | (d > float(opt.get('dark', 70)))
    p, n = cpath(bw, TURD * UP * UP, float(opt.get('eps', 0.7))) if opt.get('fast', '1') == '1' else path(bw, TURD * UP * UP)
    layers.append((opt.get('ink', '#1a1a1a'), p)); print('shapes', n)
else:
    # each level: regions darker than the level, after a wider blur, filled with the mean grey of the ink at that level
    t = cv2.GaussianBlur(d, (0, 0), float(opt.get('tblur', 3)) * UP)
    for i, L in enumerate(LEVELS):
        p, n = path(t > L, 40 * UP * UP)
        top = LEVELS[i + 1] if i + 1 < len(LEVELS) else L + 40
        g = int(round(242 - (L + top) / 2 * 1.4)); g = max(0, min(255, g))
        layers.append(('#%02x%02x%02x' % (g, g, g), p)); print('level', L, 'grey', g, 'shapes', n)
svg = '<svg xmlns="http://www.w3.org/2000/svg" width="%gpt" height="%gpt" viewBox="0 0 %d %d"><title>%s</title>' % (w * 0.12, h * 0.12, w * UP, h * UP, name)
svg += ''.join('<path fill="%s" fill-rule="evenodd" d="%s"/>' % (col, p) for col, p in layers) + '</svg>\n'
open('/home/claude/plate/out/%s.svg' % name, 'w').write(svg); print(name, 'bytes', len(svg))
