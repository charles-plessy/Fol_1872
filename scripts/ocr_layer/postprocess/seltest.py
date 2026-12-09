#!/usr/bin/env python3
"""Order of extracted text and result of mouse selections, per PDF engine, for the text layer of Fol 1872."""
import sys, os, re, html, json, subprocess, ctypes, difflib, unicodedata
import pymupdf, pypdfium2 as pdfium
NBSP = ' '
FIGLINES = {450: set(range(43, 51)), 452: {33, 34, 35}, 454: {20, 34}}      # legends and figure numbers in the layer delivered first
DRAGS = {450: [('lines beside Figs 1-2', 4, 27), ('lines beside Fig. 3', 28, 42)], 452: [('lines beside Fig. 4', 15, 32)], 454: [('lines beside Fig. 5', 1, 16)]}

def toks(text):
    t = unicodedata.normalize('NFC', text).replace('￾', '').replace('\x02', '').replace(NBSP, ' ').replace('\f', ' ').split()
    out, i = [], 0
    while i < len(t):
        w = t[i]
        while w.endswith('-') and i + 1 < len(t) and t[i + 1][:1].islower():
            i += 1; w = w[:-1] + t[i]
        out.append(w); i += 1
    return out

class Ref:
    def __init__(self, layers):
        self.P = {}
        for L in layers:
            pr = L['printed']
            main, letters, figt = [], [], []
            for i, l in enumerate(L['lines']):
                if not l['words']: continue
                r = l.get('role') or (l['furn'] if l.get('furn') in ('head', 'sign') else 'fig' if i in FIGLINES.get(pr, ()) else 'body')
                if r in ('body', 'foot'): main.append((l['src'] if 'role' in l else i, l))
                elif r == 'figletter': letters.append(l)
                if r in ('fignum', 'figletter', 'legend', 'fig'): figt += [w['text'] for w in l['words']]
            self.P[pr] = dict(L=L, main=main, letters=letters, figt=toks(' '.join(figt)))
    def span(self, pr, a, b):
        m = self.P[pr]['main']
        ia, ib = [next(k for k, (s, l) in enumerate(m) if s == v) for v in (a, b)]
        return [l for s, l in m[ia:ib + 1]]
    def text(self, lines): return toks(' '.join(w['text'] for l in lines for w in l['words']))
    def point(self, pr, l, end):
        L = self.P[pr]['L']; w = l['words'][-1 if end else 0]
        x = w['x1'] - 1.0 if end else w['x0'] + 1.0
        return x * L['PTx'], (l['base'] + l['slope'] * (x - l['xr']) - 0.3 * l['asc']) * L['PTy']

def compare(M, O):
    ops = difflib.SequenceMatcher(None, M, O, autojunk=False).get_opcodes()
    eq = [o for o in ops if o[0] == 'equal']
    if not eq: return len(O), len(M), O[:8]
    j0, j1 = eq[0][3], eq[-1][4]
    foreign, missing, ft = 0, 0, []
    for tag, i1, i2, k1, k2 in ops:
        if tag in ('replace', 'insert') and k1 >= j0 and k2 <= j1:
            foreign += k2 - k1; ft += O[k1:k2]
        if tag in ('replace', 'delete'):
            missing += i2 - i1
    return foreign, missing, ft

def x_poppler(pdf, n, *opt): return subprocess.run(['pdftotext', *opt, '-f', str(n), '-l', str(n), pdf, '-'], capture_output=True, text=True).stdout
def x_mupdf(pdf, n): return pymupdf.open(pdf)[n - 1].get_text('text')
def x_pdfium(pdf, n): return pdfium.PdfDocument(pdf)[n - 1].get_textpage().get_text_range()
def x_pdfminer(pdf, n):
    from pdfminer.high_level import extract_text
    return extract_text(pdf, page_numbers=[n - 1])
def x_pypdf(pdf, n):
    from pypdf import PdfReader
    return PdfReader(pdf).pages[n - 1].extract_text()
_pj = {}
def x_pdfjs(pdf, n):
    if pdf not in _pj:
        r = subprocess.run(['node', '/home/claude/fig/pj_items.mjs', pdf] + [str(k) for k in range(1, pymupdf.open(pdf).page_count + 1)], capture_output=True, text=True)
        _pj[pdf] = json.loads(r.stdout) if r.stdout.strip() else {}
    return _pj[pdf].get(str(n), '')
EXTRACT = [('Poppler pdftotext', lambda p, n: x_poppler(p, n)), ('Poppler pdftotext -raw', lambda p, n: x_poppler(p, n, '-raw')),
           ('Poppler pdftotext -layout', lambda p, n: x_poppler(p, n, '-layout')), ('pdfminer.six', x_pdfminer), ('MuPDF', x_mupdf),
           ('PDFium', x_pdfium), ('pdf.js', x_pdfjs), ('pypdf', x_pypdf)]

def s_pdfium(pdf, n, a, b, L):
    tp = pdfium.PdfDocument(pdf)[n - 1].get_textpage(); H = L['mb'][3]
    i0, i1 = tp.get_index(a[0], H - a[1], 20, 20), tp.get_index(b[0], H - b[1], 20, 20)
    if i0 is None or i1 is None or i0 < 0 or i1 < 0: return 'NO-CHAR-AT-POINT'
    i0, i1 = min(i0, i1), max(i0, i1)
    return tp.get_text_range(i0, i1 - i0 + 1)
def s_mupdf(pdf, n, a, b, L):
    pg = pymupdf.open(pdf)[n - 1]; ox, oy = pg.cropbox_position
    return pg.get_textpage().extractSelection(pymupdf.Point(a[0] - ox, a[1] - oy), pymupdf.Point(b[0] - ox, b[1] - oy))
class Rect(ctypes.Structure):
    _fields_ = [(k, ctypes.c_double) for k in ('x1', 'y1', 'x2', 'y2')]
_g = None
def s_poppler(pdf, n, a, b, L):
    global _g
    if _g is None:
        _g = ctypes.CDLL('libpoppler-glib.so.8')
        _g.poppler_document_new_from_file.restype = ctypes.c_void_p
        _g.poppler_document_new_from_file.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p]
        _g.poppler_document_get_page.restype = ctypes.c_void_p
        _g.poppler_document_get_page.argtypes = [ctypes.c_void_p, ctypes.c_int]
        _g.poppler_page_get_selected_text.restype = ctypes.c_void_p
        _g.poppler_page_get_selected_text.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Rect)]
    doc = _g.poppler_document_new_from_file(('file://' + os.path.abspath(pdf)).encode(), None, None)
    pg = _g.poppler_document_get_page(doc, n - 1)
    ox, oy = pymupdf.open(pdf)[n - 1].cropbox_position
    r = Rect(a[0] - ox, a[1] - oy, b[0] - ox, b[1] - oy)
    p = _g.poppler_page_get_selected_text(pg, 0, ctypes.byref(r))
    return ctypes.string_at(p).decode('utf-8', 'replace') if p else ''
SELECT = [('PDFium', s_pdfium), ('MuPDF', s_mupdf), ('Poppler-glib', s_poppler)]

def labels_found(pdf, ref):
    tot = pop = mu = pf = 0
    for pr, P in ref.P.items():
        if not P['letters']: continue
        L = P['L']; n = pr - 444
        bb = subprocess.run(['pdftotext', '-bbox', '-f', str(n), '-l', str(n), pdf, '-'], capture_output=True, text=True).stdout
        pw = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in
              re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', bb)]
        pg = pymupdf.open(pdf)[n - 1]; ox, oy = pg.cropbox_position
        mw = [(w[0] + ox, w[1] + oy, w[2] + ox, w[3] + oy, w[4]) for w in pg.get_text('words')]
        tp = pdfium.PdfDocument(pdf)[n - 1].get_textpage()
        for l in P['letters']:
            w = l['words'][0]; t = unicodedata.normalize('NFC', w['text']); tot += 1
            xc, yc = (w['x0'] + w['x1']) / 2 * L['PTx'], (l['base'] + (l['desc'] - l['asc']) / 2) * L['PTy']
            ok = lambda e: e[0] - 1 <= xc <= e[2] + 1 and e[1] - 1 <= yc <= e[3] + 1 and unicodedata.normalize('NFC', e[4]) == t
            pop += any(ok(e) for e in pw); mu += any(ok(e) for e in mw)
            i = tp.get_index(xc, L['mb'][3] - yc, 2, 2)
            pf += bool(i is not None and i >= 0 and tp.get_text_range(i, 1) in t)
    return f'figure letters found at their place with their text: Poppler {pop}/{tot}, MuPDF {mu}/{tot}, PDFium {pf}/{tot}'

def report(pdf, layers, title, verbose=True):
    ref = Ref(layers); pages = sorted(ref.P)
    print(f'===== {title}: {pdf}')
    print('ORDER OF EXTRACTED TEXT (foreign tokens inside the main text / main-text tokens not found in order)')
    for name, fn in EXTRACT:
        row, notes = [], []
        for pr in pages:
            try:
                f, m, ft = compare(ref.text([l for s, l in ref.P[pr]['main']]), toks(fn(pdf, pr - 444)))
            except Exception as e:
                f, m, ft = -1, -1, [repr(e)[:60]]
            row.append(f'{f}/{m}')
            if (f or m) and verbose: notes.append(f'      p.{pr}: ' + ' '.join(ft[:12]))
        print(f'  {name:26s}' + ' '.join(f'{pr}:{v:6s}' for pr, v in zip(pages, row)))
        if notes: print('\n'.join(notes[:5]))
    from collections import Counter
    print('FIGURE TEXT (tokens of figure numbers, letters and legends found as separate tokens / expected), pages 450, 452, 454')
    for name, fn in EXTRACT:
        out = []
        for pr in (450, 452, 454):
            O = Counter(toks(fn(pdf, pr - 444))) - Counter(ref.text([l for s_, l in ref.P[pr]['main']])); F = Counter(ref.P[pr]['figt'])
            out.append(f'{sum((O & F).values())}/{sum(F.values())}' + ('' if not (F - O) else ' lacking: ' + ' '.join(list((F - O).elements())[:6])))
        print(f'  {name:26s}' + '; '.join(out))
    print('MOUSE SELECTION (tokens selected that are not expected / expected tokens not selected)')
    for pr in (450, 452, 454):
        m = ref.P[pr]['main']
        for label, a, b in [('all main text of the page', m[0][0], m[-1][0])] + DRAGS[pr]:
            lines = ref.span(pr, a, b); exp = ref.text(lines); out = []
            for name, fn in SELECT:
                try:
                    got = toks(fn(pdf, pr - 444, ref.point(pr, lines[0], False), ref.point(pr, lines[-1], True), ref.P[pr]['L']))
                    ops = difflib.SequenceMatcher(None, exp, got, autojunk=False).get_opcodes()
                    extra = [t for tag, i1, i2, k1, k2 in ops if tag in ('replace', 'insert') for t in got[k1:k2]]
                    miss = sum(i2 - i1 for tag, i1, i2, k1, k2 in ops if tag in ('replace', 'delete'))
                    out.append(f'{name} {len(extra)}/{miss}' + (' [' + ' '.join(extra[:9]) + ']' if extra and verbose else ''))
                except Exception as e:
                    out.append(f'{name} ERROR {e!r}'[:90])
            print(f'  p.{pr} {label:25s} ({len(exp)} tokens): ' + '; '.join(out))
    if any(P['letters'] for P in ref.P.values()): print('  ' + labels_found(pdf, ref))
