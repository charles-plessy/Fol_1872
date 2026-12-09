import sys, json, copy, numpy as np
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch, seltest
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from labels import LABELS, FIX, CLIP, BOX, SKIP
from snap import snap_label, PNO
pdfmetrics.registerFont(TTFont(batch.FONT, batch.FONT_PATH))
face = pdfmetrics.getFont(batch.FONT).face
A, D = face.ascent / 1000.0, -face.descent / 1000.0
BASE = json.load(open('/home/claude/batch/layers.json'))
FIG = {450: [dict(figs=[(49, 1), (48, 2)], legend=[43, 44]), dict(figs=[(50, 3)], legend=[45, 46, 47])],
       452: [dict(figs=[(33, 4)], legend=[34, 35])], 454: [dict(figs=[(34, 5)], legend=[20])]}

def clip_box(ink, c):
    x0, y0, x1, y1 = c
    win = ink[y0:y1, x0:x1]
    lab, n = ndimage.label(win, structure=np.ones((3, 3)))
    keep = np.zeros_like(win)
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = sl
        if not (ys.start == 0 or xs.start == 0 or ys.stop == win.shape[0] or xs.stop == win.shape[1]):
            keep |= lab == k
    if keep.sum() < 40: keep = win
    if not keep.any(): return list(c)
    yy, xx = np.nonzero(keep)
    return [int(x0 + xx.min()), int(y0 + yy.min()), int(x0 + xx.max() + 1), int(y0 + yy.max() + 1)]

def letters(pr, pg):
    out = []
    for i, (txt, cx, cy, fig) in enumerate(LABELS[pr]):
        lid = f'{pr}.{i}'
        if lid in SKIP: continue
        b = list(BOX[lid]) if lid in BOX else clip_box(pg.ink, CLIP[lid]) if lid in CLIP else snap_label(pg.ink, cx, cy)
        assert b, lid
        out.append(dict(id=lid, text=FIX.get(lid, txt), fig=fig, box=[int(v) for v in b]))
    return out

def shrink(l, s):
    band = s * (A + D)
    c = l['asc'] / 2 if l['role'] == 'figletter' else 0.31 * l['asc']
    l2 = dict(l); l2['asc'], l2['desc'] = c + band / 2, band / 2 - c
    ws = [dict(w) for w in l['words']]; g = 0.8 * s
    for a, b in zip(ws, ws[1:]):
        gap = b['x0'] - a['x1']
        if gap > g:
            a['x1'] += (gap - g) / 2; b['x0'] -= (gap - g) / 2
    l2['words'] = ws
    return l2

def rebuild(L, labs, small):
    pr = L['printed']; sc = 2 if L['PTx'] < 0.2 else 1
    lines = L['lines']
    for i, l in enumerate(lines): l['src'] = i
    groups = FIG.get(pr, [])
    figidx = {i for g in groups for i, _ in g['figs']} | {i for g in groups for i in g['legend']}
    head = [l for l in lines if l['words'] and l.get('furn') == 'head']; sign = [l for l in lines if l['words'] and l.get('furn') == 'sign']
    main = [l for i, l in enumerate(lines) if l['words'] and not l.get('furn') and i not in figidx]
    isf = lambda l: l.get('isfoot', l['asc'] / sc < 34)
    body = [l for l in main if not isf(l)]; foot = [l for l in main if isf(l)]
    for ls, r in ((head, 'head'), (sign, 'sign'), (body, 'body'), (foot, 'foot')):
        for l in ls: l['role'] = r
    figs = []
    for g in groups:
        for li, fno in g['figs']:
            lines[li]['role'] = 'fignum'; figs.append(lines[li])
            for lb in sorted([x for x in labs if x['fig'] == fno], key=lambda x: (round((x['box'][1] + x['box'][3]) / 2 / (45 * sc)), x['box'][0])):
                x0, y0, x1, y1 = lb['box']
                figs.append(dict(base=y1, slope=0.0, xr=x0, asc=y1 - y0, desc=0, furn=None, role='figletter', fig=fno, src=None,
                                 words=[dict(text=lb['text'], x0=x0, x1=x1, nbsp=False, id=lb['id'], W=None, cat='figletter')]))
        for li in g['legend']:
            lines[li]['role'] = 'legend'; figs.append(lines[li])
    if small and figs:
        figs = [shrink(l, 0.36 * min((l['asc'] + l['desc']) / (A + D) for l in main)) for l in figs]
    info = f'p.{pr}: body {len(body)} lines, footnote {len(foot)} lines'
    if body and foot:
        info += ', footnotes below body: ' + str(min(l['base'] for l in foot) > max(l['base'] for l in body))
        info += ', moved after body: ' + str(sum(1 for l in foot if any(b['src'] > l['src'] for b in body))) + ' lines'
    L2 = dict(L); L2['lines'] = head + body + foot + figs + sign
    return L2, info

def cw(ch): return pdfmetrics.stringWidth(ch, batch.FONT, 1000)
def nt(w): return w / 2 if w < 400 else w / 4 if w < 700 else w / 5 if w < 800 else w / 6

def line_size(l):
    ws = l['words']; band = l['asc'] + l['desc']
    gaps = [ws[i + 1]['x0'] - ws[i]['x1'] for i in range(len(ws) - 1)]
    return gaps, max(band / (A + D), 1.15 * max([g for g in gaps if g <= 3 * band], default=0))

def gap_need(a, b, s_px, k=0.2):
    """Smallest gap (px) read as a space: 0.2 em (Poppler -raw needs 0.16), and 1.25 x the threshold of PDFium, which ignores the space glyph."""
    wa, wb = cw(a['text'].replace(batch.NBSP, ' ')[-1]), cw(b['text'].replace(batch.NBSP, ' ')[0])
    wide = a if wa >= wb else b
    tz = (wide['x1'] - wide['x0']) / pdfmetrics.stringWidth(wide['text'], batch.FONT, s_px)
    return max(k * s_px, 1.25 * nt(max(wa, wb)) / 1000 * s_px * tz)

def fix_gaps(L):
    n = 0
    for l in L['lines']:
        ws = l['words']
        if len(ws) < 2: continue
        gaps, s_px = line_size(l)
        for i, g in enumerate(gaps):
            a, b = ws[i], ws[i + 1]; need = gap_need(a, b, s_px)
            if g < need:
                d = need - g; la, lb = a['x1'] - a['x0'], b['x1'] - b['x0']
                ta = min(d * la / (la + lb), 0.35 * la); tb = min(d - ta, 0.35 * lb)
                a['x1'] -= ta; b['x0'] += tb; n += 1
    return n

def diag(pdf, layers):
    for L in layers:
        O = set(seltest.toks(seltest.x_pdfium(pdf, L['printed'] - 444)))
        for l in L['lines']:
            ws = l['words']
            if len(ws) < 2: continue
            gaps, s_px = line_size(l)
            for a, b, g in zip(ws, ws[1:], gaps):
                if (a['text'] + b['text']) in O:
                    print(f"  PDFium glues p.{L['printed']} {a['text']}|{b['text']}: gap {g:.1f} px, font {s_px:.1f} px, gap/font {g / s_px:.2f}, needed {gap_need(a, b, s_px):.1f} px")

def write_pdf2(layers, out):
    """As batch.write_pdf, but the space after a word is written in the same text object as the word and stretched to the gap with Tw."""
    import pikepdf
    from reportlab.pdfgen import canvas
    FONT, NBSP, OV = batch.FONT, batch.NBSP, '/home/claude/fig/overlay.pdf'
    c = canvas.Canvas(OV, pageCompression=0)
    for L in layers:
        c.setPageSize((L['mb'][2], L['mb'][3]))
        for l in L['lines']:
            ws = l['words']
            if not ws: continue
            band = l['asc'] + l['desc']
            gaps = [ws[i + 1]['x0'] - ws[i]['x1'] for i in range(len(ws) - 1)]
            s_px = max(band / (A + D), 1.15 * max([g for g in gaps if g <= 3 * band], default=0))
            size = s_px * L['PTy']; sw = pdfmetrics.stringWidth(' ', FONT, size)
            t = c.beginText(); t.setTextRenderMode(3); t.setFont(FONT, size)
            for i, w in enumerate(ws):
                yb = l['base'] + l['slope'] * (w['x0'] - l['xr']) + (l['desc'] - l['asc']) / 2 + (A - D) / 2 * s_px
                tz = (w['x1'] - w['x0']) * L['PTx'] / pdfmetrics.stringWidth(w['text'], FONT, size)
                t.setHorizScale(100.0 * tz); t.setTextOrigin(w['x0'] * L['PTx'], L['mb'][3] - yb * L['PTy'])
                if i + 1 < len(ws) and NBSP not in w['text'] and ' ' not in w['text']:
                    gap = max((ws[i + 1]['x0'] - w['x1']) * L['PTx'], 0.02)
                    t.setWordSpace(gap / tz - sw); t.textOut(w['text'] + (NBSP if w.get('nbsp') else ' '))
                else:
                    t.setWordSpace(0); t.textOut(w['text'])
                    assert i + 1 == len(ws), w['text']
            c.drawText(t)
        c.showPage()
    c.save()
    src, ov, new = pikepdf.open(batch.SRC), pikepdf.open(OV), pikepdf.Pdf.new()
    for n, L in enumerate(layers):
        new.pages.append(src.pages[L['pno'] - 1])
        pg = new.pages[-1]
        keep, in_text = [], False
        for operands, op in pikepdf.parse_content_stream(pg):
            o = str(op)
            if o == 'BT': in_text = True
            elif o == 'ET': in_text = False
            elif not in_text and o not in ('BDC', 'BMC', 'EMC'): keep.append((operands, op))
        textops, cur = [], None
        for operands, op in pikepdf.parse_content_stream(ov.pages[n]):
            o = str(op)
            if o == 'BT': cur = []
            if cur is not None:
                cur.append((operands, op))
                if o == 'ET':
                    if any(str(x[1]) in ('Tj', 'TJ') for x in cur): textops += cur
                    cur = None
        used = {str(operands[0]) for operands, op in textops if str(op) == 'Tf'}
        fonts = pikepdf.Dictionary()
        for name, f in ov.pages[n].Resources.Font.items():
            if name in used: fonts[name] = new.copy_foreign(f)
        pg.Contents = new.make_stream(pikepdf.unparse_content_stream(keep) + b'\n' + pikepdf.unparse_content_stream(textops))
        pg.Resources.Font = fonts
    new.save(out)

if __name__ == '__main__':
    import re, html, subprocess
    LABS = json.load(open('/home/claude/fig/letters.json')); LABS = {int(k): v for k, v in LABS.items()}
    for name, small in (('A', False), ('B', True)):
        layers, ng = [], 0
        for L0 in BASE:
            L = copy.deepcopy(L0)
            if L['printed'] != 445: L, info = rebuild(L, LABS.get(L['printed'], []), small)
            ng += fix_gaps(L); layers.append(L)
        out = f'/home/claude/fig/pilot_{name}.pdf'
        batch.write_pdf(layers, out)
        json.dump(layers, open(f'/home/claude/fig/pilot_{name}.json', 'w'), ensure_ascii=False)
        print('word gaps widened:', ng)
        seltest.report(out, layers, f'VARIANT {name}')
        diag(out, layers)
        batch.verify(copy.deepcopy(layers), out)
    # word boxes of variant B as Poppler reports them, on the figure of p. 452
    L = next(x for x in layers if x['printed'] == 452); x0, y0, x1, y1 = 2960, 3120, 4600, 5400; s = 0.69
    bb = subprocess.run(['pdftotext', '-bbox', '-f', '8', '-l', '8', out, '-'], capture_output=True, text=True).stdout
    im = Image.open('/home/claude/batch/p08.jpg').convert('RGB').crop((x0, y0, x1, y1))
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS).convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for a, b, c_, e, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', bb):
        r = [(float(a) / L['PTx'] - x0) * s, (float(b) / L['PTy'] - y0) * s, (float(c_) / L['PTx'] - x0) * s, (float(e) / L['PTy'] - y0) * s]
        if r[2] > 0 and r[3] > 0 and r[0] < im.width and r[1] < im.height: d.rectangle(r, fill=(0, 90, 255, 70), outline=(0, 0, 200, 200))
    Image.alpha_composite(im, ov).convert('RGB').save('/home/claude/fig/boxes_B_452.png')
