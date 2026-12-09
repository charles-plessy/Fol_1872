"""Batch 2 (printed pp. 456-465): layers of the pipeline -> manual lines for Fig. 6 -> geometry rules v3 -> tests -> files."""
import sys, json, copy, re, html, subprocess, difflib
import numpy as np
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch, seltest, pilot, v3
from PIL import Image, ImageDraw
WD2 = '/home/claude/batch2'; batch.WD = WD2
BASE2 = json.load(open(WD2 + '/layers.json')); OLD = json.load(open('/home/claude/batch/layers.json'))
diff = [a['printed'] for a, b in zip(OLD, BASE2) if json.dumps(a['lines'], sort_keys=True) != json.dumps(b['lines'], sort_keys=True)]
print('pages 445-455 whose pipeline output changed since the first run:', diff)

def text_rows(ink, x0, y0, x1, y1, n):
    prof = ink[y0:y1, x0:x1].sum(axis=1).astype(float); ys = np.nonzero(prof > 0)[0]; top, bot = int(ys.min()), int(ys.max()) + 1
    rows, s = [], None
    for y in range(top, bot + 1):
        v = y < bot and prof[y] > 0
        if v and s is None: s = y
        if not v and s is not None:
            if y - s >= 10: rows.append([s, y])
            s = None
    if len(rows) != n:
        sm = np.convolve(prof, np.ones(5) / 5, mode='same'); cuts = []
        for y in sorted(range(top + 25, bot - 25), key=lambda y: sm[y]):
            if all(abs(y - c) >= 40 for c in cuts): cuts.append(y)
            if len(cuts) == n - 1: break
        e = [top] + sorted(cuts) + [bot]; rows = [[a, b] for a, b in zip(e, e[1:])]
    return [(y0 + a, y0 + b) for a, b in rows]

def manual_line(ink, x0, x1, ya, yb, words):
    sub = ink[ya:yb, x0:x1]; prof = sub.sum(axis=1); ys = np.nonzero(prof > 0)[0]; top, bot = ya + int(ys.min()), ya + int(ys.max()) + 1
    base = ya + int(np.nonzero(prof >= 0.35 * prof.max())[0].max()) + 1
    cols = sub.any(axis=0); runs, s = [], None
    for x in range(len(cols) + 1):
        v = x < len(cols) and cols[x]
        if v and s is None: s = x
        if not v and s is not None: runs.append((s, x)); s = None
    cut = sorted(sorted(range(len(runs) - 1), key=lambda i: runs[i + 1][0] - runs[i][1], reverse=True)[:len(words) - 1])
    groups, a = [], 0
    for c in cut + [len(runs) - 1]:
        groups.append((runs[a][0], runs[c][1])); a = c + 1
    return dict(base=float(base), slope=0.0, xr=float(x0 + groups[0][0]), asc=float(base - top), desc=float(max(bot - base, 1)), furn=None,
                words=[dict(text=t, x0=int(x0 + g0), x1=int(x0 + g1), nbsp=False, id=None, W=None, cat='manual') for t, (g0, g1) in zip(words, groups)])

# p. 459: number and legend of Fig. 6 (no letters in the drawing)
pg = batch.Page(15); L459 = next(x for x in BASE2 if x['printed'] == 459); n0 = len(L459['lines'])
L459['lines'].append(manual_line(pg.ink, 1270, 1520, 2835, 2950, ['Fig. 6.']))
legend = [['Oikopleura', 'rufescens.'], ['Exemplaire', 'jeune ;', 'une', 'por-'], ['tion', 'des', 'organes', 'génitaux.']]
for (ya, yb), ws in zip(text_rows(pg.ink, 940, 3440, 1785, 3690, 3), legend):
    L459['lines'].append(manual_line(pg.ink, 940, 1785, ya, yb, ws))
for l in L459['lines'][n0:]:
    print('   manual line: y %d asc %d desc %d | ' % (l['base'], l['asc'], l['desc']) + ' '.join(f"{w['text']}[{w['x0']}-{w['x1']}]" for w in l['words']))
pilot.FIG[459] = [dict(figs=[(n0, 6)], legend=[n0 + 1, n0 + 2, n0 + 3])]
# p. 461: the signature number without the speck that follows it
for l in next(x for x in BASE2 if x['printed'] == 461)['lines']:
    if l.get('furn') == 'sign': print('   signature 59 box', l['words'][-1]['x0'], l['words'][-1]['x1'], '-> x1 1855'); l['words'][-1]['x1'] = 1855
# small-type lines above the last line of body size belong to the body (sub-heading of p. 461), not to the footnotes
for L in BASE2:
    if L['printed'] == 445: continue
    sc = 2 if L['PTx'] < 0.2 else 1; figidx = {i for g in pilot.FIG.get(L['printed'], []) for i in [k for k, _ in g['figs']] + g['legend']}
    main = [l for i, l in enumerate(L['lines']) if l['words'] and not l.get('furn') and i not in figidx]
    yb = max(l['base'] for l in main if l['asc'] / sc >= 34)
    for l in main:
        if l['asc'] / sc < 34 and l['base'] < yb:
            print(f"   p.{L['printed']}: small-type line kept in the body: {' '.join(w['text'] for w in l['words'])[:50]}"); l['asc'] = 34.01 * sc
pilot.BASE = BASE2
v3.PAGE_END_MARK = '\u200b'
layers, out = v3.build('b2', {452: {15}})
v3.poppler_tests(layers, out)

def fig_page_tests(pr, beside):
    L = next(x for x in layers if x['printed'] == pr); n = pr - 444
    main = [l for l in L['lines'] if l.get('role') in ('body', 'foot')]; bysrc = {l['src']: l for l in main}
    x = subprocess.run(['pdftotext', '-bbox-layout', '-f', str(n), '-l', str(n), out, '-'], capture_output=True, text=True).stdout
    desc = []
    for fi, flow in enumerate(re.findall(r'<flow>(.*?)</flow>', x, flags=re.S)):
        for m in re.finditer(r'<block [^>]*>(.*?)</block>', flow, flags=re.S):
            nw = len(re.findall(r'<word', m.group(1))); desc.append(f'f{fi}:{m.group(1).count("<line ")}l/{nw}w' if nw > 2 else '.')
    print(f'  p.{pr} Poppler blocks in reading order: ' + ' '.join(desc))
    for name, a, b in [('all main text', main[0]['src'], main[-1]['src']), ('lines beside the figure', *beside), ('from 3 lines above to 3 lines below the figure', beside[0] - 3, beside[1] + 3)]:
        ls = main[main.index(bysrc[a]):main.index(bysrc[b]) + 1]; exp = seltest.toks(' '.join(w['text'] for l in ls for w in l['words'])); res = []
        for eng, fn in seltest.SELECT:
            got = seltest.toks(fn(out, n, v3.pt(L, ls[0], ls[0]['words'][0], False), v3.pt(L, ls[-1], ls[-1]['words'][-1], True), L))
            ops = difflib.SequenceMatcher(None, exp, got, autojunk=False).get_opcodes()
            res.append(f"{eng} {sum(k2 - k1 for t, i1, i2, k1, k2 in ops if t in ('replace', 'insert'))}/{sum(i2 - i1 for t, i1, i2, k1, k2 in ops if t in ('replace', 'delete'))}")
        print(f'     drag {name} ({len(exp)} tokens): ' + '; '.join(res))
    leg = [l for l in L['lines'] if l.get('role') == 'legend']; fn_ = [l for l in L['lines'] if l.get('role') == 'fignum']
    e, m, ex = v3.drag(out, L, leg[0], leg[-1], seltest.toks(' '.join(w['text'] for l in leg for w in l['words'])))
    e2, m2, ex2 = v3.drag(out, L, fn_[0], fn_[0], seltest.toks(fn_[0]['words'][0]['text']))
    print(f'     Poppler drag over the legend: {e}/{m} {ex[:6]}; over the figure number: {e2}/{m2}')
fig_page_tests(459, (13, 20))
seltest.report(out, layers, 'PAGES 445-465', verbose=False)
pilot.diag(out, layers)
batch.verify(copy.deepcopy(layers), out)
import pikepdf
src = pikepdf.open(out); dst = pikepdf.Pdf.new()
for i in range(11, 21): dst.pages.append(src.pages[i])
dst.save('/home/claude/fig/Fol_1872_p456-465.pdf')
json.dump(layers, open('/home/claude/batch2/layers_v3.json', 'w'), ensure_ascii=False)
# view of the Fig. 6 area with the word boxes that Poppler reports
Lp = next(x for x in layers if x['printed'] == 459); x0, y0, x1, y1 = 900, 2780, 2900, 3780
bb = subprocess.run(['pdftotext', '-bbox', '-f', '15', '-l', '15', out, '-'], capture_output=True, text=True).stdout
im = pg.rgb.crop((x0, y0, x1, y1)).convert('RGBA'); s = 0.78; im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
for a, b, c_, e, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', bb):
    r = [(float(a) / Lp['PTx'] - x0) * s, (float(b) / Lp['PTy'] - y0) * s, (float(c_) / Lp['PTx'] - x0) * s, (float(e) / Lp['PTy'] - y0) * s]
    if r[2] > 0 and r[3] > 0 and r[0] < im.width and r[1] < im.height: d.rectangle(r, fill=(0, 90, 255, 60), outline=(0, 0, 200, 200))
Image.alpha_composite(im, ov).convert('RGB').save('/home/claude/fig/boxes_459.png')
