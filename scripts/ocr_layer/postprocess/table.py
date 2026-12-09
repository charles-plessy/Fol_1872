"""Helpers for the tabular pages (plate explanations, list of letters): rows from OCR words, dot leaders from the ink."""
import numpy as np
import cv2
from scipy import ndimage
from PIL import Image

def page_ink(jpg):
    """Same binarisation as batch.Page."""
    gray = np.asarray(Image.open(jpg).convert('L')).astype(np.int16); sc = 2 if gray.shape[1] > 4000 else 1
    bg = cv2.morphologyEx(gray.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41 * sc, 41 * sc), np.uint8)).astype(np.int16)
    ink = (bg - gray) > 40
    lab, n = ndimage.label(ink); sizes = ndimage.sum(ink, lab, index=np.arange(1, n + 1))
    ink[np.isin(lab, 1 + np.where(sizes < 6 * sc * sc)[0])] = False
    return ink, sc

def rows(lines, sc):
    """Regroup the OCR words into printed rows (same baseline), whatever blocks and columns Tesseract made."""
    ws = [(w, l['bbox'][3] + l['off'] + l['slope'] * (w['box'][0] - l['bbox'][0])) for l in lines for w in l['words']]
    wide = [l for l in lines if l['bbox'][2] - l['bbox'][0] > 700 * sc]
    s = float(np.median([l['slope'] for l in wide])) if wide else 0.0
    ws.sort(key=lambda t: t[1] - s * t[0]['box'][0])
    out, cur = [], []
    for w, yb in ws:
        y = yb - s * w['box'][0]
        if cur and y - float(np.mean([c[1] for c in cur])) > 20 * sc:
            out.append(cur); cur = []
        cur.append((w, y))
    if cur: out.append(cur)
    res = []
    for r in out:
        r.sort(key=lambda t: t[0]['box'][0]); wl = [t[0] for t in r]
        bbox = [min(w['box'][0] for w in wl), min(w['box'][1] for w in wl), max(w['box'][2] for w in wl), max(w['box'][3] for w in wl)]
        yr = float(np.median([t[1] for t in r])) + s * bbox[0]
        res.append(dict(bbox=bbox, slope=s, off=yr - bbox[3], words=wl, block=1, li=len(res)))
    return res

def band_runs(ink, x0, x1, base_fn, asc, sc):
    """Ink runs along a row with their vertical extent relative to the baseline."""
    x0, x1 = int(x0), int(x1); out, s = [], None
    if x1 <= x0: return out
    ys = [int(round(base_fn(x))) for x in range(x0, x1)]
    top, bot = int(asc + 4 * sc), int(0.45 * asc)
    col = np.zeros((top + bot, x1 - x0), bool)
    for i, x in enumerate(range(x0, x1)):
        seg = ink[max(0, ys[i] - top):ys[i] + bot, x]; col[:len(seg), i] = seg
    any_ = col.any(axis=0)
    for i in range(len(any_) + 1):
        v = i < len(any_) and any_[i]
        if v and s is None: s = i
        if not v and s is not None:
            rr = np.nonzero(col[:, s:i].any(axis=1))[0]
            out.append((x0 + s, x0 + i, int(rr.min()) - top, int(rr.max()) + 1 - top)); s = None       # x0, x1, top and bottom relative to the baseline
    return out

def is_dot(r, sc):
    return r[1] - r[0] <= 9 * sc and r[3] - r[2] <= 11 * sc and -7 * sc <= r[3] <= 5 * sc

def leader(ink, x0, x1, base_fn, asc, sc):
    """Last sequence of at least two dots standing on the baseline between x0 and x1: (x0, x1, number of dots) or None."""
    rs = band_runs(ink, x0, x1, base_fn, asc, sc); seqs, cur = [], []
    for r in rs:
        if is_dot(r, sc) and (not cur or r[0] - cur[-1][1] <= 34 * sc):
            cur.append(r)
        else:
            if len(cur) >= 2: seqs.append(cur)
            cur = [r] if is_dot(r, sc) else []
    if len(cur) >= 2: seqs.append(cur)
    if not seqs: return None
    # sequences separated only by specks belong to one leader
    first, last = seqs[0], seqs[-1]
    big = [r for r in rs if not is_dot(r, sc) and first[0][0] < r[0] < last[-1][1] and (r[1] - r[0] > 14 * sc or r[3] - r[2] > 20 * sc)]
    if big: first = next(sq for sq in seqs if sq[0][0] > big[-1][0])
    dots = [r for sq in seqs for r in sq if first[0][0] <= r[0] <= last[-1][0]]
    return dots[0][0], dots[-1][1], len(dots)
