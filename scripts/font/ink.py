"""Page images as 'darkness' (0 = paper, 1 = full ink), and line geometry helpers."""
import json, functools, numpy as np, cv2
from PIL import Image
IMG = '/home/claude/font/img/p%02d.jpg'
HI = {6, 8, 10, 15, 23, 47, 54}                       # PDF pages scanned at 600 dpi (the others: 300 dpi)
LAYERS = '/home/claude/fig/v3_b7.json'
@functools.lru_cache(maxsize=1)
def layers(): return json.load(open(LAYERS))
def scale(pno): return 2 if pno in HI else 1
def _dark(pno):
    """Darkness of a page: (paper - grey) / (paper - ink), paper level estimated locally, ink level from the darkest percentile."""
    g = np.asarray(Image.open(IMG % pno).convert('L')).astype(np.float32); s = scale(pno)
    small = cv2.resize(g, (g.shape[1] // (8 * s), g.shape[0] // (8 * s)), interpolation=cv2.INTER_AREA)
    k = 15; bg = cv2.dilate(small, np.ones((k, k), np.uint8)); bg = cv2.GaussianBlur(bg, (0, 0), 6)       # paper level: local maximum, smoothed
    bg = cv2.resize(bg, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_LINEAR)
    d = bg - g; ink = np.percentile(d[::4, ::4], 99.7)                                               # contrast of solid ink
    return np.clip(d / ink, -0.2, 1.3).astype(np.float32)
@functools.lru_cache(maxsize=80)
def dark(pno):
    """Darkness of a page (float16, memory-mapped from disk; computed once). Crops must be converted to float32 for OpenCV."""
    import os
    f = '/home/claude/font/dark/p%02d.npy' % pno
    if not os.path.exists(f): np.save(f, _dark(pno).astype(np.float16))
    return np.load(f, mmap_mode='r')
def base_at(l, x): return l['base'] + l['slope'] * (x - l['xr'])
def line_profile(pno, l, pad=1.2):
    """Row profile of darkness along a line (rows relative to the baseline, deskewed), over the extent of its words."""
    D = dark(pno); s = scale(pno); h = int((l['asc'] + l['desc']) * pad) + 8 * s
    x0, x1 = int(l['words'][0]['x0']), int(l['words'][-1]['x1']); xs = np.arange(x0, x1)
    yb = base_at(l, xs); rows = np.arange(-h, h // 2 + 1); prof = np.zeros(len(rows), np.float64)
    for i, r in enumerate(rows):
        yy = np.clip(np.round(yb + r).astype(int), 0, D.shape[0] - 1); prof[i] = np.asarray(D[yy, xs], np.float32).clip(0, 1).sum()
    return rows, prof / max(1, len(xs))
def xheight(pno, l):
    """x-height and baseline correction of a line from its row profile: the band of dense rows."""
    rows, p = line_profile(pno, l); s = scale(pno); p = np.convolve(p, np.ones(s) / s, mode='same')
    i0 = int(np.argmin(np.abs(rows - 0))); top = p[max(0, i0 - int(30 * s)):i0].max()
    if top <= 0: return None
    lvl = 0.5 * top
    # lower edge (baseline): first row below the band where the profile falls under half; upper edge likewise
    core = np.nonzero(p >= lvl)[0]; core = core[(rows[core] > -40 * s) & (rows[core] < 8 * s)]
    if len(core) < 3: return None
    # the longest run of consecutive rows above the level
    runs = np.split(core, np.nonzero(np.diff(core) > 1)[0] + 1); run = max(runs, key=len); a, b = run[0], run[-1]
    f = lambda i, j: rows[i] + (lvl - p[i]) / (p[j] - p[i]) * (rows[j] - rows[i]) if p[j] != p[i] else rows[i]
    ytop = f(a - 1, a) if a > 0 else rows[a]; ybot = f(b + 1, b) if b + 1 < len(p) else rows[b]
    return dict(x=(ybot - ytop) / s, top=ytop / s, bot=ybot / s, n=len(l['words']))
