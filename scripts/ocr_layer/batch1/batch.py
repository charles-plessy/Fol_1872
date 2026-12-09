#!/usr/bin/env python3
"""Text layer for pp. 446-455 (PDF pages 2-11); p. 445 comes from the pilot.

Text: the printed original, written with the character conventions of the Word document.
Positions: measured on the scans. Tesseract finds the lines and tells which word sits where.
"""
import os, re, sys, json, glob, zipfile, unicodedata, subprocess, difflib, html, collections
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from xml.etree import ElementTree as ET
from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein
import pikepdf, pymupdf

SRC = '/mnt/user-data/uploads/Fol_1872_FR_OCR.pdf'
DOCX = '/mnt/user-data/uploads/Fol_1872_FR.docx'
WD = '/home/claude/batch'
PAGES = list(range(2, 12))
FIRST_PRINTED = 445
FONT_PATH = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
FONT = 'DejaVuSerif'
SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
NBSP = ' '
HYPH = '-‐‑­'
SUPS = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')
XH = '{http://www.w3.org/1999/xhtml}'
NSW = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MK = re.compile('(\\d+)')
REVERT = [('ectoderme', 'ectothélium'), ('endoderme', 'endothélium'), ('kowalewskia', 'kowalewskaia'), ('haplostoma', 'aplostoma')]
SIGNATURE = {9: ['Tome', 'XXI,', '2me', 'Partie.', '58']}


# ------------------------------------------------------------------ text helpers
def norm(t):
    t = t.replace('œ', 'oe').replace('Œ', 'OE').replace('æ', 'ae')
    t = unicodedata.normalize('NFKD', t)
    t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r'[^a-z0-9α-ω]+', '', t)


def light(t):
    for a, b in (('’', "'"), ('‘', "'"), ('‐', '-'), ('‑', '-'), ('­', ''), (NBSP, ''), (' ', '')):
        t = t.replace(a, b)
    return t


def noacc(t):
    return ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c))


def conv(t):
    return t.replace("'", '’').replace('-', '‐')


def show(t):
    return t.replace(NBSP, '~')


def sim(a, b):
    return Levenshtein.normalized_similarity(a, b)


def pair_ok(on, sn):
    return sim(on, sn) >= 0.5 or (len(on) >= 2 and sn.startswith(on)) or (len(on) >= 3 and sn.endswith(on))


def split_ref(text, f1, f2):
    if len(text) < 2:
        return text, ''
    best, n1, n2 = None, norm(f1), norm(f2)
    for k in range(1, len(text)):
        c = Levenshtein.distance(n1, norm(text[:k])) + Levenshtein.distance(n2, norm(text[k:]))
        if best is None or c < best[0] or (c == best[0] and text[k - 1] in HYPH):
            best = (c, k)
    a, b = text[:best[1]], text[best[1]:]
    if a[-1] not in HYPH:
        a += '-'
    return a, b


# ------------------------------------------------------------------ Word text as a token stream
def ptext(p):
    t = ''
    for el in p.iter():
        if el.tag == NSW + 't':
            t += el.text or ''
        elif el.tag in (NSW + 'tab', NSW + 'br', NSW + 'cr'):
            t += ' '
        elif el.tag == NSW + 'noBreakHyphen':
            t += '‑'
        elif el.tag == NSW + 'footnoteReference':
            t += '%s' % el.get(NSW + 'id')
    return t


def build_stream():
    z = zipfile.ZipFile(DOCX)
    body = ET.fromstring(z.read('word/document.xml')).find(NSW + 'body')
    fns = {}
    for fn in ET.fromstring(z.read('word/footnotes.xml')).iter(NSW + 'footnote'):
        if int(fn.get(NSW + 'id')) > 0:
            fns[fn.get(NSW + 'id')] = [ptext(p).strip() for p in fn.iter(NSW + 'p')]
    paras = []
    for p in body.iter(NSW + 'p'):
        st = p.find(f'{NSW}pPr/{NSW}pStyle')
        paras.append((ptext(p), st.get(NSW + 'val') if st is not None else None))
    start = next(i for i, (t, s) in enumerate(paras) if s == 'Title')
    S = []
    for i in range(start, len(paras)):
        t = paras[i][0].strip()
        if not t or re.fullmatch(r'[—–-]+', t):
            continue
        calls = []
        for tok in re.split(r'[ \t\n\r]+', t):
            ids, clean = MK.findall(tok), MK.sub('', tok)
            if clean:
                S.append(dict(text=clean.replace('-', '\u2010'), raw=clean, seg=('p', i), kind='body'))
            for fid in ids:
                calls.append(fid)
                if S and S[-1]['seg'] == ('p', i):
                    S[-1].setdefault('calls', []).append(fid)
        for fid in calls:
            first = True
            for ft in fns.get(fid, []):
                for tok in re.split(r'[ \t\n\r]+', MK.sub('', ft)):
                    if tok:
                        S.append(dict(text=tok.replace('-', '\u2010'), raw=tok, seg=('f', fid), kind='fn', fid=fid, fn_first=first))
                        first = False
    for k, s in enumerate(S):
        s['idx'] = k
    SUBS = []
    for s in S:
        merged = []
        for p in s['text'].split(NBSP):
            if merged and (not norm(p) or not norm(merged[-1])):
                merged[-1] += NBSP + p
            else:
                merged.append(p)
        for k, p in enumerate(merged):
            SUBS.append(dict(text=p, orig=p, ref=s['idx'], part=k, nparts=len(merged), norm=norm(p) or p, used=False))
    return S, SUBS


# ------------------------------------------------------------------ page: image, ink, OCR
def parse_hocr(path):
    root = ET.parse(path).getroot()
    lines, bid = [], 0
    for area in root.iter(XH + 'div'):
        if area.get('class') != 'ocr_carea':
            continue
        bid += 1
        for el in area.iter(XH + 'span'):
            if el.get('class') not in ('ocr_line', 'ocr_header', 'ocr_caption', 'ocr_textfloat'):
                continue
            title = el.get('title')
            bbox = [int(v) for v in re.search(r'bbox (\d+) (\d+) (\d+) (\d+)', title).groups()]
            m = re.search(r'baseline ([-\d.]+) ([-\d.]+)', title)
            slope, off = (float(m.group(1)), float(m.group(2))) if m else (0.0, 0.0)
            words = []
            for w in el.iter(XH + 'span'):
                if w.get('class') != 'ocrx_word':
                    continue
                wb = [int(v) for v in re.search(r'bbox (\d+) (\d+) (\d+) (\d+)', w.get('title')).groups()]
                conf = int(re.search(r'x_wconf (\d+)', w.get('title')).group(1))
                text = ''.join(w.itertext()).strip()
                if text and wb[2] > wb[0] and wb[3] > wb[1]:
                    words.append(dict(text=text, box=wb, conf=conf))
            if words:
                lines.append(dict(bbox=bbox, slope=slope, off=off, words=words, block=bid, li=len(lines)))
    return lines


SC = 1


def presplit(lines, sc):
    out = []
    for l in lines:
        l['xr'], l['yr'] = l['bbox'][0], l['bbox'][3] + l['off']
        ws = l['words']
        gaps = [ws[i + 1]['box'][0] - ws[i]['box'][2] for i in range(len(ws) - 1)]
        med = float(np.median(gaps)) if len(gaps) >= 4 else 0
        parts, cur = [], [ws[0]]
        for g, w in zip(gaps, ws[1:]):
            if g >= 50 * sc and g >= 2.5 * med:
                parts.append(cur); cur = [w]
            else:
                cur.append(w)
        parts.append(cur)
        for p in parts:
            n = dict(l, words=p, bbox=[min(w['box'][0] for w in p), min(w['box'][1] for w in p), max(w['box'][2] for w in p), max(w['box'][3] for w in p)])
            n['li'] = len(out); out.append(n)
    return out


class Page:
    def __init__(self, pno):
        self.pno = pno
        self.rgb = Image.open(f'{WD}/p{pno:02d}.jpg').convert('RGB')
        gray = np.asarray(self.rgb.convert('L')).astype(np.int16)
        self.H, self.W = gray.shape
        self._pdf = pikepdf.open(SRC)
        pgo = self._pdf.pages[pno - 1]
        self.mb = [float(v) for v in pgo.MediaBox]
        assert self.mb[0] == 0 and self.mb[1] == 0
        self.PTx, self.PTy = self.mb[2] / self.W, self.mb[3] / self.H
        self.sc = sc = max(1, int(round(0.24 / self.PTx)))
        bg = cv2.morphologyEx(gray.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41 * sc, 41 * sc), np.uint8)).astype(np.int16)
        ink = (bg - gray) > 40
        lab, n = ndimage.label(ink)
        sizes = ndimage.sum(ink, lab, index=np.arange(1, n + 1))
        ink[np.isin(lab, 1 + np.where(sizes < 6 * sc * sc)[0])] = False
        self.ink = ink
        self.lines = presplit(parse_hocr(f'{WD}/p{pno:02d}.hocr'), sc)
        d = pymupdf.open(SRC)[pno - 1]
        ox, oy = d.cropbox_position
        self.acro = [((w[0] + ox) / self.PTx, (w[1] + oy) / self.PTy, (w[2] + ox) / self.PTx, (w[3] + oy) / self.PTy, w[4])
                     for w in d.get_text('words')]


def prepare():
    os.makedirs(WD, exist_ok=True)
    jobs = []
    env = dict(os.environ, OMP_THREAD_LIMIT='1')
    for p in PAGES:
        img = f'{WD}/p{p:02d}.jpg'
        if not os.path.exists(img):
            subprocess.run(['pdfimages', '-f', str(p), '-l', str(p), '-all', SRC, f'{WD}/x{p:02d}'], check=True)
            cands = sorted(glob.glob(f'{WD}/x{p:02d}-*'))
            os.replace(max(cands, key=os.path.getsize), img)
            for c in cands:
                if os.path.exists(c):
                    os.remove(c)
        if not os.path.exists(f'{WD}/p{p:02d}.hocr'):
            jobs.append(subprocess.Popen(['tesseract', img, f'{WD}/p{p:02d}', '-l', 'fra', '--psm', '3', '--dpi', '300', 'hocr'],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env))
    for j in jobs:
        j.wait()


# ------------------------------------------------------------------ geometry on the ink
def base_at(ol, x):
    """Bottom edge (px from top) of letters standing on the baseline at column x."""
    return ol['bi'] + ol['bs'] * (np.asarray(x, float) - ol['xr']) + 1.0


def col_extents(pg, box, pad):
    bx0, by0, bx1, by1 = box
    r0 = max(0, by0 - pad)
    sub = pg.ink[r0:by1 + pad + 1, bx0:bx1]
    cols = np.where(sub.any(axis=0))[0]
    if len(cols) == 0:
        return None
    top = sub.argmax(axis=0)[cols] + r0
    low = sub.shape[0] - 1 - sub[::-1].argmax(axis=0)[cols] + r0
    return bx0 + cols, top, low


def fit_baseline(pg, ol):
    xs, lows = [], []
    for box in ol['boxes']:
        e = col_extents(pg, box, 3 * SC)
        if e is not None:
            xs.append(e[0]); lows.append(e[2])
    ol['bs'], ol['bi'] = ol['slope0'], ol['yr']
    if not xs:
        return
    xs, lows = np.concatenate(xs).astype(float), np.concatenate(lows).astype(float)
    r = lows - (ol['yr'] + ol['slope0'] * (xs - ol['xr']))
    hist = np.bincount(np.clip(np.round(r).astype(int) + 80, 0, 160), minlength=161)
    delta = int(hist.argmax()) - 80
    ol['bi'] = ol['yr'] + delta
    sel = np.abs(r - delta) <= 2 * SC
    if sel.sum() >= 40 and np.ptp(xs[sel]) > 300 * SC:
        for tol in (2.0 * SC, 1.5 * SC):
            A_ = np.vstack([xs[sel] - ol['xr'], np.ones(sel.sum())]).T
            ol['bs'], ol['bi'] = (float(v) for v in np.linalg.lstsq(A_, lows[sel], rcond=None)[0])
            sel = np.abs(lows - (ol['bi'] + ol['bs'] * (xs - ol['xr']))) <= tol
            if sel.sum() < 20:
                break


def extents(pg, ol):
    tops, bots, hs = [1.0], [0.0], []
    for box in ol['boxes']:
        e = col_extents(pg, box, 4 * SC)
        if e is None:
            continue
        base = base_at(ol, e[0])
        tops.append(float((base - e[1]).max())); bots.append(float((e[2] + 1 - base).max()))
        hs += list(np.round(base - e[1]).astype(int))
    ol['asc_i'], ol['desc_i'] = max(tops), max(bots)
    h = np.bincount(np.clip(hs, 0, 199), minlength=200).astype(float) if hs else np.zeros(200)
    hsm = np.convolve(h, [1, 1, 1], 'same'); hsm[:8 * SC] = 0
    ol['xh'] = int(hsm.argmax())


def styles(ols):
    big = sorted([o for o in ols if len(o['words']) >= 4], key=lambda o: o['xh'])
    groups = []
    for o in big:
        if groups and o['xh'] <= groups[-1][0]['xh'] * 1.12:
            groups[-1].append(o)
        else:
            groups.append([o])
    st = [dict(xh=float(np.median([o['xh'] for o in g])), asc=float(np.percentile([o['asc_i'] for o in g], 90)),
               desc=float(np.percentile([o['desc_i'] for o in g], 90))) for g in groups if len(g) >= 3]
    for o in ols:
        o['asc'], o['desc'], o['style'] = o['asc_i'], max(o['desc_i'], 0.12 * o['asc_i']), None
        for s in st:
            if abs(o['xh'] - s['xh']) <= 0.12 * s['xh'] and o['asc_i'] <= 1.15 * s['asc'] and o['desc_i'] <= 1.3 * s['desc'] + 2:
                o['asc'], o['desc'], o['style'] = s['asc'], s['desc'], round(s['xh'])
                break
    return st


def band_runs(pg, ol, xa, xb, pad=2):
    pad = pad * SC
    xa, xb = max(0, int(xa)), min(pg.W, int(xb))
    ya = max(0, int(np.floor(min(base_at(ol, xa), base_at(ol, xb)) - ol['asc'])) - pad)
    yb = int(np.ceil(max(base_at(ol, xa), base_at(ol, xb)) + ol['desc'])) + pad
    cols = pg.ink[ya:yb, xa:xb].any(axis=0)
    d = np.diff(np.concatenate([[0], cols.astype(np.int8), [0]]))
    return [(xa + int(s), xa + int(e)) for s, e in zip(np.where(d == 1)[0], np.where(d == -1)[0])]


def snap(runs, bx0, bx1):
    cand = [r for r in runs if r[1] > bx0 - 2 * SC and r[0] < bx1 + 2 * SC]
    if not cand:
        return bx0, bx1
    return (cand[0][0] if cand[0][0] >= bx0 - 6 * SC else bx0), (cand[-1][1] if cand[-1][1] <= bx1 + 6 * SC else bx1)


def cut(runs, n):
    """Split a list of ink runs into n groups at the n-1 widest gaps; None if there are too few gaps."""
    gaps = sorted(((runs[i + 1][0] - runs[i][1], i) for i in range(len(runs) - 1)), reverse=True)
    if len(gaps) < n - 1:
        return None
    cuts = sorted(i for g, i in gaps[:n - 1])
    out, s = [], 0
    for i in cuts:
        out.append((runs[s][0], runs[i][1])); s = i + 1
    out.append((runs[s][0], runs[-1][1]))
    return out


def locate(Ln, text, expected, tol=4.0):
    if expected and len(Ln) < 24:           # short line: look first right after the text of the previous line (common words occur many times in the window)
        a = max(0, expected - 30); b = min(len(text), expected + len(Ln) + 120)
        r = fuzz.partial_ratio_alignment(Ln, text[a:b])
        if r is not None and r.dest_end > r.dest_start and r.score >= 84:
            return (r.score, a + r.dest_start, a + r.dest_end)
    cands, t = [], text
    for _ in range(3):
        r = fuzz.partial_ratio_alignment(Ln, t)
        if r is None or r.dest_end <= r.dest_start:
            break
        cands.append((r.score, r.dest_start, r.dest_end))
        if cands[0][0] - r.score > tol:
            break
        t = t[:r.dest_start] + '\x00' * (r.dest_end - r.dest_start) + t[r.dest_end:]
    if not cands:
        return None
    good = [c for c in cands if c[0] >= cands[0][0] - tol]
    return min(good, key=lambda c: abs(c[1] - expected))


# ------------------------------------------------------------------ one page
def process_page(pno, S, SUBS, DEC, FN):
    global SC
    pg = Page(pno)
    SC = sc = pg.sc
    def tt(t): return lines[t[0]]['words'][t[1]]['text']
    lines, notes = pg.lines, []
    printed = FIRST_PRINTED + pno - 1
    for l in lines:
        l['anchor'] = None
        l['Ln'] = ' '.join(t for t in (norm(w['text']) for w in l['words']) if t)
        ln = re.sub(r'[0-9 ]', '', l['Ln'])
        dg = re.sub(r'\D', '', ''.join(w['text'] for w in l['words']))
        l['furn'] = None
        if l['bbox'][1] < 0.22 * pg.H and len(l['words']) <= 5 and ((len(ln) >= 3 and (ln in 'etudessurles' or ln in 'appendiculaires'
                or max(sim(ln, 'etudessurles'), sim(ln, 'appendiculaires')) >= 0.7)) or (not ln and dg == str(printed))):
            l['furn'] = 'head'
        elif l['bbox'][1] > 0.7 * pg.H and len(l['words']) <= 7 and sim(l['Ln'].replace(' ', ''), 'tomexxi2mepartie') >= 0.55:
            l['furn'] = 'sign'
    lo = next(k for k, s in enumerate(SUBS) if not s['used'] and not s.get('skip'))
    hi = max([k for k, s_ in enumerate(SUBS) if s_['used'] and s_.get('page') == pno - 1] or [lo])      # the window follows the text placed on the previous page
    pool = [k for k in range(lo, min(len(SUBS), max(lo, hi) + 3500)) if not SUBS[k]['used'] and not SUBS[k].get('skip')]
    notes.append(f'first free Word token {lo}, last token placed on the previous page {hi}, free tokens before it: {sum(1 for k in pool if k < hi)}')
    pnorm = [SUBS[k]['norm'] for k in pool]
    text = ' '.join(pnorm)
    starts = np.cumsum([0] + [len(n) + 1 for n in pnorm[:-1]])
    ends = starts + np.array([len(n) for n in pnorm])
    exp = 0
    for l in lines:
        if len(l['Ln']) < 8 or l['furn']:
            continue
        c = locate(l['Ln'], text, exp)
        if c and c[0] >= (70 if len(l['Ln']) >= 16 else 84):
            j0 = int(np.searchsorted(ends, c[1], side='right'))
            j1 = int(np.searchsorted(starts, c[2], side='left')) - 1
            if j1 >= j0:
                l['anchor'] = [j0, j1, round(c[0])]
                exp = c[2]
    for i, l in enumerate(lines):          # short last lines of paragraphs
        if l['anchor'] or not l['Ln'] or i == 0 or l['furn'] or sum(1 for w in l['words'] if norm(w['text'])) > 3:
            continue
        p = lines[i - 1]
        if (p['anchor'] and p['block'] == l['block'] and np.mean([w['conf'] for w in l['words']]) >= 40
                and -20 * sc <= l['bbox'][1] - p['bbox'][3] < 0.8 * (p['bbox'][3] - p['bbox'][1]) + 6 * sc
                and l['bbox'][0] < p['bbox'][2] and l['bbox'][2] > p['bbox'][0]):
            l['anchor'] = [p['anchor'][1] + 1, p['anchor'][1] + sum(1 for w in l['words'] if norm(w['text'])), 'att']
    anch = sorted([l for l in lines if l['anchor']], key=lambda l: (l['anchor'][0], l['anchor'][1]))
    runs = []
    for l in anch:
        if runs and l['anchor'][0] <= runs[-1]['j1'] + 6:
            runs[-1]['lines'].append(l); runs[-1]['j1'] = max(runs[-1]['j1'], l['anchor'][1])
        else:
            runs.append(dict(lines=[l], j0=l['anchor'][0], j1=l['anchor'][1]))

    pairs, missing, carries = [], [], []

    def use(ks):
        for k_ in ks:
            SUBS[k_]['used'] = True; SUBS[k_]['page'] = pno

    def do_run(run):
        toks = [(l['li'], wi) for l in run['lines'] for wi in l.get('wis', range(len(l['words'])))]
        units, q = [], 0
        while q < len(toks):
            li, wi = toks[q]
            w = lines[li]['words'][wi]
            if (wi == len(lines[li]['words']) - 1 and len(w['text']) > 1 and w['text'][-1] in HYPH
                    and q + 1 < len(toks) and toks[q + 1][0] != li):
                li2, wi2 = toks[q + 1]
                units.append(dict(toks=[(li, wi), (li2, wi2)], norm=norm(w['text'][:-1] + lines[li2]['words'][wi2]['text'])))
                q += 2
            else:
                units.append(dict(toks=[(li, wi)], norm=norm(w['text']) or w['text']))
                q += 1
        sl = [pool[j] for j in range(max(0, run['j0'] - 3), min(len(pool), run['j1'] + 4)) if not SUBS[pool[j]]['used']]
        a = [u['norm'] for u in units]
        b = [SUBS[k_]['norm'] for k_ in sl]
        ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
        eqs = [n for n, o in enumerate(ops) if o[0] == 'equal']
        if not eqs:
            return
        for n, (tag, i1, i2, j1, j2) in enumerate(ops):
            us, ks = units[i1:i2], sl[j1:j2]
            edge = n < eqs[0] or n > eqs[-1]
            if tag == 'equal':
                for u, k_ in zip(us, ks):
                    use([k_]); pairs.append(dict(toks=u['toks'], subs=[k_]))
            elif tag == 'replace':
                us2 = us if len(us) == len(ks) else [u for u in us if any(norm(tt(t)) for t in u['toks'])]
                if len(us2) == len(ks):
                    for u, k_ in zip(us2, ks):
                        if not edge or pair_ok(u['norm'], SUBS[k_]['norm']):
                            use([k_]); pairs.append(dict(toks=u['toks'], subs=[k_]))
                elif edge:
                    ks2 = ks[:len(us2)] if n > eqs[-1] else ks[-len(us2):]
                    if len(ks2) == len(us2):
                        for u, k_ in zip(us2, ks2):
                            if pair_ok(u['norm'], SUBS[k_]['norm']):
                                use([k_]); pairs.append(dict(toks=u['toks'], subs=[k_]))
                elif us2 and (max(len(us2), len(ks)) <= 6 or sim(''.join(a[i1:i2]), ''.join(b[j1:j2])) >= 0.5):
                    use(ks); pairs.append(dict(toks=[t for u in us2 for t in u['toks']], subs=ks))
            elif tag == 'insert' and not edge and len(ks) <= 4:
                pv = units[i1 - 1]['toks'][-1] if i1 > 0 else None
                nx = units[i1]['toks'][0] if i1 < len(units) else None
                missing.extend(dict(sub=k_, prev=pv, next=nx) for k_ in ks)
        u = units[-1]                       # word cut by the end of the page
        if not run.get('pseudo') and pairs and pairs[-1]['toks'] == u['toks'] and len(u['toks']) == 1 and len(pairs[-1]['subs']) == 1:
            li, wi = u['toks'][0]
            t_, k_ = lines[li]['words'][wi]['text'], pairs[-1]['subs'][0]
            sn, on = SUBS[k_]['norm'], norm(t_[:-1])
            if (len(t_) > 2 and t_[-1] in HYPH and wi == len(lines[li]['words']) - 1 and len(on) >= 2
                    and sn.startswith(on) and len(sn) - len(on) >= 2):
                full = SUBS[k_]['text']
                xs_ = [x for x in range(1, len(full)) if norm(full[:x]) == on]
                if xs_:
                    kk = max(xs_)
                    pairs[-1]['text'] = full[:kk] + ('' if full[kk - 1] in HYPH else '-')
                    pairs[-1]['frag'] = True
                    SUBS[k_].update(text=full[kk:], norm=norm(full[kk:]) or full[kk:], used=False, cont=True)
                    carries.append((t_, full, full[kk:]))
    for run in runs:
        do_run(run)
    # stretches of OCR tokens left without text inside a line (two columns on one baseline): try them on their own
    for l in list(lines):
        if l['furn']:
            continue
        used_w = {t[1] for pr in pairs for t in pr['toks'] if t[0] == l['li']}
        seqs, cur = [], []
        for wi in range(len(l['words'])):
            if wi in used_w:
                if cur:
                    seqs.append(cur); cur = []
            else:
                cur.append(wi)
        if cur:
            seqs.append(cur)
        for sq in seqs:
            Ln = ' '.join(t for t in (norm(l['words'][wi]['text']) for wi in sq) if t)
            if len(sq) < 3 or len(Ln) < 10 or (len(sq) == len(l['words']) and not l['anchor']):
                continue
            free = [j for j, k_ in enumerate(pool) if not SUBS[k_]['used']]
            ftext = ' '.join(pnorm[j] for j in free)
            fst = np.cumsum([0] + [len(pnorm[j]) + 1 for j in free[:-1]]); fen = fst + np.array([len(pnorm[j]) for j in free])
            c = locate(Ln, ftext, 0)
            if c and c[0] >= 84:
                a0 = int(np.searchsorted(fen, c[1], side='right')); a1 = int(np.searchsorted(fst, c[2], side='left')) - 1
                if a1 >= a0:
                    do_run(dict(lines=[dict(l, wis=sq)], j0=free[a0], j1=free[a1], pseudo=True))
    used_j = [j for j, k_ in enumerate(pool) if SUBS[k_].get('page') == pno]
    if used_j:                              # short isolated lines (figure numbers and the like)
        lo_j, hi_j = max(0, min(used_j) - 40), min(len(pool), max(used_j) + 40)
        for l in lines:
            if l['anchor'] or not l['Ln'] or l['furn']:
                continue
            seq = [(wi, norm(w['text'])) for wi, w in enumerate(l['words']) if norm(w['text'])]
            if not 1 <= len(seq) <= 4 or sum(len(n_) for _, n_ in seq) < 3:
                continue
            hits = [j for j in range(lo_j, hi_j - len(seq) + 1)
                    if all(not SUBS[pool[j + q]]['used'] and SUBS[pool[j + q]]['norm'] == seq[q][1] for q in range(len(seq)))]
            if len(hits) == 1:
                for q, (wi, _) in enumerate(seq):
                    use([pool[hits[0] + q]]); pairs.append(dict(toks=[(l['li'], wi)], subs=[pool[hits[0] + q]]))
                l['anchor'] = [hits[0], hits[0] + len(seq) - 1, 'auto']

    # ---------------------------------------------------------------- words
    words, bid = [], 0
    for pr in pairs:
        toks, subs = pr['toks'], pr['subs']
        lis = []
        for t in toks:
            if t[0] not in lis:
                lis.append(t[0])
        if len(subs) == 1:
            txt = pr['text'] if pr.get('frag') else SUBS[subs[0]]['text']
            if len(lis) == 1:
                words.append(dict(li=lis[0], wis=[t[1] for t in toks], text=txt, subs=subs, frag=pr.get('frag')))
            elif len(lis) == 2:
                g1, g2 = [t for t in toks if t[0] == lis[0]], [t for t in toks if t[0] == lis[1]]
                a_, b_ = split_ref(txt, ''.join(tt(t) for t in g1), ''.join(tt(t) for t in g2))
                words.append(dict(li=lis[0], wis=[t[1] for t in g1], text=a_, subs=subs, part=0))
                if b_:
                    words.append(dict(li=lis[1], wis=[t[1] for t in g2], text=b_, subs=subs, part=1))
            else:
                notes.append('unresolved pair over 3 lines: ' + ' '.join(tt(t) for t in toks))
        elif len(lis) == 1:
            bid += 1
            for n, k_ in enumerate(subs):
                words.append(dict(li=lis[0], wis=[t[1] for t in toks] if n == 0 else [], text=SUBS[k_]['text'], subs=[k_],
                                  block=(bid, n, len(subs)), hw=toks[0][1]))
        else:
            notes.append('unresolved block over several lines: ' + ' '.join(tt(t) for t in toks) + ' | ' + ' '.join(SUBS[k_]['text'] for k_ in subs))
            for k_ in subs:
                SUBS[k_]['used'] = False
    for w in words:
        for wi in w['wis']:
            lines[w['li']]['words'][wi]['used'] = True
        w['suffix'] = ''
        hb = lines[w['li']]['words'][w['wis'][0] if w['wis'] else w['hw']]['box']
        w['id'] = f"{printed}@{hb[0]},{hb[1]}" + (f"+{w['block'][1]}" if w.get('block') and w['block'][1] else '')
        w['W'] = w['text']
        w['T'] = ' '.join(lines[w['li']]['words'][wi]['text'] for wi in w['wis'])
    # footnote calls (numbered per page, as printed) and the number at the head of each footnote
    nums = {}
    for w in sorted(words, key=lambda w: (w['subs'][0], w.get('part') or 0)):
        sb = SUBS[w['subs'][-1]]
        s = S[sb['ref']]
        last = w.get('part') in (None, 1) and not w.get('frag') and sb['part'] == sb['nparts'] - 1 and (not w.get('block') or w['block'][1] == w['block'][2] - 1)
        if s.get('calls') and last:
            for fid in s['calls']:
                nums[fid] = len(nums) + 1
                FN[fid] = nums[fid]
                w['suffix'] += NBSP + str(nums[fid]).translate(SUPS)
            l = lines[w['li']]
            nxt = (w['wis'][-1] + 1) if w['wis'] else None
            if nxt is not None and nxt < len(l['words']) and not l['words'][nxt].get('used') and len(l['words'][nxt]['text']) <= 2:
                w['wis'].append(nxt); l['words'][nxt]['used'] = True
    marks = []
    for w in list(words):
        sb = SUBS[w['subs'][0]]
        s = S[sb['ref']]
        if s.get('fn_first') and sb['part'] == 0 and not sb.get('cont') and w.get('part') in (None, 0) and w['wis'] and s['fid'] in FN:
            l, sup = lines[w['li']], str(FN[s['fid']]).translate(SUPS)
            pv = w['wis'][0] - 1
            if pv >= 0 and not l['words'][pv].get('used') and len(l['words'][pv]['text']) <= 2:
                l['words'][pv]['used'] = True
                words.append(dict(li=w['li'], wis=[pv], text=sup, subs=[], suffix='', id=f"{printed}@{l['words'][pv]['box'][0]},{l['words'][pv]['box'][1]}", W=sup,
                                  T=l['words'][pv]['text'], mark=True))
            else:
                w['mark_left'] = sup
    # print-only words and decisions
    for (x0_, y0_, x1_, y1_, txt) in DEC['EXTRABOX'].get(printed, []):
        ys_, xs_ = np.nonzero(pg.ink[y0_:y1_, x0_:x1_])
        if len(xs_):
            x0_, y0_, x1_, y1_ = x0_ + int(xs_.min()), y0_ + int(ys_.min()), x0_ + int(xs_.max()) + 1, y0_ + int(ys_.max()) + 1
        lines.append(dict(bbox=[x0_, y0_, x1_, y1_], slope=float(np.median([l['slope'] for l in lines])), off=0, xr=x0_, yr=y1_ - 1, block=-1, li=len(lines),
                          anchor=None, Ln='', furn=None, words=[dict(text='', box=[x0_, y0_, x1_, y1_], conf=0, used=True)]))
        parts = txt.split(NBSP)
        free = [k_ for k_ in pool if not SUBS[k_]['used']]
        hit = [i for i in range(len(free) - len(parts) + 1) if [SUBS[free[i + q]]['text'] for q in range(len(parts))] == parts and free[i + len(parts) - 1] - free[i] == len(parts) - 1]
        sub_ = [free[hit[0] + q] for q in range(len(parts))] if len(hit) == 1 else []
        use(sub_)
        words.append(dict(li=len(lines) - 1, wis=[0], text=txt, subs=[], xsubs=sub_, suffix='', id=f'{printed}@{x0_},{y0_}', W=txt if sub_ else '', T='', extra=True))
    for (li, w0, w1, txt) in DEC['EXTRA'].get(printed, []):
        for wi in range(w0, w1 + 1):
            lines[li]['words'][wi]['used'] = True
        words.append(dict(li=li, wis=list(range(w0, w1 + 1)), text=txt, subs=[], suffix='', id=f'{printed}.{li}.{w0}', W='',
                          T=' '.join(lines[li]['words'][wi]['text'] for wi in range(w0, w1 + 1)), extra=True))
    for w in words:
        if w['wis']:
            bx = [lines[w['li']]['words'][wi]['box'] for wi in w['wis']]
            w['ob'] = (min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx))
            hit = [a for a in pg.acro if w['ob'][0] - 4 * sc <= (a[0] + a[2]) / 2 <= w['ob'][2] + 4 * sc and w['ob'][1] - 8 * sc <= (a[1] + a[3]) / 2 <= w['ob'][3] + 8 * sc]
            w['A'] = ' '.join(a[4] for a in sorted(hit, key=lambda a: a[0]))
        else:
            w['A'] = ''
        w['cat'] = None
    dist = lambda x, y: Levenshtein.distance(norm(x), norm(y))
    drop, extra_words = set(), []
    for w in words:
        if w.get('extra') or w.get('mark') or (w.get('block') and w['block'][1]):
            continue
        Wt, T, A_ = w['W'], w['T'], w['A']
        if w['id'] in DEC['TEXT']:
            v = DEC['TEXT'][w['id']]
            v, w['cat'] = (v if isinstance(v, tuple) else (v, 'dec'))
            if v is None:
                drop.add(id(w)); continue
            if isinstance(v, list):
                for o in words:
                    if o is not w and o.get('block') and w.get('block') and o['block'][0] == w['block'][0]:
                        drop.add(id(o))
                bid += 1
                w['text'], w['block'], w['hw'] = v[0], (bid, 0, len(v)), w['wis'][0]
                mine = [(w['li'], wi) for wi in w['wis']]
                for n_, part in enumerate(v[1:], 1):
                    sub_ = [mi['sub'] for mi in missing if not SUBS[mi['sub']]['used'] and SUBS[mi['sub']]['text'] == part and (mi['prev'] in mine or mi['next'] in mine)][:1]
                    use(sub_)
                    extra_words.append(dict(li=w['li'], wis=[], text=part, subs=sub_, suffix='', id=w['id'] + f'+{n_}', W=part if sub_ else '', T='', A='', cat=w['cat'],
                                            block=(bid, n_, len(v)), hw=w['wis'][0]))
                continue
            if w.get('block'):          # the printed original has one word where the Word text has several
                for o in words:
                    if o is not w and o.get('block') and o['block'][0] == w['block'][0]:
                        drop.add(id(o))
                w['block'] = None
            w['text'] = v
            continue
        if w['id'] in DEC['NOAUTO'] or w.get('block') or not T:
            continue
        lw = Wt.lower()
        for a_, b_ in REVERT:               # the Word note says these were changed: keep the printed form
            if a_ in lw:
                i = lw.index(a_)
                cand = Wt[:i] + (b_.capitalize() if Wt[i].isupper() else b_) + Wt[i + len(a_):]
                if min(dist(T, cand), dist(A_, cand) if A_ else 99) < min(dist(T, Wt), dist(A_, Wt) if A_ else 99):
                    w['text'], w['cat'] = cand, 'auto-orig'
        m = re.fullmatch(r"([(«“]?)([A-Za-zÀ-ÿ]{1,12})\.([,;:)]*)", T)
        if (not w['cat'] and m and norm(Wt).startswith(norm(m.group(2))) and len(norm(Wt)) > len(norm(m.group(2))) + 1
                and light(A_).lower() == light(T).lower() and (w.get('part') is None)):
            w['text'], w['cat'] = conv(T), 'auto-abbr'
    words = [w for w in words if id(w) not in drop] + extra_words

    # ---------------------------------------------------------------- output lines and geometry
    def seg_of(w):
        return S[SUBS[w['subs'][0]]['ref']]['seg'] if w['subs'] else None
    ols = []
    for l in lines:
        ws = [w for w in words if w['li'] == l['li']]
        if not ws:
            continue
        ws.sort(key=lambda w: (l['words'][w['wis'][0]]['box'][0], 0) if w['wis'] else (l['words'][w['hw']]['box'][0], w['block'][1]))
        groups = [[ws[0]]]
        for pv, w in zip(ws, ws[1:]):
            sa, sb_ = seg_of(pv), seg_of(w)
            gap = (w['ob'][0] - pv['ob'][2]) if (w['wis'] and pv['wis']) else 0
            same_block = bool(w.get('block') and pv.get('block') and w['block'][0] == pv['block'][0])      # the parts of one block stay in one group
            if sa is not None and sb_ is not None and sa != sb_ and not same_block:
                groups.append([w])
            else:
                groups[-1].append(w)
        for g in groups:
            boxes = [l['words'][wi]['box'] for w in g for wi in w['wis']]
            if not boxes:
                continue
            ol = dict(li=l['li'], words=g, boxes=boxes, xr=l['xr'], yr=l['yr'], slope0=l['slope'])
            fit_baseline(pg, ol); extents(pg, ol)
            ol['bbox'] = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
            ols.append(ol)
    st = styles(ols)
    orphans, strays = 0, []
    for ol in ols:
        runs_ = band_runs(pg, ol, ol['bbox'][0] - 60 * sc, ol['bbox'][2] + 12 * sc)
        ws = ol['words']
        for w in ws:
            if w['wis']:
                w['x0'], w['x1'] = snap(runs_, w['ob'][0], w['ob'][2])
        k = 0
        while k < len(ws):                  # several Word words on one group of OCR tokens: cut at the widest gaps
            w = ws[k]
            if w.get('block'):
                grp = [o for o in ws if o.get('block') and o['block'][0] == w['block'][0]]
                inner = [r for r in runs_ if r[1] > w['x0'] and r[0] < w['x1']]
                parts = cut(inner, len(grp)) if inner else None
                if parts is None:
                    tot, acc, parts = sum(len(o['text']) for o in grp), 0, []
                    for o in grp:
                        parts.append((w['x0'] + (w['x1'] - w['x0']) * acc / tot, w['x0'] + (w['x1'] - w['x0']) * (acc + len(o['text'])) / tot))
                        acc += len(o['text'])
                    notes.append('block split by character count: ' + ' '.join(o['text'] for o in grp))
                for o, (a_, b_) in zip(grp, parts):
                    o['x0'], o['x1'] = int(a_), int(b_)
                k += len(grp)
            else:
                k += 1
        covered = lambda r: any(r[1] > w['x0'] and r[0] < w['x1'] for w in ws)
        for w in list(ws):                  # number at the head of a footnote that the OCR did not report
            if w.get('mark_left'):
                free = [r for r in runs_ if w['x0'] - 60 * sc <= r[0] and r[1] <= w['x0'] - 2 and not covered(r)]
                if free:
                    ws.insert(ws.index(w), dict(li=w['li'], wis=[], text=w['mark_left'], subs=[], suffix='', id=w['id'] + 'n', W=w['mark_left'],
                                                T='', A='', cat='call', mark=True, x0=free[0][0], x1=free[-1][1]))
                else:
                    notes.append('footnote number not found on the scan before: ' + w['text'])
        for r in runs_:                     # stray ink next to a word: punctuation cut off by the OCR box
            if covered(r) or r[0] < ws[0]['x0'] - 12 * sc or r[1] > ws[-1]['x1'] + 12 * sc:
                continue
            best = min(ws, key=lambda w: min(abs(r[0] - w['x1']), abs(w['x0'] - r[1])))
            right = abs(r[0] - best['x1']) <= abs(best['x0'] - r[1])
            d_ = abs(r[0] - best['x1']) if right else abs(best['x0'] - r[1])
            full = best['text'] + best.get('suffix', '')
            if d_ <= (16 if (full[-1] if right else full[0]) in ';:?!»«' else 8) * sc and r[1] - r[0] <= 16 * sc and ((right and full[-1] in '.,;:!?)-‐’\'"»*¹²³⁴⁵⁶⁷⁸⁹°º′') or (not right and full[0] in '(«“"\'‘—-')):
                if right:
                    best['x1'] = r[1]
                else:
                    best['x0'] = r[0]
            else:
                orphans += 1
                strays.append(f"{full}|{'R' if right else 'L'}{d_}w{r[1] - r[0]}")
        for w in ws:                        # footnote call standing apart from its word
            if w.get('suffix'):
                nx = ws[ws.index(w) + 1]['x0'] if ws.index(w) + 1 < len(ws) else w['x1'] + 40 * sc
                free = [r for r in runs_ if w['x1'] <= r[0] <= w['x1'] + 25 * sc and r[1] <= nx - 3 and not covered(r)]
                if free:
                    w['x1'] = free[-1][1]
        ol['runs'] = runs_
    placed = []
    for mi in missing:                      # Word tokens the OCR did not report: look for free ink between the neighbours
        sb = SUBS[mi['sub']]
        if sb['used']:
            continue
        done = False
        for side, t in (('after', mi['prev']), ('before', mi['next'])):
            if t is None or done:
                continue
            for ol in ols:
                hit = [w for w in ol['words'] if w['li'] == t[0] and t[1] in w['wis']]
                if not hit:
                    continue
                ws = ol['words']; i = ws.index(hit[0])
                xa, xb = (ws[i]['x1'] + 1, ws[i + 1]['x0'] - 1 if i + 1 < len(ws) else ws[i]['x1'] + 90 * sc) if side == 'after' else \
                         (ws[i - 1]['x1'] + 1 if i > 0 else ws[i]['x0'] - 90 * sc, ws[i]['x0'] - 1)
                free = [r for r in ol['runs'] if r[0] >= xa and r[1] <= xb]
                if free:
                    sb['used'] = True; sb['page'] = pno
                    nw = dict(li=ol['li'], wis=[], text=sb['text'], subs=[mi['sub']], suffix='', id=f'{printed}.m{mi["sub"]}', W=sb['text'],
                              T='', A='', cat='ink', x0=free[0][0], x1=free[-1][1])
                    ws.insert(i + 1 if side == 'after' else i, nw); placed.append(sb['text']); done = True
                break
    for ol in ols:
        ws = ol['words']
        for a_, b_ in zip(ws, ws[1:]):
            if a_['x1'] > b_['x0']:
                mid = (a_['x1'] + b_['x0']) // 2
                a_['x1'], b_['x0'] = mid, mid
        for i, w in enumerate(ws):
            if w['subs'] and i + 1 < len(ws) and ws[i + 1]['subs'] and ws[i + 1]['subs'][0] == w['subs'][-1] + 1 \
                    and SUBS[w['subs'][-1]]['ref'] == SUBS[ws[i + 1]['subs'][0]]['ref'] and w.get('part') is None:
                w['nbsp'] = True

    # ---------------------------------------------------------------- running head, page number, signature
    furn = []
    wide = [o for o in ols if len(o['words']) >= 5]
    if wide:
        tx0, tx1 = min(o['bbox'][0] for o in wide), max(o['bbox'][2] for o in wide)
        top = min(o['bbox'][1] for o in ols if o['bbox'][0] >= tx0 - 40 and o['bbox'][2] <= tx1 + 40)
        bot = max(o['bbox'][3] for o in ols)
        zones = [('head', [str(printed), 'ÉTUDES', 'SUR', 'LES'] if printed % 2 == 0 else ['APPENDICULAIRES.', str(printed)], top - 260, top - 4)]
        if pno in SIGNATURE:
            zones.append(('sign', SIGNATURE[pno], bot + 4, bot + 220))
        for kind, toks, ya, yb in zones:
            cw = [(l, w) for l in lines if l['furn'] == kind for w in l['words'] if w['box'][3] - w['box'][1] >= 12 * sc
                  and tx0 - 60 * sc <= w['box'][0] and w['box'][2] <= tx1 + 60 * sc and re.search(r'[A-Za-z0-9]', w['text'])]
            if not cw:
                notes.append(f'{kind}: no printed line found'); continue
            ref_y = np.median([w['box'][3] for l, w in cw]) if kind == 'sign' else max(w['box'][3] for l, w in cw)
            cw = [(l, w) for l, w in cw if abs(w['box'][3] - ref_y) <= 18 * sc]
            r0, r1 = min(w['box'][1] for l, w in cw) - 2, max(w['box'][3] for l, w in cw) + 2
            xa, xb = max(0, tx0 - 40 * sc), min(pg.W, tx1 + 40 * sc)
            reg = pg.ink[r0:r1, xa:xb].copy()
            lab, n = ndimage.label(reg)
            if n:
                sl_ = ndimage.find_objects(lab)
                sizes = ndimage.sum(reg, lab, index=np.arange(1, n + 1))
                for i_, s_ in enumerate(sl_):
                    if sizes[i_] < 25 * sc * sc or (s_[0].stop - s_[0].start) < 8 * sc:
                        reg[lab == i_ + 1] = False
            cols = reg.any(axis=0)
            d = np.diff(np.concatenate([[0], cols.astype(np.int8), [0]]))
            rr = [(xa + int(s), xa + int(e)) for s, e in zip(np.where(d == 1)[0], np.where(d == -1)[0])]
            parts = cut(rr, len(toks)) if rr else None
            if parts is None:
                notes.append(f'{kind}: ink groups do not fit {toks}'); continue
            for l, w in cw:
                w['used'] = True
            slope = float(np.median([o['bs'] for o in wide]))
            cen = [(a_ + b_) / 2 for a_, b_ in parts]
            raw = [r0 + np.nonzero(reg[:, a_ - xa:b_ - xa])[0].max() for a_, b_ in parts]
            if len(parts) >= 2 and max(cen) - min(cen) > 500 * sc:
                slope = float(np.polyfit(cen, raw, 1)[0])
            lows = [y_ - slope * (c_ - xa) for c_, y_ in zip(cen, raw)]
            hts = [np.ptp(np.nonzero(reg[:, a_ - xa:b_ - xa])[0]) + 1 for a_, b_ in parts]
            full_ = pg.ink[r0:r1, xa:xb].any(axis=0)
            parts = [(a_, b_ + (int(np.nonzero(full_[b_ - xa:b_ - xa + 14 * sc])[0].max()) + 1 if t.endswith('.') and full_[b_ - xa:b_ - xa + 14 * sc].any() else 0))
                     for t, (a_, b_) in zip(toks, parts)]
            ol = dict(li=-1 if kind == 'head' else 9999, furn=kind, xr=xa, bs=slope, bi=float(np.median(lows)),
                      words=[dict(text=t, suffix='', x0=a_, x1=b_, subs=[], id=f'{printed}.{kind}{i_}', furn=True) for i_, (t, (a_, b_)) in enumerate(zip(toks, parts))],
                      bbox=(parts[0][0], r0, parts[-1][1], r1), OCR=' '.join(w['text'] for l, w in sorted(cw, key=lambda c: c[1]['box'][0])))
            ol['asc'] = float(max(hts)); ol['desc'] = 0.14 * ol['asc']
            furn.append(ol)

    # ---------------------------------------------------------------- review items
    items = []
    for ol in ols:
        for w in ol['words']:
            final = w['text'] + w.get('suffix', '')
            if w.get('suffix') and len(w['text']) > 1 and w['text'][-1] in ',.;:':
                final = w['text'][:-1].rstrip(NBSP) + w['suffix'] + (NBSP if w['text'][-2] == NBSP else '') + w['text'][-1]
            w['final'] = final
            if w.get('block') and w['block'][1]:
                continue
            Wt, T, A_ = w['W'], w.get('T', ''), w.get('A', '')
            if w.get('block'):
                Wt = ' '.join(o['W'] for o in ol['words'] if o.get('block') and o['block'][0] == w['block'][0])
            cat = w.get('cat')
            if not cat:
                if w.get('extra'):
                    cat = 'extra'
                elif w.get('mark') or w.get('suffix'):
                    cat = 'call'
                elif light(T) != light(Wt):
                    cat = 'W≠T=A' if light(A_).lower() == light(T).lower() else ('T≠W=A' if light(A_) == light(Wt) else 'all≠')
                elif A_ and light(A_) != light(Wt) and noacc(light(A_)).lower() == noacc(light(Wt)).lower() \
                        and ''.join(noacc(c) if c.isupper() else c for c in light(A_)) != ''.join(noacc(c) if c.isupper() else c for c in light(Wt)):
                    cat = 'accent'
            if cat:
                base = float(base_at(ol, w['x0']))
                items.append(dict(id=w['id'], page=printed, cat=cat, T=T, A=A_, W=Wt, final=final,
                                  box=(w['x0'], int(base - ol['asc']) - 8 * sc, w['x1'], int(base + ol['desc']) + 8 * sc), pno=pno))
    left = [(l['li'], wi, w['text'], w['conf'], w['box']) for l in lines for wi, w in enumerate(l['words'])
            if not w.get('used') and re.search(r'[A-Za-zÀ-ÿ0-9]', w['text'])]
    # Word tokens behind the front of this page that found no place on the scan
    here = [k_ for k_ in pool if SUBS[k_].get('page') == pno]
    body_here = [k_ for k_ in here if S[SUBS[k_]['ref']]['kind'] == 'body']
    skipped = []
    holes = []
    if body_here:
        fn_last = {}
        for k_ in here:
            fid = S[SUBS[k_]['ref']].get('fid')
            if fid:
                fn_last[fid] = max(fn_last.get(fid, -1), k_)
        hole = []
        for k_ in [k_ for k_ in pool if min(body_here) <= k_ <= max(body_here)] + [None]:
            sb = SUBS[k_] if k_ is not None else None
            pend = sb is not None and S[sb['ref']]['kind'] == 'fn' and ((S[sb['ref']]['fid'] in fn_last and k_ > fn_last[S[sb['ref']]['fid']])
                                                                       or (S[sb['ref']]['fid'] in nums and S[sb['ref']]['fid'] not in fn_last))
            if sb is not None and not sb['used'] and not sb.get('cont') and not pend:
                hole.append(k_)
            elif hole and (sb is None or sb['used']):
                if len(hole) <= 12:
                    for h in hole:
                        SUBS[h]['skip'] = True
                    skipped.append(' '.join(SUBS[h]['text'] for h in hole))
                else:
                    holes.append(f"{len(hole)} tokens from '{' '.join(SUBS[h]['text'] for h in hole[:6])}'")
                hole = []
    order = lambda o: (0, 0) if o.get('furn') == 'head' else ((2, 0) if o.get('furn') == 'sign' else (1, min([w['subs'][0] for w in o['words'] if w['subs']] or [10**9]), o['bbox'][1]))
    out = sorted(ols + furn, key=order)
    layer = dict(pno=pno, printed=printed, mb=pg.mb, PTx=pg.PTx, PTy=pg.PTy, lines=[
        dict(base=float(o['bi']) + 1, slope=float(o['bs']), xr=float(o['xr']), asc=float(o['asc']), desc=float(o['desc']), furn=o.get('furn'),
             words=[dict(text=w.get('final', w['text']), x0=int(w['x0']), x1=int(w['x1']), nbsp=bool(w.get('nbsp')), id=w['id'],
                         W=(SUBS[w['subs'][0]]['orig'] if w['subs'] else None), cat=w.get('cat') or ('extra' if w.get('extra') else ('call' if w.get('mark') or w.get('suffix') else None))) for w in o['words'] if w['x1'] > w['x0']])
        for o in out])
    na = collections.Counter('unanchored' if not l['anchor'] else (l['anchor'][2] if isinstance(l['anchor'][2], str) else 'anchored') for l in lines)
    print(f'p.{printed}: OCR lines {dict(na)}; words {sum(len(l["words"]) for l in layer["lines"])}; styles {[(round(s["xh"]), round(s["asc"]), round(s["desc"])) for s in st]}; '
          f'footnote calls {nums}; placed by ink {placed}; stray ink {orphans}; review items {len(items)}')
    if strays:
        print('   stray ink near:', ' '.join(strays[:14]))
    for c in carries:
        print(f'   word continued on the next page: {c[0]} | {c[1]} -> {c[2]}')
    if skipped:
        print('   WORD TEXT NOT FOUND ON THE SCAN:', ' | '.join(skipped)[:500])
    for h in holes:
        print('   LARGE GAP IN THE WORD TEXT USED ON THIS PAGE:', h)
    for n_ in notes:
        print('   NOTE:', n_[:300])
    for f in furn:
        print(f'   {f["furn"]}: OCR "{f["OCR"]}" -> {[(w["text"], w["x0"], w["x1"]) for w in f["words"]]}')
    print(f'   OCR tokens without Word text: {len(left)}: ' + ' '.join(f'[{x[2]} c{x[3]} @{x[4][0]},{x[4][1]}-{x[4][2]},{x[4][3]}]' for x in left[:28])[:1500])
    covered_ = lambda a: any(w['x0'] - 5 <= (a[0] + a[2]) / 2 <= w['x1'] + 5 and abs(float(base_at(o, w['x0'])) - o['asc'] / 2 - (a[1] + a[3]) / 2) < o['asc'] for o in ols + furn for w in o['words'])
    old = [a for a in pg.acro if re.match(r'^F[il1]', a[4]) and not covered_(a)]
    if old:
        print('   old-layer words like "Fig." outside the new layer:', [(a[4], [int(v) for v in a[:4]]) for a in old])
    un = [(l['li'], wi, w) for l in lines for wi, w in enumerate(l['words']) if not w.get('used') and (w['box'][2] - w['box'][0]) * (w['box'][3] - w['box'][1]) >= 100 * sc * sc]
    if len(un) >= 4:
        ya, yb = max(0, min(u[2]['box'][1] for u in un) - 120 * sc), min(pg.H, max(u[2]['box'][3] for u in un) + 120 * sc)
        f_ = 1800 / pg.W
        im = pg.rgb.crop((0, ya, pg.W, yb)).resize((1800, int((yb - ya) * f_)), Image.LANCZOS); d = ImageDraw.Draw(im)
        fnt = ImageFont.truetype(SANS, 15)
        for li_, wi_, w in un:
            b_ = [w['box'][0] * f_, (w['box'][1] - ya) * f_, w['box'][2] * f_, (w['box'][3] - ya) * f_]
            d.rectangle(b_, outline=(230, 0, 0)); d.text((b_[0], b_[1] - 16), f'{li_}.{wi_}', font=fnt, fill=(230, 0, 0))
        for gx in range(0, pg.W, 250 * sc):
            d.line([gx * f_, 0, gx * f_, 10], fill=(0, 0, 255)); d.text((gx * f_ + 2, 0), str(gx), font=fnt, fill=(0, 0, 255))
        for gy in range((ya // (250 * sc) + 1) * 250 * sc, yb, 250 * sc):
            d.line([0, (gy - ya) * f_, 10, (gy - ya) * f_], fill=(0, 0, 255)); d.text((12, (gy - ya) * f_ - 8), str(gy), font=fnt, fill=(0, 0, 255))
        im.save(f'{WD}/unused_{printed}.png')
        print(f'   map of {len(un)} OCR tokens without text: unused_{printed}.png {im.size}')
    return dict(layer=layer, items=items, pg=pg)


# ------------------------------------------------------------------ PDF
def write_pdf(layers, out):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont(FONT, FONT_PATH))
    face = pdfmetrics.getFont(FONT).face
    A, D = face.ascent / 1000.0, -face.descent / 1000.0
    miss = sorted({ch for L in layers for l in L['lines'] for w in l['words'] for ch in w['text'] if ord(ch) not in face.charToGlyph})
    if miss:
        print('GLYPHS MISSING IN FONT:', [(c, hex(ord(c))) for c in miss])
    c = canvas.Canvas(WD + '/overlay.pdf', pageCompression=0)
    for L in layers:
        c.setPageSize((L['mb'][2], L['mb'][3]))
        for l in L['lines']:
            ws = l['words']
            if not ws:
                continue
            band = l['asc'] + l['desc']
            gaps = [ws[i + 1]['x0'] - ws[i]['x1'] for i in range(len(ws) - 1)]
            s_px = max(band / (A + D), 1.15 * max([g for g in gaps if g <= 3 * band], default=0))
            size = s_px * L['PTy']
            t = c.beginText(); t.setTextRenderMode(3); t.setFont(FONT, size)
            for i, w in enumerate(ws):
                yb = l['base'] + l['slope'] * (w['x0'] - l['xr']) + (l['desc'] - l['asc']) / 2 + (A - D) / 2 * s_px
                y = L['mb'][3] - yb * L['PTy']
                t.setHorizScale(100.0 * (w['x1'] - w['x0']) * L['PTx'] / pdfmetrics.stringWidth(w['text'], FONT, size))
                t.setTextOrigin(w['x0'] * L['PTx'], y); t.textOut(w['text'])
                if i + 1 < len(ws):
                    sep = NBSP if w.get('nbsp') else ' '
                    gap = (ws[i + 1]['x0'] - w['x1']) * L['PTx']
                    t.setHorizScale(100.0 * max(gap, 0.02) / pdfmetrics.stringWidth(sep, FONT, size))
                    t.setTextOrigin(w['x1'] * L['PTx'], y); t.textOut(sep)
            c.drawText(t)
        c.showPage()
    c.save()
    src, ov, new = pikepdf.open(SRC), pikepdf.open(WD + '/overlay.pdf'), pikepdf.Pdf.new()
    for n, L in enumerate(layers):
        new.pages.append(src.pages[L['pno'] - 1])
        pg = new.pages[-1]
        keep, in_text = [], False
        for operands, op in pikepdf.parse_content_stream(pg):
            o = str(op)
            if o == 'BT':
                in_text = True
            elif o == 'ET':
                in_text = False
            elif not in_text and o not in ('BDC', 'BMC', 'EMC'):
                keep.append((operands, op))
        textops, cur = [], None
        for operands, op in pikepdf.parse_content_stream(ov.pages[n]):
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
        for name, f in ov.pages[n].Resources.Font.items():
            if name in used:
                fonts[name] = new.copy_foreign(f)
        pg.Contents = new.make_stream(pikepdf.unparse_content_stream(keep) + b'\n' + pikepdf.unparse_content_stream(textops))
        pg.Resources.Font = fonts
    new.save(out)


def verify(layers, out):
    for n, L in enumerate(layers, 1):
        exp = [w['text'] for l in L['lines'] for w in l['words']]
        got = subprocess.run(['pdftotext', '-f', str(n), '-l', str(n), out, '-'], capture_output=True, text=True).stdout.replace('\f', '')
        bb = subprocess.run(['pdftotext', '-bbox', '-f', str(n), '-l', str(n), out, '-'], capture_output=True, text=True).stdout
        pw = [(float(a) / L['PTx'], float(b) / L['PTy'], float(c_) / L['PTx'], float(d) / L['PTy'], html.unescape(t))
              for a, b, c_, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', bb)]
        L['poppler'] = pw
        dev, lost = [], 0
        for l in L['lines']:
            for w in l['words']:
                base = l['base'] + l['slope'] * (w['x0'] - l['xr'])
                hit = [e for e in pw if w['x0'] - 2 <= (e[0] + e[2]) / 2 <= w['x1'] + 2 and base - l['asc'] - 4 <= (e[1] + e[3]) / 2 <= base + l['desc'] + 4]
                if hit:
                    dev.append(max(abs(min(e[0] for e in hit) - w['x0']), abs(max(e[2] for e in hit) - w['x1'])) * L['PTx'])
                else:
                    lost += 1
        subprocess.run(['pdftoppm', '-r', '50', '-f', str(L['pno']), '-l', str(L['pno']), '-png', SRC, WD + '/ra'], check=True)
        subprocess.run(['pdftoppm', '-r', '50', '-f', str(n), '-l', str(n), '-png', out, WD + '/rb'], check=True)
        a = np.asarray(Image.open(sorted(glob.glob(WD + '/ra-*.png'))[0]).convert('RGB')).astype(int)
        b = np.asarray(Image.open(sorted(glob.glob(WD + '/rb-*.png'))[0]).convert('RGB')).astype(int)
        for f in glob.glob(WD + '/ra-*.png') + glob.glob(WD + '/rb-*.png'):
            os.remove(f)
        nexp = sum(len(w['text'].split(NBSP)) for w in exp_words(L))
        print(f'p.{L["printed"]}: layer words {len(exp)}; Poppler words {len(pw)} (expected {nexp}); words without Poppler box {lost}; '
              f'max |box - ink| {max(dev) if dev else 0:.2f} pt; render difference {int(np.abs(a - b).max()) if a.shape == b.shape else "SIZE"}')


def exp_words(L):
    return [w for l in L['lines'] for w in l['words']]


# ------------------------------------------------------------------ sheets
def item_sheets(items, pages, cols=3, row_h=84, tile_h=1344):
    f = ImageFont.truetype(SANS, 18); fb = ImageFont.truetype(SANS, 15)
    colw, cw = 1900 // cols, 290
    per = (tile_h // row_h) * cols
    order = ['dec', 'auto-orig', 'auto-abbr', 'W≠T=A', 'all≠', 'T≠W=A', 'accent', 'ink', 'call', 'extra']
    items = sorted(items, key=lambda it: (order.index(it['cat']) if it['cat'] in order else 99, it['page'], it['box'][1], it['box'][0]))
    for old in glob.glob(WD + '/items_*.png'):
        os.remove(old)
    for t0 in range(0, len(items), per):
        im = Image.new('RGB', (1900, tile_h), 'white'); d = ImageDraw.Draw(im)
        for n, it in enumerate(items[t0:t0 + per]):
            x, y = (n % cols) * colw, (n // cols) * row_h
            x0, y0, x1, y1 = it['box']
            cx = (x0 + x1) // 2
            pg = pages[it['pno']]
            hw_ = cw * pg.sc // 2
            crop = pg.rgb.crop((max(0, cx - hw_), max(0, y0), min(pg.W, cx + hw_), y1))
            sc = min(1.0 / pg.sc, (row_h - 6) / crop.height)
            if sc < 1:
                crop = crop.resize((int(crop.width * sc), int(crop.height * sc)), Image.LANCZOS)
            im.paste(crop, (x, y + 2))
            ux0, ux1 = x + (x0 - max(0, cx - hw_)) * sc, x + (x1 - max(0, cx - hw_)) * sc
            d.line([max(x, ux0), y + crop.height + 3, min(x + cw, ux1), y + crop.height + 3], fill=(220, 0, 0), width=2)
            tx = x + cw + 6
            d.text((tx, y + 2), f"{it['id']}  {it['cat']}", font=fb, fill=(120, 120, 120))
            d.text((tx, y + 20), f"T {it['T'][:16]}  A {it['A'][:14]}", font=f, fill=(0, 0, 0))
            d.text((tx, y + 42), 'W ' + show(it['W'])[:28], font=f, fill=(0, 70, 170))
            if it['final'] != it['W']:
                d.text((tx, y + 62), '→ ' + show(it['final'])[:28], font=fb, fill=(200, 0, 0))
            d.line([x, y + row_h - 1, x + colw - 8, y + row_h - 1], fill=(225, 225, 225))
        im.save(f'{WD}/items_{t0 // per:02d}.png')
    print('review items:', len(items), dict(collections.Counter(it['cat'] for it in items)), '-> tiles', (len(items) + per - 1) // per)


def check_sheet(L, pg, special=False):
    k = pg.sc
    dom = collections.Counter(round(l['asc']) for l in L['lines'] if not l.get('furn')).most_common(1)[0][0] if L['lines'] else 0
    f = ImageFont.truetype(FONT_PATH, 28 * k); fs = ImageFont.truetype(SANS, 22 * k)
    xs = [w[q] for l in L['lines'] for w in l['words'] for q in ('x0', 'x1')] or [0, pg.W]
    X0, X1 = max(0, min(xs) - 40 * k), min(pg.W, max(xs) + 40 * k)
    head = Image.new('RGB', (X1 - X0, 40 * k), 'white')
    ImageDraw.Draw(head).text((8 * k, 6 * k), f'p. {L["printed"]}: scan lines with the word boxes reported by Poppler; below each line the layer text.  ~ = no-break space', font=fs, fill=(0, 0, 0))
    rows = [head]
    for l in sorted(L['lines'], key=lambda l: (round(l['base'] / (20 * k)), l['words'][0]['x0'] if l['words'] else 0)):
        if not l['words'] or (special and (l.get('furn') or not (abs(l['asc'] - dom) > 2 or any(w.get('cat') in ('extra', 'call', 'ink') for w in l['words'])))):
            continue
        b = [l['base'] + l['slope'] * (x - l['xr']) for x in (l['words'][0]['x0'], l['words'][-1]['x1'])]
        top, bot = int(min(b) - l['asc']) - 16 * k, int(max(b) + l['desc']) + 16 * k
        xa, xb = l['words'][0]['x0'] - 30 * k, l['words'][-1]['x1'] + 30 * k
        strip = pg.rgb.crop((X0, top, X1, bot)); d = ImageDraw.Draw(strip)
        n = 0
        for e in L.get('poppler', []):
            if min(b) - l['asc'] - 2 * k < (e[1] + e[3]) / 2 < max(b) + l['desc'] + 2 * k and xa <= (e[0] + e[2]) / 2 <= xb:
                d.rectangle([e[0] - X0, e[1] - top, e[2] - X0, e[3] - top], outline=(0, 90, 200) if n % 2 == 0 else (210, 80, 0), width=2 * k); n += 1
        row = Image.new('RGB', (X1 - X0, 46 * k), 'white'); d2 = ImageDraw.Draw(row)
        for j, w in enumerate(l['words']):
            d2.text((w['x0'] - X0, 5 * k), show(w['text']), font=f, fill=(0, 70, 170) if j % 2 == 0 else (170, 60, 0))
        rows += [strip, row]
    sheet = Image.new('RGB', (X1 - X0, sum(r.height for r in rows)), 'white'); y = 0
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height
    return sheet if k == 1 else sheet.resize((sheet.width // k, sheet.height // k), Image.LANCZOS)


def main():
    prepare()
    DEC = dict(TEXT={}, EXTRA={}, EXTRABOX={}, NOAUTO=set())
    if os.path.exists(WD + '/decisions.py'):
        ns = {}
        exec(open(WD + '/decisions.py', encoding='utf-8').read(), ns)
        DEC.update({k: ns[k] for k in DEC if k in ns})
    S, SUBS = build_stream()
    end1 = next(s['idx'] for s in S if s['text'] == 'soigneusement')
    for sb in SUBS:
        if sb['ref'] <= end1:
            sb['used'] = True; sb['page'] = 1
    FN, res = {}, {}
    for pno in PAGES:
        res[pno] = process_page(pno, S, SUBS, DEC, FN)
    json.dump([(FIRST_PRINTED + sb['page'] - 1, S[sb['ref']]['raw']) for sb in SUBS if sb.get('page') and sb['part'] == 0 and '-' in S[sb['ref']]['raw']],
              open(WD + '/hyphenminus.json', 'w'), ensure_ascii=False)
    p1 = json.load(open('/home/claude/pilot/layer_p1.json'))
    layers = [dict(pno=1, printed=445, mb=[0, 0, 659.04, 823.44], PTx=0.24, PTy=0.24, lines=[
        dict(base=l['baseline_px'], slope=l['slope'], xr=l['bx0'], asc=l['asc'], desc=l['desc'],
             words=[dict(text=w['text'], x0=w['x0'], x1=w['x1']) for w in l['words']]) for l in p1])]
    layers += [res[p]['layer'] for p in PAGES]
    out = WD + '/Fol_1872_p445-455.pdf'
    write_pdf(layers, out)
    verify(layers, out)
    items = [it for p in PAGES for it in res[p]['items']]
    item_sheets(items, {p: res[p]['pg'] for p in PAGES})
    json.dump([it for it in items], open(WD + '/items.json', 'w'), ensure_ascii=False, indent=0)
    for L in layers[1:]:
        check_sheet(L, res[L['pno']]['pg']).save(f'{WD}/check_{L["printed"]}.png')
        check_sheet(L, res[L['pno']]['pg'], special=True).save(f'{WD}/special_{L["printed"]}.png')
    json.dump([{k: v for k, v in L.items() if k != 'poppler'} for L in layers], open(WD + '/layers.json', 'w'), ensure_ascii=False)
    # deviations of the layer from the Word text
    with open(WD + '/deviations.tsv', 'w', encoding='utf-8') as fh:
        for L in layers[1:]:
            for l in L['lines']:
                for w in l['words']:
                    if w.get('cat') in ('dec', 'auto-orig', 'auto-abbr') or (w.get('cat') and str(w['cat']).startswith(('orig', 'docx'))):
                        fh.write(f"{L['printed']}\t{w['id']}\t{w['cat']}\t{show(w['W'] or '')}\t{show(w['text'])}\n")


if __name__ == '__main__':
    main()
