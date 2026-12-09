"""Pictures for checking: outlines over the averaged pictures; lines of the scan next to the same text set in the font."""
import sys, pickle, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/font'); import outline, proto, ink
D = '/home/claude/font/'; LAB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
def flatten(c, n=8):
    start, segs = c; pts = [start]; p0 = start
    for t in segs:
        if t[0] == 'line': pts.append(t[1])
        else:
            c1, c2, p3 = t[1:]
            for u in np.linspace(0, 1, n + 1)[1:]:
                a = (1 - u) ** 3; b = 3 * (1 - u) ** 2 * u; cc = 3 * (1 - u) * u ** 2; d = u ** 3; pts.append((a * p0[0] + b * c1[0] + cc * c2[0] + d * p3[0], a * p0[1] + b * c1[1] + cc * c2[1] + d * p3[1]))
        p0 = t[-1]
    return pts
def overlay(p, g, T, k, off, zoom=1.0, show_pts=False):
    """Averaged picture of a sort (fine grid) with its outline drawn on it. g: glyph in font units before the gauges (as in G1.pkl)."""
    d = p['all']; t = T.get(k, dict(base=0, padl=0)) if T else dict(base=0, padl=0); br = g.get('br', (proto.MARG + t['base'] - off.get(k, 0.0)) * proto.U6); xr = g.get('xr', (proto.MARG + t['padl']) * proto.U6); Kf = outline.K * outline.UP      # font units per fine px
    im = Image.fromarray((255 - np.clip(d / 0.75, 0, 1) * 255).astype(np.uint8)).convert('RGB')
    if zoom != 1: im = im.resize((int(im.width * zoom), int(im.height * zoom)), Image.BICUBIC)
    dr = ImageDraw.Draw(im)
    for c in g['contours']:
        pts = [((x / Kf + xr) * zoom, (br - y / Kf) * zoom) for x, y in flatten(c)]; dr.line(pts + pts[:1], fill=(220, 0, 0), width=1)
        if show_pts:
            for q in [c[0]] + [s[-1] for s in c[1]]: x, y = (q[0] / Kf + xr) * zoom, (br - q[1] / Kf) * zoom; dr.ellipse([x - 2, y - 2, x + 2, y + 2], outline=(0, 0, 220))
    dr.line([0, br * zoom, im.width, br * zoom], fill=(0, 140, 0)); return im
def sheet(P, G, T, off, keys, path, cols=8, zoom=1.0, cell=None):
    ims = [(k, overlay(P[k], G[k], T, k, off, zoom)) for k in keys if k in G and k in P]
    if not ims: return None
    cw = cell[0] if cell else max(i.width for _, i in ims) + 8; ch = (cell[1] if cell else max(i.height for _, i in ims)) + 26; rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (cols * cw, rows * ch), 'white'); d = ImageDraw.Draw(sh)
    for i, (k, im) in enumerate(ims):
        x, y = (i % cols) * cw, (i // cols) * ch; sh.paste(im, (x + 4, y + 22)); d.text((x + 6, y + 2), f"{k}  n={P[k]['n']}", fill=(0, 0, 0), font=LAB)
    sh.save(path); return sh.size
if __name__ == '__main__':
    P = pickle.load(open(D + 'P1.pkl', 'rb')); G = pickle.load(open(D + 'G1.pkl', 'rb')); T = pickle.load(open(D + 'T1.pkl', 'rb')); off = pickle.load(open(D + 'baseline1.pkl', 'rb'))['off']
    print(sheet(P, G, T, off, list('abcdefghijklmnopqrstuvwxyz'), D + 'ov_lower.png', cols=7))
    print(sheet(P, G, T, off, [k for k in 'ABCDEFGHIJKLMNOPQSTUVX' if k in G], D + 'ov_caps.png', cols=6))
    print(sheet(P, G, T, off, [k for k in list('0123456789.,-’()—*°º') + ['é', 'è', 'ê', 'à', 'â', 'î', 'ô', 'ù', 'û', 'ç', 'œ', 'fi', 'fl', 'ff', 'ffi', '‐'] if k in G], D + 'ov_misc.png', cols=8))
def draw_glyph(d, cs, ox, oy, scale, fill=0):
    """Fill contours (font units, y up) on a PIL drawing: outer contours black, holes white (nesting depth 1)."""
    import glyphs as _g
    polys = [([(ox + x * scale, oy - y * scale) for x, y in flatten(c, 10)], _g.area(c)) for c in cs]
    for pts, a in polys:
        if a > 0: d.polygon(pts, fill=fill)
    for pts, a in polys:
        if a <= 0: d.polygon(pts, fill=255)
def font_sheet(R, keys, path, cols=13, scale=0.22, cell=(230, 290), label=True):
    keys = [k for k in keys if k in R]; rows = (len(keys) + cols - 1) // cols; cw, ch = cell; sh = Image.new('L', (cols * cw, rows * ch), 255); d = ImageDraw.Draw(sh)
    for i, k in enumerate(keys):
        x, y = (i % cols) * cw, (i // cols) * ch; g = R[k]; by = y + 30 + 190; ox = x + (cw - g['adv'] * scale) / 2
        d.line([x + 4, by, x + cw - 4, by], fill=200); d.line([ox, y + 30, ox, y + ch - 8], fill=215); d.line([ox + g['adv'] * scale, y + 30, ox + g['adv'] * scale, y + ch - 8], fill=215)
        draw_glyph(d, g['contours'], ox, by, scale)
        if label: d.text((x + 4, y + 4), f"{k} {g['src'][:2]}{g['n']}", fill=0, font=LAB)
    sh.save(path); return sh.size
