#!/usr/bin/env python3
"""Pilot: rebuild the text layer of one page from the scan and the Word text.

Geometry (lines, baselines, word extents) is measured on the page image.
Tesseract is used only to find the lines and to tell which reference word sits where.
The text written into the layer is the Word text, except for the decisions in PATCH.
"""
import re, sys, json, zipfile, unicodedata, subprocess, difflib, html
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from xml.etree import ElementTree as ET
from rapidfuzz.distance import Levenshtein
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pikepdf

SRC = '/mnt/user-data/uploads/Fol_1872_FR_OCR.pdf'
DOCX = '/mnt/user-data/uploads/Fol_1872_FR.docx'
PNO = 1
IMG, HOCR = 'p1-000.jpg', 'tess.hocr'
OUT = __import__('os').environ.get('OUT', 'Fol_1872_p445_pilot.pdf')
HY = __import__('os').environ.get('HY', 'minus')   # line-break hyphen: 'minus' = U+002D, 'soft' = U+00AD
FONT_PATH = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
FONT = 'DejaVuSerif'
SOFT, NBSP = '­', ' '
HYPH = '-‐‑'

# Decisions taken after reading the scan (each one is reported).
PATCH = {'clans': 'dans', 'Docteur‐médecin': 'Docteur‐médecin.'}
# Printed lines that are not in the running text of the Word document.
FURNITURE = [['Tome', 'XXI,', '2me', 'Partie.', '57']]

# ------------------------------------------------------------------ image
rgb = Image.open(IMG).convert('RGB')
gray = np.asarray(rgb.convert('L')).astype(np.int16)
H, WD = gray.shape
PT = 72.0 / 300
pdf_src = pikepdf.open(SRC)
page_src = pdf_src.pages[PNO - 1]
MB = [float(v) for v in page_src.MediaBox]
PAGE_H = MB[3]
assert abs(WD * PT - MB[2]) < 0.1 and abs(H * PT - MB[3]) < 0.1, 'image does not fill the MediaBox'
import cv2, os
bg = cv2.morphologyEx(gray.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8)).astype(np.int16)
ink = (bg - gray) > 40
lab, n = ndimage.label(ink)
sizes = ndimage.sum(ink, lab, index=np.arange(1, n + 1))
ink[np.isin(lab, 1 + np.where(sizes < 6)[0])] = False


# ------------------------------------------------------------------ helpers
def norm(t):
    t = t.replace('œ', 'oe').replace('Œ', 'OE').replace('æ', 'ae')
    t = unicodedata.normalize('NFKD', t)
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9α-ω]+', '', t)


def light(t):
    for a, b in (('’', "'"), ('‐', '-'), ('‑', '-'), (NBSP, ''), (SOFT, '')):
        t = t.replace(a, b)
    return t


def show(t):
    return t.replace(SOFT, '¬').replace(NBSP, '~')


# ------------------------------------------------------------------ hOCR
XH = '{http://www.w3.org/1999/xhtml}'


def parse_hocr(path):
    root = ET.parse(path).getroot()
    lines = []
    for el in root.iter(XH + 'span'):
        if el.get('class') not in ('ocr_line', 'ocr_header', 'ocr_caption', 'ocr_textfloat'):
            continue
        title = el.get('title')
        bbox = [int(v) for v in re.search(r'bbox (\d+) (\d+) (\d+) (\d+)', title).groups()]
        m = re.search(r'baseline ([-\d.]+) ([-\d.]+)', title)
        slope, off = (float(m.group(1)), float(m.group(2))) if m else (0.0, 0.0)
        xs = float(re.search(r'x_size ([\d.]+)', title).group(1))
        words = []
        for w in el.iter(XH + 'span'):
            if w.get('class') != 'ocrx_word':
                continue
            wb = [int(v) for v in re.search(r'bbox (\d+) (\d+) (\d+) (\d+)', w.get('title')).groups()]
            conf = int(re.search(r'x_wconf (\d+)', w.get('title')).group(1))
            text = ''.join(w.itertext()).strip()
            if text:
                words.append(dict(text=text, box=wb, conf=conf))
        if words:
            lines.append(dict(bbox=bbox, slope=slope, off=off, x_size=xs, words=words))
    lines.sort(key=lambda l: l['bbox'][1])
    return lines


lines = parse_hocr(HOCR)


# ------------------------------------------------------------------ baselines from the ink
def refine_baseline(l):
    x0, y0, x1, y1 = l['bbox']
    pts = []
    for w in l['words']:
        a, b, c, d = w['box']
        sub = ink[max(0, b - 3):d + 4, a:c]
        for cx in np.where(sub.any(axis=0))[0]:
            pts.append((a + cx, max(0, b - 3) + np.where(sub[:, cx])[0].max()))
    pts = np.array(pts, float)
    base0 = y1 + l['off'] + l['slope'] * (pts[:, 0] - x0)
    r = pts[:, 1] - base0
    hist = np.bincount(np.clip(np.round(r).astype(int) + 80, 0, 160), minlength=161)
    delta = int(hist.argmax()) - 80
    slope, icpt = l['slope'], y1 + l['off'] + delta
    sel = np.abs(r - delta) <= 2
    if sel.sum() >= 40 and np.ptp(pts[sel, 0]) > 300:
        for tol in (2.0, 1.5):
            A_ = np.vstack([pts[sel, 0] - x0, np.ones(sel.sum())]).T
            slope, icpt = np.linalg.lstsq(A_, pts[sel, 1], rcond=None)[0]
            sel = np.abs(pts[:, 1] - (icpt + slope * (pts[:, 0] - x0))) <= tol
    l['bslope'], l['bicpt'], l['bdelta'] = float(slope), float(icpt), delta


def baseline(l, x):
    """Bottom edge (px, from top) of letters standing on the baseline, at column x."""
    return l['bicpt'] + l['bslope'] * (np.asarray(x) - l['bbox'][0]) + 1.0


def line_extents(l):
    tops, bots = [], []
    for w in l['words']:
        a, b, c, d = w['box']
        r0 = max(0, b - 4)
        ys, xs = np.nonzero(ink[r0:d + 5, a:c])
        if len(ys) == 0:
            continue
        base = baseline(l, a + xs)
        tops.append(float((base - (r0 + ys)).max()))
        bots.append(float(((r0 + ys + 1) - base).max()))
    l['asc'], l['desc'] = max(tops), max(bots)


for l in lines:
    refine_baseline(l)
    line_extents(l)
body = [l for l in lines if len(l['words']) >= 5]
xs_med = float(np.median([l['x_size'] for l in body]))
body = [l for l in body if 0.85 <= l['x_size'] / xs_med <= 1.15]
B_ASC = float(np.percentile([l['asc'] for l in body], 90))
B_DESC = float(np.percentile([l['desc'] for l in body], 90))
for l in lines:
    l['body'] = any(l is b for b in body)
    if l['body']:
        l['asc'], l['desc'] = B_ASC, B_DESC
    else:
        l['desc'] = max(l['desc'], 0.12 * l['asc'])


# ------------------------------------------------------------------ reference text (Word document)
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def docx_paragraphs():
    body_ = ET.fromstring(zipfile.ZipFile(DOCX).read('word/document.xml')).find(W + 'body')
    out = []
    for p in body_.iter(W + 'p'):
        t = ''
        for el in p.iter():
            if el.tag == W + 't':
                t += el.text or ''
            elif el.tag in (W + 'tab', W + 'br', W + 'cr'):
                t += ' '
            elif el.tag == W + 'noBreakHyphen':
                t += '‑'
        st = p.find(f'{W}pPr/{W}pStyle')
        out.append((t, st.get(W + 'val') if st is not None else None))
    return out


paras = docx_paragraphs()
start = next(i for i, (t, st) in enumerate(paras) if st == 'Title')
ref = []
for i in range(start, len(paras)):
    t = paras[i][0].strip()
    if not t or re.fullmatch(r'[—–-]+', t):
        continue
    ref += [dict(text=tok, para=i) for tok in re.split(r'[ \t\n\r]+', t) if tok]
    if len(ref) > 700:
        break
for r in ref:
    r['norm'] = norm(r['text']) or r['text']

# ------------------------------------------------------------------ which reference word sits where
flat = [(li, wi) for li, l in enumerate(lines) for wi in range(len(l['words']))]
units, k = [], 0
while k < len(flat):
    li, wi = flat[k]
    w = lines[li]['words'][wi]
    merged = False
    if wi == len(lines[li]['words']) - 1 and len(w['text']) > 1 and w['text'][-1] in HYPH + SOFT and k + 1 < len(flat):
        nli, nwi = flat[k + 1]
        if nli != li and 0.8 <= lines[nli]['x_size'] / lines[li]['x_size'] <= 1.25:
            nw = lines[nli]['words'][nwi]
            units.append(dict(toks=[(li, wi), (nli, nwi)], norm=norm(w['text'][:-1] + nw['text'])))
            k += 2
            merged = True
    if not merged:
        units.append(dict(toks=[(li, wi)], norm=norm(w['text']) or w['text']))
        k += 1

M = min(len(ref), len(units) + 80)
sm = difflib.SequenceMatcher(None, [u['norm'] for u in units], [r['norm'] for r in ref[:M]], autojunk=False)
pairs, unmatched_ocr, pending_ref = [], [], []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        pairs += list(zip(range(i1, i2), range(j1, j2)))
    elif tag == 'replace':
        sims = [Levenshtein.normalized_similarity(units[a]['norm'], ref[b]['norm']) for a, b in zip(range(i1, i2), range(j1, j2))]
        if i2 - i1 == j2 - j1 and min(sims) >= 0.4:
            pairs += list(zip(range(i1, i2), range(j1, j2)))
        else:
            unmatched_ocr += range(i1, i2)
            pending_ref.append((j1, j2))
    elif tag == 'delete':
        unmatched_ocr += range(i1, i2)
    else:
        pending_ref.append((j1, j2))
page_end = max(b for a, b in pairs) + 1
missing = [(j1, j2) for j1, j2 in pending_ref if j2 <= page_end]


def split_ref(text, f1, f2):
    best = None
    for kk in range(1, len(text)):
        c = Levenshtein.distance(norm(f1), norm(text[:kk])) + Levenshtein.distance(norm(f2), norm(text[kk:]))
        if best is None or c < best[0] or (c == best[0] and text[kk - 1] in HYPH):
            best = (c, kk)
    a, b = text[:best[1]], text[best[1]:]
    if a[-1] not in HYPH:
        a += SOFT if HY == 'soft' else '-'
    return a, b


out = {}            # line index -> words
diffs, splits, patched = [], [], []
for a, b in pairs:
    u, r = units[a], ref[b]
    txt = PATCH.get(r['text'], r['text'])
    if txt != r['text']:
        patched.append((r['text'], txt))
    otoks = [lines[li]['words'][wi] for li, wi in u['toks']]
    if len(otoks) == 1:
        (li, wi), = u['toks']
        out.setdefault(li, []).append(dict(text=txt, box=otoks[0]['box']))
        if light(otoks[0]['text']) != light(r['text']):
            diffs.append((otoks[0]['text'], r['text'], txt))
    else:
        fa, fb = split_ref(txt, otoks[0]['text'], otoks[1]['text'])
        out.setdefault(u['toks'][0][0], []).append(dict(text=fa, box=otoks[0]['box']))
        out.setdefault(u['toks'][1][0], []).append(dict(text=fb, box=otoks[1]['box']))
        splits.append((otoks[0]['text'] + ' | ' + otoks[1]['text'], r['text'], fa + ' | ' + fb))
        if light(otoks[0]['text'][:-1] + otoks[1]['text']) != light(r['text']):
            diffs.append((otoks[0]['text'] + '|' + otoks[1]['text'], r['text'], txt))

# furniture: printed lines without running text, lowest first
free = [li for li in range(len(lines)) if li not in out]
last_body = max(out)
for toks, li in zip(FURNITURE, [li for li in free if li > last_body]):
    out[li] = [dict(text=t, box=None) for t in toks]
    lines[li]['furniture'] = True


# ------------------------------------------------------------------ word extents from the ink
def runs_of(cols):
    d = np.diff(np.concatenate([[0], cols.astype(np.int8), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))


def segment(l, nwords, xa, xb):
    """Split the ink of a line into nwords groups at its nwords-1 widest gaps."""
    ya = int(np.floor(min(baseline(l, xa), baseline(l, xb)) - l['asc'])) - 2
    yb = int(np.ceil(max(baseline(l, xa), baseline(l, xb)) + l['desc'])) + 2
    runs = runs_of(ink[ya:yb, xa:xb].any(axis=0))
    gaps = sorted(((runs[i + 1][0] - runs[i][1], i) for i in range(len(runs) - 1)), reverse=True)
    if len(gaps) < nwords - 1:
        return None, None, []
    cut = sorted(i for g, i in gaps[:nwords - 1])
    spans, s = [], runs[0][0]
    for i in cut:
        spans.append((xa + s, xa + runs[i][1]))
        s = runs[i + 1][0]
    spans.append((xa + s, xa + runs[-1][1]))
    chosen = gaps[nwords - 2][0] if nwords > 1 else None
    rest = gaps[nwords - 1][0] if len(gaps) >= nwords else 0
    return spans, (chosen, rest), [(xa + a, xa + c) for a, c in runs]


report = []
for li in sorted(out):
    l, ws = lines[li], out[li]
    ws.sort(key=lambda w: w['box'][0] if w['box'] else 0)
    furn = l.get('furniture')
    mar = 30 if furn else 8
    xa = max(0, (l['bbox'][0] if furn else min(w['box'][0] for w in ws)) - mar)
    xb = min(WD, (l['bbox'][2] if furn else max(w['box'][2] for w in ws)) + mar)
    spans, g, runs = segment(l, len(ws), xa, xb)
    flagged = []
    for i, w in enumerate(ws):
        if spans is None:
            w['x0'], w['x1'] = w['box'][0], w['box'][2]
            continue
        x0, x1 = spans[i]
        if w['box'] is not None:
            # where the ink group and the OCR box disagree, keep the OCR edge snapped to the ink
            if abs(x0 - w['box'][0]) > 6:
                cand = [r for r in runs if r[1] > w['box'][0] - 2 and r[0] < x1]
                x0 = cand[0][0] if cand else w['box'][0]
                flagged.append(w['text'])
            if abs(x1 - w['box'][2]) > 6:
                cand = [r for r in runs if r[0] < w['box'][2] + 2 and r[1] > x0]
                x1 = cand[-1][1] if cand else w['box'][2]
                flagged.append(w['text'])
        w['x0'], w['x1'] = int(x0), int(x1)
    dev = len(flagged)
    report.append((li, len(ws), 'gaps' if spans is not None else 'OCR BOXES', g, dev))
    if flagged:
        print('LINE', li, 'edge taken from the OCR box for:', flagged)
    l['out'] = ws

# ------------------------------------------------------------------ write the layer
pdfmetrics.registerFont(TTFont(FONT, FONT_PATH))
face = pdfmetrics.getFont(FONT).face
A, D = face.ascent / 1000.0, -face.descent / 1000.0
GAPK = float(os.environ.get('GAPK', '1.15'))


def write_overlay(path):
    c = canvas.Canvas(path, pagesize=(MB[2], MB[3]), pageCompression=0)
    for l in lines:
        ws = l.get('out')
        if not ws:
            continue
        band = l['asc'] + l['desc']
        gaps_ = [ws[i + 1]['x0'] - ws[i]['x1'] for i in range(len(ws) - 1)]
        gmax = max([g for g in gaps_ if g <= 3 * band], default=0)
        s_px = max(band / (A + D), GAPK * gmax)
        size = s_px * PT
        l['size_pt'] = size
        t = c.beginText()
        t.setTextRenderMode(3)
        t.setFont(FONT, size)
        for i, w in enumerate(ws):
            yb = float(baseline(l, w['x0'])) + (l['desc'] - l['asc']) / 2 + (A - D) / 2 * s_px
            y = PAGE_H - yb * PT
            t.setHorizScale(100.0 * (w['x1'] - w['x0']) * PT / pdfmetrics.stringWidth(w['text'], FONT, size))
            t.setTextOrigin(w['x0'] * PT, y)
            t.textOut(w['text'])
            if i + 1 < len(ws):
                gap = (ws[i + 1]['x0'] - w['x1']) * PT
                t.setHorizScale(100.0 * max(gap, 0.02) / pdfmetrics.stringWidth(' ', FONT, size))
                t.setTextOrigin(w['x1'] * PT, y)
                t.textOut(' ')
        c.drawText(t)
    c.showPage()
    c.save()


def assemble(overlay_path, out_path):
    src = pikepdf.open(SRC)
    new = pikepdf.Pdf.new()
    new.pages.append(src.pages[PNO - 1])
    pg = new.pages[0]
    keep, in_text = [], False
    for operands, op in pikepdf.parse_content_stream(pg):
        o = str(op)
        if o == 'BT':
            in_text = True
        elif o == 'ET':
            in_text = False
        elif not in_text and o not in ('BDC', 'BMC', 'EMC'):
            keep.append((operands, op))
    ov = pikepdf.open(overlay_path)
    opg = ov.pages[0]
    textops, cur = [], None
    for operands, op in pikepdf.parse_content_stream(opg):
        o = str(op)
        if o == 'BT':
            cur = []
        if cur is not None:
            cur.append((operands, op))
            if o == 'ET':
                if any(str(x[1]) in ('Tj', 'TJ') for x in cur):
                    textops += cur
                cur = None
    used = {str(operands[0]) for operands, op in textops if str(op) == 'Tf'}
    fonts = pikepdf.Dictionary()
    for name, f in opg.Resources.Font.items():
        if name in used:
            fonts[name] = new.copy_foreign(f)
    pg.Contents = new.make_stream(pikepdf.unparse_content_stream(keep) + b'\n' + pikepdf.unparse_content_stream(textops))
    pg.Resources.Font = fonts
    new.save(out_path)


write_overlay('overlay.pdf')
assemble('overlay.pdf', OUT)

# ------------------------------------------------------------------ report
print(f'lines found: {len(lines)}; lines written: {len(out)}; words written: {sum(len(v) for v in out.values())}')
print(f'reference words on this page: {page_end}; missing (in Word text, not placed): '
      f'{[" ".join(r["text"] for r in ref[a:b]) for a, b in missing]}')
print('printed tokens without reference text:', [(li, lines[li]['words'][wi]['text']) for u in (units[i] for i in unmatched_ocr) for li, wi in u['toks']])
print('OCR reading differs from Word text (OCR | Word | written):')
for d in diffs:
    print('   ', ' | '.join(show(x) for x in d))
print('words split at a line end:', [show(s[2]) for s in splits])
print('patches applied:', patched)
print(f'body metrics px: asc {B_ASC:.1f} desc {B_DESC:.1f}; font A {A:.3f} D {D:.3f}')
print('line  n  extents-from  (smallest used gap, largest unused gap)  edges from OCR box | baseline slope, shift vs Tesseract | size pt')
for (li, nw, how, g, dev) in report:
    l = lines[li]
    print(f'{li:3d} {nw:3d}  {how:9s} {str(g):12s} {dev:3d} | {l["bslope"]:+.4f} (tess {l["slope"]:+.4f}) {l["bdelta"]:+d} | {l["size_pt"]:.2f} | {show(" ".join(w["text"] for w in l["out"]))[:60]}')
open('ref_p1.txt', 'w').write(' '.join(r['text'] for r in ref[:page_end]))
json.dump([dict(baseline_px=l['bicpt'] + 1, slope=l['bslope'], bx0=l['bbox'][0], asc=l['asc'], desc=l['desc'], size_pt=l['size_pt'],
                words=[dict(text=w['text'], x0=w['x0'], x1=w['x1']) for w in l['out']]) for l in lines if l.get('out')],
          open('layer_p1.json', 'w'), ensure_ascii=False, indent=1)
