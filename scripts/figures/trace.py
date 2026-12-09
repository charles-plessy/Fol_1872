"""Figures 1 and 2 of Fol 1872 (p. 450) as vector outlines, from the 600-dpi scan.
1. The box of each figure is the box of the grey image used so far (boxes.json, from reg.py), so the SVG takes its place unchanged.
2. Background (paper, show-through of the other side) = closing then wide blur; darkness = background - grey value.
   Ink = pixels darker than FRAC of the darkest value within WIN pixels, where that value exceeds DELTA (see below).
3. The grey image is enlarged twice before the threshold, so that the outline follows the grey edge of the strokes and not the pixel grid.
4. Outlines: potrace algorithm (potracer, GPL; its Bitmap takes white = True, hence ~bw), specks below TURD pixels dropped. Written as one SVG path.
Usage: trace.py [DELTA] [TURD] [OPTTOL] [SIGMA] [FRAC] [name ...]   (defaults 25 12 0.4 1.0 0.5; used: 28 8 0.8 0.8 0.5)"""
import os, re, sys, json, numpy as np, cv2, potrace
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
DELTA = float(sys.argv[1]) if len(sys.argv) > 1 else 25
TURD = int(sys.argv[2]) if len(sys.argv) > 2 else 12
OPT = float(sys.argv[3]) if len(sys.argv) > 3 else 0.4
UP = 2
WIN = 4; FRAC = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
SIGMA = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
boxes = json.load(open('/home/claude/svg/boxes.json'))
def f(v): return ('%.1f' % v).rstrip('0').rstrip('.')
# stains of the paper that pass the threshold, removed by hand: rectangles (x0, y0, x1, y1) in scan pixels inside the box of the figure
ERASE = {'p06_f2': [(1015, 205, 1075, 255)], 'p23_f1': [(700, 685, 755, 735)]}
import importlib.util as _iu; _sp = _iu.spec_from_file_location('mono_draw', '/home/claude/svg/mono_draw.py'); MD = _iu.module_from_spec(_sp); _sp.loader.exec_module(MD)
CANON_M = json.load(open('/home/claude/svg/mono_canon.json'))
FIGNO = {'p06_f0': 1, 'p06_f1': 2, 'p06_f2': 3, 'p08_f0': 4, 'p10_f0': 5, 'p15_f0': 6, 'p23_f0': 7, 'p23_f1': 8, 'p24_f0': 9, 'p47_f0': 10}
OUT = {'p06_f0': 'Fol_1872_fig1', 'p06_f1': 'Fol_1872_fig2', 'p06_f2': 'Fol_1872_fig3', 'p08_f0': 'Fol_1872_fig4', 'p10_f0': 'Fol_1872_fig5', 'p15_f0': 'Fol_1872_fig6', 'p47_f0': 'Fol_1872_fig10', 'p23_f0': 'Fol_1872_fig7', 'p23_f1': 'Fol_1872_fig8', 'p24_f0': 'Fol_1872_fig9',
       'p01_f0': 'Fol_1872_ornament_title', 'p55_f0': 'Fol_1872_ornament_end', 'p53_f0': 'Fol_1872_swelled_rule',
       'p48_f1': 'Fol_1872_brace_family', 'p48_f0': 'Fol_1872_brace_tribe1', 'p48_f2': 'Fol_1872_brace_tribe2'}
SCAN0 = '/mnt/user-data/uploads/20220907-0006.tif'; scans = {}
# settings for one figure that differ from the command line (DELTA, SIGMA, FRAC): figures 6 and 10 are drawn with finer lines (dense hatching would merge)
PER = {'p15_f0': (28, 0.5, 0.6), 'p47_f0': (28, 0.5, 0.6), 'p24_f0': (28, 1.2, 0.5)}
# ornaments, rule and braces: from the 300-dpi pages of Fol_1872_FR_OCR.pdf (no TIFF), smoothed like figure 9
for _n in ('p01_f0', 'p55_f0', 'p53_f0', 'p48_f0', 'p48_f1', 'p48_f2'): PER[_n] = (35, 0.8, 0.6)   # thinner: the 300-dpi source blurs the strokes
# coordinates in units of 1/(1200/Q) inch: Q = 2 for figure 9, whose source is a 300-dpi JPEG, so that its vector form stays small
QUANT = {'p24_f0': 2, 'p01_f0': 2, 'p55_f0': 2, 'p53_f0': 2, 'p48_f0': 2, 'p48_f1': 2, 'p48_f2': 2}
DEF = (DELTA, SIGMA, FRAC)
ERASED = os.environ.get('ERASED') == '1'; OUTDIR = os.environ.get('OUTDIR')   # ERASED=1 OUTDIR=/home/claude/svg/erased/: trace the scans without letters
for name in (sys.argv[6:] or list(OUT)):
    DELTA, SIGMA, FRAC = PER.get(name, DEF)
    out = OUT[name]; b = boxes[name]; m = 60; sp = b.get('scan', SCAN0)
    if ERASED:      # the scan with its engraved reference letters erased (/home/claude/letters/erase.py), when there is one
        _e = '/home/claude/letters/nolet/p%d.tif' % int(re.search(r'-(\d{4})\.tif$', sp).group(1)) if re.search(r'-(\d{4})\.tif$', sp) else ''
        if os.path.exists(_e): sp = _e
    if sp not in scans: scans[sp] = np.array(Image.open(sp).convert('L'))
    big = scans[sp]
    c = big[b['y'] - m:b['y'] + b['h'] + m, b['x'] - m:b['x'] + b['w'] + m].astype(np.float32)
    bg = cv2.morphologyEx(c, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))); bg = cv2.GaussianBlur(bg, (0, 0), 25)
    d = cv2.GaussianBlur(bg - c, (0, 0), SIGMA)[m:-m, m:-m]      # darkness below the background, scan noise smoothed
    d = cv2.resize(d, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    # a stroke is taken at half of its own darkness, so that dark and faint lines keep their width: local peak of the darkness
    # (maximum within WIN scan pixels), ink = darker than FRAC of that peak, where the peak itself exceeds DELTA
    k_ = 2 * WIN * UP + 1; peak = cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_, k_)))
    bw = (d > FRAC * peak) & (peak > DELTA) & (d > 0.6 * DELTA)
    for x0, y0, x1, y1 in ERASE.get(name, []): bw[y0 * UP:y1 * UP, x0 * UP:x1 * UP] = False
    # HF monogram of the draughtsman: one form for all figures (mono_canon.py), placed and sized on each scan; the traced ink near it is
    # removed and the form drawn as pen strokes (mono_draw.py).
    mc = CANON_M.get(str(FIGNO.get(name)))
    mono = None
    if mc:
        mono, msegs = MD.outlines(mc)
        mask = np.zeros(bw.shape, np.uint8)
        for P_, Q_, wmax in msegs: cv2.line(mask, (int(P_[0] * UP), int(P_[1] * UP)), (int(Q_[0] * UP), int(Q_[1] * UP)), 1, int((wmax + 9) * UP))
        bw[mask > 0] = False
        near = cv2.dilate(mask, np.ones((24 * UP, 24 * UP), np.uint8))
        nl, lab_, st_, _ = cv2.connectedComponentsWithStats(bw.astype(np.uint8), connectivity=8)
        for i in range(1, nl):                       # specks left around the monogram
            x_, y_, w_, h_, a_ = st_[i]
            if a_ < 160 * UP * UP and near[y_:y_ + h_, x_:x_ + w_].all(): bw[lab_ == i] = False
    np.save('/home/claude/svg/%s_bw.npy' % out, bw)
    plist = potrace.Bitmap(~bw).trace(turdsize=TURD * UP * UP, alphamax=1.0, opticurve=True, opttolerance=OPT)
    # coordinates: whole numbers in units of 1/UP scan pixel (1/1200 inch), relative to the last point: shorter files
    Q = QUANT.get(name, 1); parts = []; R = lambda v: int(round(v / Q))
    def rel(*pts):
        o = ''
        for i in range(0, len(pts), 2):
            for v in (pts[i] - cur[0], pts[i + 1] - cur[1]): o += (str(v) if v < 0 or not o else ' ' + str(v))
        return o
    for curve in plist:
        s = curve.start_point; cur = (R(s.x), R(s.y)); parts.append('M%d %d' % cur)
        for seg in curve.segments:
            e = (R(seg.end_point.x), R(seg.end_point.y))
            if seg.is_corner:
                c = (R(seg.c.x), R(seg.c.y)); parts.append('l' + rel(*c)); cur = c; parts.append('l' + rel(*e))
            else: parts.append('c' + rel(R(seg.c1.x), R(seg.c1.y), R(seg.c2.x), R(seg.c2.y), *e))
            cur = e
        parts.append('z')
    w, h = b['w'], b['h']
    extra = ''
    if mono:
        k = UP / Q; extra = '<path fill="#1a1a1a" fill-rule="nonzero" d="%s"/>' % MD.path_d([p * k for p in mono], f)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%spt" height="%spt" viewBox="0 0 %d %d">'
           '<title>%s</title><path fill="#1a1a1a" fill-rule="evenodd" d="%s"/>%s</svg>\n') % (f(w * 0.12), f(h * 0.12), w * UP // Q, h * UP // Q, out.replace('_', ' '), ''.join(parts), extra)
    open((OUTDIR or '/home/claude/svg/') + '%s.svg' % out, 'w').write(svg)
    print(out, 'curves', len(plist), 'svg bytes', len(svg))
