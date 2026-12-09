"""One form of the HF monogram, placed on each figure.
The form: three parallel stems (the middle one longest, with a foot to the left), a crossbar joining the outer stems, and a top bar
crossing the top of the middle stem and ending in a hook. Coordinates in units of the height of the middle stem, upright.
For each figure an affine map (position, size, slant, width) is fitted by least squares to points read on the scan (ends of the
three stems, middle of the crossbar, right end of the top bar, end of the hook), so that the form keeps the size, slant and
proportions of each monogram while its strokes are straight, parallel and joined.
Writes mono_canon.json: per figure, the strokes as lines (figure-box pixels at 600 dpi) and the line width."""
import json, numpy as np
CANON = {                       # name: (x0, y0, x1, y1)
 'A': (0.08, 0.80, 0.08, 0.09), 'B': (0.30, 1.00, 0.30, 0.00), 'C': (0.52, 0.82, 0.52, 0.16),
 'X': (0.08, 0.46, 0.52, 0.46), 'T': (0.10, 0.00, 0.78, 0.00), 'K': (0.78, 0.00, 0.69, 0.21), 'F': (0.17, 1.00, 0.30, 1.00)}
WIDTH = 0.040                   # line width / height of the middle stem: about the pen line of the print
ST = json.load(open('/home/claude/svg/mono_strokes.json'))
# which hand-read stroke is which: index of A, B, C, crossbar, top bar (with hook as its last point), hook end
IDX = {n: dict(A=0, B=1, C=2, X=3, T=4) for n in ST}
MAN = {'4': dict(A=[[1000, 1757], [1006, 1690]], B=[[1017, 1771], [1029, 1678]], C=[[1031, 1753], [1043, 1692]], X=[[1004, 1720], [1037, 1717]], T=[[1013, 1678], [1070, 1675], [1068, 1686]]),
       '6': dict(A=[[546, 307], [549, 268]], B=[[556, 322], [563, 253]], C=[[571, 311], [577, 268]], X=[[546, 286], [575, 288]], T=[[553, 252], [588, 252], [597, 262]])}
out = {}
for n in ST:
    s = MAN.get(n) or {k: ST[n][i] for k, i in IDX[n].items()}
    def ends(p):                                   # bottom, top
        p = sorted([p[0], p[-1]], key=lambda q: -q[1]); return p
    P, Q = [], []
    for k in 'ABC':
        bot, top = ends(s[k]); c = CANON[k]
        P += [(c[0], c[1]), (c[2], c[3])]; Q += [bot, top]
    X = np.array(s['X']); P.append((0.30, 0.46)); Q.append(X.mean(0).tolist())
    T = s['T']; P += [(0.78, 0.0), (0.69, 0.21)]; Q += [T[-2], T[-1]]
    P = np.array(P, float); Q = np.array(Q, float)
    Ah = np.hstack([P, np.ones((len(P), 1))]); M, *_ = np.linalg.lstsq(Ah, Q, rcond=None)      # 3x2
    res = np.sqrt(((Ah @ M - Q) ** 2).sum(1))
    tf = lambda x, y: (np.array([x, y, 1.0]) @ M).tolist()
    lines = {k: [tf(c[0], c[1]), tf(c[2], c[3])] for k, c in CANON.items()}
    H = np.hypot(*np.subtract(*lines['B']))
    out[n] = dict(lines=lines, width=round(WIDTH * H, 2), height=round(H, 1), fit_rms=round(float(np.sqrt((res ** 2).mean())), 2))
    print(n, 'height %.1f px, width %.2f px, residual rms %.2f px, max %.2f' % (H, WIDTH * H, out[n]['fit_rms'], res.max()))
json.dump(out, open('/home/claude/svg/mono_canon.json', 'w'), indent=1)
# --- refinement on the scan: the six parameters of each map are adjusted so that the drawn form covers the ink best
# (correlation of the form, drawn with its line width and blurred like the scan, with the darkness of the scan around it)
import cv2
from scipy.optimize import minimize
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
b = json.load(open('/home/claude/svg/boxes.json')); MONO = json.load(open('/home/claude/svg/monograms.json'))
def canon(e):                   # the form with the top bar lengthened by e (the one proportion that differs much between figures)
    c = dict(CANON); c['T'] = (0.10, 0.0, 0.78 + e, 0.0); c['K'] = (0.78 + e, 0.0, 0.69 + e, 0.21); return c
def form_img(M, shape, ox, oy, w, e=0.0, k=2):
    img = np.zeros((shape[0] * k, shape[1] * k), np.float32)
    for c in canon(e).values():
        p = np.array([c[0], c[1], 1.0]) @ M; q = np.array([c[2], c[3], 1.0]) @ M
        cv2.line(img, (int((p[0] - ox) * k * 16), int((p[1] - oy) * k * 16)), (int((q[0] - ox) * k * 16), int((q[1] - oy) * k * 16)), 1.0, max(1, int(round(w * k))), cv2.LINE_AA, 4)
    return cv2.resize(img, (shape[1], shape[0]), interpolation=cv2.INTER_AREA)
for n in out:
    nm, X0, Y0, X1, Y1 = MONO[n]; v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif'); m = 30
    a = np.array(Image.open(sp).convert('L'))[v['y'] + Y0 - m:v['y'] + Y1 + m, v['x'] + X0 - m:v['x'] + X1 + m].astype(np.float32)
    bg = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), (0, 0), 12); d = np.clip(bg - a, 0, None)
    d = cv2.GaussianBlur(d, (0, 0), 1.0); ox, oy = X0 - m, Y0 - m
    # fit points again, as before, then refine
    lines = out[n]['lines']; P = []; Q = []
    for k_, c in CANON.items(): P += [(c[0], c[1]), (c[2], c[3])]; Q += lines[k_]
    M0, *_ = np.linalg.lstsq(np.hstack([np.array(P), np.ones((len(P), 1))]), np.array(Q), rcond=None)
    w = out[n]['width']
    def cost(x):
        M = x[:6].reshape(3, 2); e = float(np.clip(x[6], -0.25, 0.3)); f = cv2.GaussianBlur(form_img(M, d.shape, ox, oy, w, e), (0, 0), 1.0)
        return -float((f * d).sum() / (np.sqrt((f * f).sum()) * np.sqrt((d * d).sum()) + 1e-9))
    r = minimize(cost, np.append(M0.ravel(), 0.0), method='Powell', options=dict(xtol=0.05, ftol=1e-5, maxiter=4000))
    M = r.x[:6].reshape(3, 2); e = float(np.clip(r.x[6], -0.25, 0.3)); out[n]['topbar_extra'] = round(e, 3)
    tf = lambda x, y: (np.array([x, y, 1.0]) @ M).tolist()
    out[n]['lines'] = {k_: [tf(c[0], c[1]), tf(c[2], c[3])] for k_, c in canon(e).items()}
    H = np.hypot(*np.subtract(*out[n]['lines']['B'])); out[n]['width'] = round(WIDTH * H, 2); out[n]['height'] = round(H, 1)
    print(n, 'correlation %.3f -> %.3f, height %.1f, top bar %+.2f' % (-cost(np.append(M0.ravel(), 0.0)), -r.fun, H, e))
json.dump(out, open('/home/claude/svg/mono_canon.json', 'w'), indent=1)
