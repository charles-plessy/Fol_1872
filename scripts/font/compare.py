"""Compare the font with the print: lines of a page are set again with the font (first sort of each word at its measured place,
the following ones by the font's own advances) and shown with the scan."""
import sys, pickle, collections, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
sys.path.insert(0, '/home/claude/font'); import ink, outline, fontbuild
D = '/home/claude/font/'; U = outline.U600; Z = 4                     # rendering grid: Z px per 600-dpi px
class Setter:
    def __init__(self, otf):
        self.tt = TTFont(otf); self.adv = {n: a for n, (a, l) in self.tt['hmtx'].metrics.items()}; self.upm = self.tt['head'].unitsPerEm
        self.px = 1000 / U * Z; self.font = ImageFont.truetype(otf, size=self.px); self.cmap = self.tt.getBestCmap(); self.gs = self.tt.getGlyphSet()
    def char(self, key):
        """A string that PIL renders as the glyph of this key (single glyph)."""
        cps = fontbuild.codepoints(key); return chr(cps[0]) if cps else None
    def word_image(self, keys, pad=40):
        """Render a sequence of sorts with the font's advances. Returns (image as float ink 0..1 on the Z grid, x of the origin of the first sort, y of the baseline, list of origins)."""
        x = 0.0; xs = []
        for k in keys: xs.append(x); x += self.adv[fontbuild.gname(k)] * self.px / self.upm
        W = int(x + 2 * pad + self.px); H = int(self.px * 1.6); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); yb = int(self.px * 1.05)
        for k, xo in zip(keys, xs):
            c = self.char(k)
            if c: d.text((pad + xo, yb), c, font=self.font, fill=255, anchor='ls', features=['-liga'] if False else None)
        return np.asarray(im, np.float32) / 255.0, pad, yb, xs, x
def set_line(S, shape, s, words, glyph_info):
    """words: list of lists of placed glyphs (align results, with 'key', 'x', 'base'). Returns an ink image on the 600-dpi grid of the page region."""
    H, W = shape; acc = np.zeros((H * Z, W * Z), np.float32); m = 2.0 / s
    for w in words:
        keys = [g['key'] for g in w]; im, pad, yb, xs, tot = S.word_image(keys); g0 = w[0]; gi = glyph_info[g0['key']]
        # origin of the first sort on the Z grid of the region: reference column (ink-left of the template) minus the shift of the outline
        ox = (g0['x'] * m) * Z - gi['dx'] / U * Z + gi.get('xo', 0.0); oy = (g0['base'] * m - gi.get('boff', 0.0)) * Z - gi['dy'] / U * Z
        x0 = int(round(ox - pad)); y0 = int(round(oy - yb)); h, wd = im.shape
        ax0, ay0 = max(0, x0), max(0, y0); ax1, ay1 = min(acc.shape[1], x0 + wd), min(acc.shape[0], y0 + h)
        if ax1 > ax0 and ay1 > ay0: acc[ay0:ay1, ax0:ax1] = np.maximum(acc[ay0:ay1, ax0:ax1], im[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0])
    return acc
def region(pno, li0, li1, res_by_line, S, info, T, off, sigma=1.75, xpad=20):
    P = {p['pno']: p for p in ink.layers()}[pno]; s = ink.scale(pno); Dk = ink.dark(pno); ls = P['lines'][li0:li1]
    x0 = int(min(l['words'][0]['x0'] for l in ls)) - xpad; x1 = int(max(l['words'][-1]['x1'] for l in ls)) + xpad
    y0 = int(min(l['base'] for l in ls) - 40 * s); y1 = int(max(l['base'] for l in ls) + 22 * s)
    scan = np.asarray(Dk[y0:y1, x0:x1], np.float32)
    if s == 1: scan = cv2.resize(scan, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    words = []
    for li in range(li0, li1):
        by = collections.defaultdict(list)
        for g in res_by_line.get((pno, li), []): by[g['wi']].append(dict(g, x=g['x'] - x0, base=g['base'] - y0 - off.get(g['key'], 0.0) * s / 2))
        words += [sorted(v, key=lambda g: g['k']) for v in by.values()]
    acc = set_line(S, scan.shape, s, words, info); sharp = cv2.resize(acc, (scan.shape[1], scan.shape[0]), interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(acc, (0, 0), sigma * Z); blur = cv2.resize(blur, (scan.shape[1], scan.shape[0]), interpolation=cv2.INTER_AREA)
    return scan / 0.70, sharp, blur
def panel(scan, sharp, blur, path, zoom=1):
    g = lambda a: (255 - np.clip(a, 0, 1) * 255).astype(np.uint8)
    ov = np.dstack([g(blur), g(scan), g(scan)])                      # font in red channel absent -> cyan where only the font has ink, red where only the scan
    rows = [np.dstack([g(scan)] * 3), np.dstack([g(blur)] * 3), ov, np.dstack([g(sharp)] * 3)]
    im = Image.fromarray(np.vstack(rows))
    if zoom != 1: im = im.resize((int(im.width * zoom), int(im.height * zoom)), Image.LANCZOS)
    im.save(path); return im.size
if __name__ == '__main__':
    otf = sys.argv[1]; info = pickle.load(open(sys.argv[2], 'rb')); pno, li0, li1 = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    res = pickle.load(open(D + 'align1.pkl', 'rb')); by = collections.defaultdict(list)
    for g in res:
        if g['ok'] and g['key'] in info: by[(g['pno'], g['li'])].append(g)
    T = pickle.load(open(D + 'T1.pkl', 'rb')); off = pickle.load(open(D + 'baseline1.pkl', 'rb'))['off']
    S = Setter(otf); scan, sharp, blur = region(pno, li0, li1, by, S, info, T, off); print(panel(scan, sharp, blur, sys.argv[6]))
    d = np.abs(np.clip(scan, 0, 1) - blur); print('mean absolute difference', round(float(d.mean()), 4), '| relative to mean ink', round(float(d.mean() / np.clip(scan, 0, 1).mean()), 3))
