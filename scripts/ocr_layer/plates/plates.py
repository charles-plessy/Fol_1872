"""Text layer of the plates: plate number, signatures, caption, figure numbers and annotation letters."""
import sys, json, os
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/plates'); sys.path.insert(0, '/home/claude/batch')
import review
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
SC = {1: 'Wagenschieber sc.', 2: 'W. Grohmann sc.', 3: 'W. Grohmann sc.', 4: 'Wagenschieber sc.', 5: 'Wagenschieber sc.', 6: 'Wagenschieber sc.',
      7: 'W. Grohmann sc.', 8: 'W. Grohmann sc.', 9: 'W. Grohmann sc.', 10: 'W. Grohmann sc.', 11: 'W. Grohmann sc.'}
CAP = {1: ['Oikopl.', 'Cophocerca.'], 2: ['O.', 'cophoc.', '(1‐7.)', 'O.', 'spissa.', '(8', '&', '9.)'], 3: ['O.', 'spissa.', '(1‐4.)', 'O.', 'fusiformis.', '(5‐8.)'],
       4: ['O.', 'dioica.', '(1‐6.)', 'Salpa', 'confoed.', '(7)'], 5: ['Fritill.', 'furcata.', '(1', '&', '2.)', 'F.', 'megachile.', '(3', '&', '4.)'],
       6: ['F.', 'furcata.', '(1‐5.)', 'F.', 'aplostoma.', '(6)'], 7: ['Fritillaria', 'formica.'], 8: ['Fritillaria', 'urticans.'], 9: ['Fritillaria', 'urticans.'],
       10: ['Frit.', 'megach.', '(1.', '2.)', 'Oik.', 'rufesc.', '(3.)', 'Kow.', 'ten.', '(4‐6.)'], 11: ['Kowalewskaia', 'tenuis.']}

CUTS = {1: [2613], 7: [2909], 8: [2840], 9: [2861], 11: [2975], 2: [2155, 2474, 2694, 2795, 3088, 3178, 3240], 3: [2165, 2464, 2674, 2777, 3220], 4: [2186, 2498, 2718, 3013, 3369],
        5: [2220, 2536, 2618, 2666, 2776, 2871, 3320, 3408, 3460], 6: [2159, 2481, 2693, 2801, 3261],
        10: [1880, 2234, 2340, 2445, 2633, 2921, 3078, 3295, 3456]}       # places between the words of the captions, read on enlarged views

def comps_in(ink, x0, y0, x1, y1, hmin=14, hmax=140, wmax=260):
    x0, y0 = max(0, x0), max(0, y0); win = ink[y0:y1, x0:x1]; lab, n = ndimage.label(win, structure=np.ones((3, 3))); out = []
    for q, sl in enumerate(ndimage.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if hmin <= h <= hmax and w <= wmax and (lab[sl] == q).sum() >= 30: out.append([x0 + sl[1].start, y0 + sl[0].start, x0 + sl[1].stop, y0 + sl[0].stop])
    return out
def cluster_box(bs):
    return [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)] if bs else None
FI = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf', 100)
def col_runs(cols):
    runs, s = [], None
    for x in range(len(cols) + 1):
        v = x < len(cols) and cols[x]
        if v and s is None: s = x
        if not v and s is not None: runs.append((s, x)); s = None
    return runs
def split_words(runs, words):
    """Assign the ink runs of a line to its words: the cuts are put at the gaps that fit best the proportions of the text set in an italic type."""
    n, m = len(words), len(runs); X0, X1 = runs[0][0], runs[-1][1]; tot = FI.getlength(' '.join(words))
    es = [FI.getlength(' '.join(words[:i]) + (' ' if i else '')) / tot for i in range(n)]; ee = [FI.getlength(' '.join(words[:i + 1])) / tot for i in range(n)]
    f = lambda x: (x - X0) / (X1 - X0); INF = 1e9
    best = [[INF] * (m + 1) for _ in range(n + 1)]; back = [[0] * (m + 1) for _ in range(n + 1)]; best[0][0] = 0.0
    for i in range(1, n + 1):
        for b in range(i, m + 1):
            for a in range(i - 1, b):
                if best[i - 1][a] >= INF: continue
                c = best[i - 1][a] + (f(runs[a][0]) - es[i - 1]) ** 2 + (f(runs[b - 1][1]) - ee[i - 1]) ** 2 - (0.02 * f(runs[a][0] - runs[a - 1][1] + X0) if a else 0)
                if c < best[i][b]: best[i][b] = c; back[i][b] = a
    groups, b = [], m
    for i in range(n, 0, -1): a = back[i][b]; groups.append((runs[a][0], runs[b - 1][1])); b = a
    return groups[::-1]
def text_line(ink, box, words, single=False, cuts=None, soft=None):
    """A printed line in a box: baseline from the ink profile; one word for the whole text, or the words cut at the gaps."""
    x0, y0, x1, y1 = box; sub = ink[y0:y1, x0:x1]; prof = sub.sum(axis=1); ys = np.nonzero(prof > 0)[0]; top, bot = y0 + int(ys.min()), y0 + int(ys.max()) + 1
    base = y0 + int(np.nonzero(prof >= 0.3 * prof.max())[0].max()) + 1
    runs = col_runs(sub.any(axis=0) if soft is None else soft.sum(axis=0) >= 2)
    if single: groups = [(runs[0][0], runs[-1][1])]; words = [' '.join(words)]
    elif cuts:
        assert len(cuts) == len(words) - 1; groups = [None] * len(words)
        for c in cuts:                                       # slanted glyphs that overlap in x form one run: it is cut at the given place
            runs = [q for r in runs for q in (((r[0], c - x0), (c - x0, r[1])) if r[0] + 4 <= c - x0 <= r[1] - 4 else (r,))]
        for r in runs:
            i = sum(1 for c in cuts if (r[0] + r[1]) / 2 + x0 > c); groups[i] = (r[0], r[1]) if groups[i] is None else (groups[i][0], r[1])
        assert all(g is not None for g in groups), (words, cuts, groups)
    else: groups = split_words(runs, words)
    return dict(base=float(base), slope=0.0, xr=float(x0 + groups[0][0]), asc=float(base - top), desc=float(max(bot - base, 1)), furn=None, role='plate',
                words=[dict(text=t, x0=int(x0 + g0), x1=int(x0 + g1), nbsp=False, id=None, W=None, cat='plate') for t, (g0, g1) in zip(words, groups)])
def below_line(ink, xa, xb, y, depth=78, gap=45, skip=6):
    """Box of the text printed just below a frame line (its letters may touch the line): the widest group of ink columns in the band under the line."""
    xa = max(0, xa); band = ink[y + skip:y + depth, xa:xb]; runs = col_runs(band.sum(axis=0) >= 3); groups = []
    for r in runs:
        if groups and r[0] - groups[-1][1] < gap: groups[-1] = (groups[-1][0], r[1])
        else: groups.append(r)
    g = max(groups, key=lambda q: q[1] - q[0]); rows = np.nonzero(band[:, g[0]:g[1]].sum(axis=1) >= 2)[0]
    # the text ends where the rows become empty for the first time (specks further down are not part of it)
    last = rows[0]
    for r in rows:
        if r - last > 12: break
        last = r
    return [xa + g[0], y + skip + int(rows[0]) - (skip - 2 if rows[0] == 0 else 0), xa + g[1], y + skip + int(last) + 1]
def soft_ink(k, box, thr=18, pad=100):
    """Ink of a region with a low threshold (faint thin strokes), from the scan itself."""
    import cv2
    g = np.asarray(Image.open(f'/home/claude/batch/p{55 + 2 * k:02d}.jpg').convert('L')); H, W = g.shape
    x0, y0, x1, y1 = max(0, box[0] - pad), max(0, box[1] - pad), min(W, box[2] + pad), min(H, box[3] + pad); sub = g[y0:y1, x0:x1]
    bg = cv2.morphologyEx(sub, cv2.MORPH_CLOSE, np.ones((81, 81), np.uint8)).astype(np.int16); m = (bg - sub.astype(np.int16)) > thr
    lab, n = ndimage.label(m, structure=np.ones((3, 3))); sizes = ndimage.sum(m, lab, index=np.arange(1, n + 1)); m[np.isin(lab, 1 + np.where(sizes < 14)[0])] = False
    return m[box[1] - y0:box[3] - y0, box[0] - x0:box[2] - x0]

def caption_box(ink, fr, by):
    """The caption under the plate: the band of rows with most ink in the middle part of the width, then its extent in x."""
    H, W = ink.shape; ya, yb = by + 40, min(H, by + 430); prof = ink[ya:yb, fr[0] + 450:fr[2] - 450].sum(axis=1); bands = []
    for r in col_runs(prof >= 2):
        if bands and r[0] - bands[-1][1] < 15: bands[-1] = (bands[-1][0], r[1])
        else: bands.append(r)
    b = max(bands, key=lambda q: prof[q[0]:q[1]].sum()); y0, y1 = ya + b[0], ya + b[1]
    cp = ink[y0:y1, fr[0] + 100:fr[2] - 100].sum(axis=0); groups = []
    for r in col_runs(cp >= 1):
        if groups and r[0] - groups[-1][1] < 150: groups[-1] = (groups[-1][0], r[1])
        else: groups.append(r)
    g = max(groups, key=lambda q: cp[q[0]:q[1]].sum())
    return [fr[0] + 100 + g[0] - 2, y0 - 2, fr[0] + 100 + g[1] + 2, y1 + 2]

def build(k):
    pno = 55 + 2 * k; im, ink = review.page(k); H, W = ink.shape
    d_ = json.load(open(f'/home/claude/plates/pl{k:02d}_labels.json')); fr = d_['frame']; L = {l['id']: l for l in d_['labels']}
    rf = f'/home/claude/plates/read_{k:02d}.json'; rd = json.load(open(rf)) if os.path.exists(rf) else dict(ids={}, extra=[])
    lines, notes = [], []
    # texts outside the frame; the frame lines are located exactly from the long ink components near their approximate position
    def line_y(x0, x1, ya, yb, top):
        """A frame line near a corner: the row with most ink, extended to the neighbouring rows with at least half as much (the lines are slightly slanted)."""
        x0 = max(0, x0); cnt = ink[ya:yb, x0:x1].sum(axis=1); m = int(cnt.argmax()); assert cnt[m] >= 0.15 * (x1 - x0), ("frame line not found", k, x0, x1, ya, yb, int(cnt[m]))
        lo = hi = m
        while lo > 0 and cnt[lo - 1] >= 0.5 * cnt[m]: lo -= 1
        while hi < len(cnt) - 1 and cnt[hi + 1] >= 0.5 * cnt[m]: hi += 1
        return ya + (lo if top else hi + 1)
    ty = line_y(fr[2] - 500, fr[2] - 30, fr[1] - 80, fr[1] + 80, True)
    a = cluster_box([q for q in comps_in(ink, fr[2] - 520, ty - 200, min(W, fr[2] + 140), ty, hmin=28, hmax=110, wmax=160) if q[3] < ty - 4])
    lines.append(text_line(ink, a, ['Pl.', ROMAN[k] + '.'], single=True)); notes.append(('plate number', a))
    byl = line_y(fr[0] + 30, fr[0] + 500, fr[3] - 80, fr[3] + 80, False); byr = line_y(fr[2] - 500, fr[2] - 30, fr[3] - 80, fr[3] + 80, False)
    b = below_line(ink, fr[0] - 80, fr[0] + 760, byl); c = below_line(ink, fr[2] - 800, min(W, fr[2] + 140), byr)
    cap = caption_box(ink, fr, max(byl, byr))
    labs = []
    for i, t in rd['ids'].items():
        bx = list(rd.get('fix', {}).get(i, L[int(i)]['box']))
        labs.append((bx, t, f'c{i}'))
    for bx, t in rd.get('extra', []): labs.append((list(bx), t, 'x'))
    for bx, t, src in labs:
        if t.endswith('.') and t[:-1].isdigit():              # figure number: the full stop belongs to it
            win = ink[bx[3] - 16:bx[3] + 3, bx[2]:bx[2] + 30].any(axis=0); xs = np.nonzero(win)[0]
            bx[2] = bx[2] + (int(xs.max()) + 1 if len(xs) else int(0.4 * (bx[3] - bx[1])))      # a faint full stop is not in the ink mask
    labs.sort(key=lambda q: (round((q[0][1] + q[0][3]) / 2 / 250), q[0][0]))
    # pdf.js joins two consecutive words without a space when the second one starts left of the first one and the baselines differ by
    # less than half the width of the first one: such pairs are put in left-to-right order
    AD = 0.759765625 - 0.240234375
    oy = lambda bx: (bx[1] + bx[3]) / 2 + AD / 2 * (bx[3] - bx[1])
    risky = lambda a, b: abs(oy(a[0]) - oy(b[0])) <= 0.75 * (a[0][2] - a[0][0]) + 4
    for guard in range(500):
        i = next((i for i in range(len(labs) - 1) if labs[i + 1][0][2] <= labs[i][0][0] and risky(labs[i], labs[i + 1])), None)
        if i is None: break
        notes.append(('order', f'{labs[i][1]} and {labs[i + 1][1]} exchanged')); labs[i], labs[i + 1] = labs[i + 1], labs[i]
    for la, lb in zip(labs, labs[1:]):
        if lb[0][0] < la[0][2] and lb[0][2] > la[0][0] and risky(la, lb): notes.append(('stacked', f'{la[1]} above {lb[1]}: baselines {abs(oy(la[0]) - oy(lb[0])):.0f} px apart, width {la[0][2] - la[0][0]}'))
    for n, (bx, t, src) in enumerate(labs, 1):
        lines.append(dict(base=float(bx[3]), slope=0.0, xr=float(bx[0]), asc=float(bx[3] - bx[1]), desc=0.0, furn=None, role='platelabel', num=f'{ROMAN[k]}.{n}', src=src,
                          words=[dict(text=t, x0=int(bx[0]), x1=int(bx[2]), nbsp=False, id=f'{ROMAN[k]}.{n}', W=None, cat='platelabel')]))
    lines.append(text_line(ink, b, ['Herm.', 'Fol', 'del.'], single=True)); notes.append(('draughtsman', b))
    lines.append(text_line(ink, c, SC[k].split(), single=True)); notes.append(('engraver', c))
    # the caption with the faint strokes: the box is widened by up to 60 px on each side where faint ink continues the line
    wide = [cap[0] - 60, cap[1], cap[2] + 60, cap[3]]; sm = soft_ink(k, wide); rr = col_runs(sm.sum(axis=0) >= 2)
    core = [r for r in rr if r[1] > 60 and r[0] < wide[2] - wide[0] - 60]; lo, hi = core[0][0], core[-1][1]
    for r in sorted([r for r in rr if r[1] <= 60], reverse=True):
        if lo - r[1] < 40 and r[1] - r[0] >= 3 and np.ptp(np.nonzero(sm[:, r[0]:r[1]].any(axis=1))[0]) >= 20: lo = r[0]      # a parenthesis, not a speck
    for r in [r for r in rr if r[0] >= wide[2] - wide[0] - 60]:
        if r[0] - hi < 40 and r[1] - r[0] >= 3: hi = r[1]
    cap2 = [wide[0] + lo, cap[1], wide[0] + hi, cap[3]]
    lines.append(text_line(ink, cap2, CAP[k], cuts=CUTS.get(k), soft=sm[:, lo:hi])); notes.append(('caption', cap2))
    import pikepdf
    pdf_ = pikepdf.open('/mnt/user-data/uploads/Fol_1872_FR_OCR.pdf'); mb = [float(v) for v in pdf_.pages[pno - 1].MediaBox]
    return dict(pno=pno, printed=None, plate=k, mb=mb, PTx=mb[2] / W, PTy=mb[3] / H, lines=lines), notes

def sheet(k, layer, cols=9, t=150):
    im, ink = review.page(k); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
    ls = [l for l in layer['lines'] if l['role'] == 'platelabel']; rows = (len(ls) + cols - 1) // cols
    sh = Image.new('RGB', (cols * (t + 4), rows * (t + 24)), 'white'); d = ImageDraw.Draw(sh); txt = []
    for q, l in enumerate(ls):
        w = l['words'][0]; x0, x1, y1 = w['x0'], w['x1'], l['base']; y0 = y1 - l['asc']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hh = 75
        cr = im.crop((int(cx - hh), int(cy - hh), int(cx + hh), int(cy + hh))).resize((t, t), Image.LANCZOS); dd = ImageDraw.Draw(cr); z = t / (2 * hh)
        dd.rectangle([(x0 - cx + hh) * z - 1, (y0 - cy + hh) * z - 1, (x1 - cx + hh) * z + 1, (y1 - cy + hh) * z + 1], outline=(220, 0, 0), width=1)
        X, Y = (q % cols) * (t + 4), (q // cols) * (t + 24); sh.paste(cr, (X, Y + 22)); d.text((X + 3, Y + 2), f"{l['num']}   {w['text']}", fill=(0, 0, 150), font=F)
        txt.append(f"    {l['num']:8s} {w['text']}")
    return sh, txt

if __name__ == '__main__':
    k = int(sys.argv[1]); layer, notes = build(k); print(notes)
    json.dump(layer, open(f'/home/claude/plates/layer_{k:02d}.json', 'w'), ensure_ascii=False)
    sh, txt = sheet(k, layer); sh.save(f'/home/claude/plates/sheet_{k:02d}.png'); print(len(txt), 'labels', sh.size)
    for l in layer['lines']:
        if l['role'] == 'plate': print('  ', round(l['base']), round(l['asc']), [(w['text'], w['x0'], w['x1']) for w in l['words']])
