"""Outlines: half-level contour of the sharpened average of a sort, traced into Bézier curves (potrace), in font units."""
import sys, numpy as np, cv2, potrace
sys.path.insert(0, '/home/claude/font'); import shape, proto
UPM = 1000
EM_MM = 12 * 0.37597                 # the main size is taken as 12 Didot points
FINE_PER_MM = 2400 / 25.4            # fine grid: 2400 dpi-equivalent
UP = 2                               # the shape is computed on a grid twice finer
K = UPM / (EM_MM * FINE_PER_MM * UP) # font units per pixel of that grid
U600 = UPM / (EM_MM * 600 / 25.4)    # font units per 600-dpi pixel
def trace(ink, turd=60, alphamax=1.0, opttol=0.4):
    """ink: bool array (True = ink). Returns a list of contours; a contour is a list of ('line', p) / ('curve', c1, c2, p) with a start point; pixel coordinates, y down."""
    bm = potrace.Bitmap(~ink); pl = bm.trace(turdsize=turd, turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY, alphamax=alphamax, opticurve=True, opttolerance=opttol); out = []
    for c in pl:
        segs = []; start = (c.start_point.x, c.start_point.y)
        for s in c.segments:
            if s.is_corner: segs.append(('line', (s.c.x, s.c.y))); segs.append(('line', (s.end_point.x, s.end_point.y)))
            else: segs.append(('curve', (s.c1.x, s.c1.y), (s.c2.x, s.c2.y), (s.end_point.x, s.end_point.y)))
        out.append((start, segs))
    return out
def clean(ink, box=None, amin=80):
    """Drop what touches the border of the canvas (parts of neighbouring letters), specks, and pieces outside the box of the sort (x0, y0, x1, y1 in pixels of the ink image)."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8); H, W = ink.shape; out = ink.copy()
    for i in range(1, n):
        x, y, w, h, a = st[i]; drop = x <= 1 or y <= 1 or x + w >= W - 1 or y + h >= H - 1 or a < amin
        if box is not None and not drop: drop = x + w <= box[0] or x >= box[2] or y + h <= box[1] or y >= box[3]
        if drop: out[lab == i] = False
    return out
def trace_units(ink, base_row, x_ref):
    """Trace a clean ink image (grid UP times the fine grid) into contours in font units; base_row and x_ref in fine px."""
    cs = trace(ink); out = []
    f = lambda q: ((q[0] - x_ref * UP) * K, (base_row * UP - q[1]) * K)
    for start, segs in cs: out.append((f(start), [(t[0],) + tuple(f(q) for q in t[1:]) for t in segs]))
    return out
def line_kernel(angle_deg, length):
    k = np.zeros((length, length), np.uint8); c = (length - 1) / 2.0; a = np.deg2rad(angle_deg); dx, dy = np.cos(a) * c, -np.sin(a) * c
    cv2.line(k, (int(round(c - dx)), int(round(c - dy))), (int(round(c + dx)), int(round(c + dy))), 1, 1); return k
def glyph(p, base_row, x_ref, post=1.2, level=0.5, box=None, n=1000, thin=True, sigma=shape.SIGMA, bridge=None):
    """p: prototype (fine grid). base_row, x_ref: baseline row and reference column (fine px) that become y = 0 and x = 0.
    Returns contours in font units (y up) and the ink image."""
    ink = clean(shape.ink_mask(p, n=n, up=UP, post=post, level=level, thin=thin, sigma=sigma), None if box is None else [v * UP for v in box])
    if bridge:                                                                    # close small gaps in a hairline along its direction (angle in degrees, length in 600-dpi px)
        ink = cv2.morphologyEx(ink.astype(np.uint8), cv2.MORPH_CLOSE, line_kernel(bridge[0], int(bridge[1] * 4 * UP))).astype(bool)
    if n < 12:                                                                    # few instances: take the bumps of single impressions off the edge
        k = 15 if n < 6 else 11; ink = clean(cv2.medianBlur(ink.astype(np.uint8) * 255, k) > 127)
    out = trace_units(ink, base_row, x_ref)
    if not out: return None
    return dict(contours=out, ink=ink)
def draw(contours, pen, dx=0.0, dy=0.0, rnd=True):
    r = (lambda v: (int(round(v[0] + dx)), int(round(v[1] + dy)))) if rnd else (lambda v: (v[0] + dx, v[1] + dy))
    for start, segs in contours:
        pen.moveTo(r(start))
        for t in segs:
            if t[0] == 'line': pen.lineTo(r(t[1]))
            else: pen.curveTo(r(t[1]), r(t[2]), r(t[3]))
        pen.closePath()
