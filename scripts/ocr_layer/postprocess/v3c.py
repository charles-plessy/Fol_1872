"""Cumulative post-processing (printed pp. 445-475): pipeline layers -> manual lines and figure settings -> geometry rules v3 -> tests."""
import sys, json, copy, re, html, subprocess, difflib
import numpy as np
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch, seltest, pilot, v3
from PIL import Image, ImageDraw
import pikepdf
WD2 = '/home/claude/batch2'; batch.WD = WD2
BASE = json.load(open(WD2 + '/layers.json')); prev = json.load(open(WD2 + '/layers_b2.json'))
print('pages 445-465 whose pipeline output changed since batch 2:', [a['printed'] for a, b in zip(prev, BASE) if json.dumps(a['lines'], sort_keys=True) != json.dumps(b['lines'], sort_keys=True)])
P = {L['printed']: L for L in BASE}; _pg = {}
def page(pno):
    if pno not in _pg: _pg[pno] = batch.Page(pno)
    return _pg[pno]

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
        sm = np.convolve(prof, np.ones(5) / 5, mode='same'); cuts = []; sep = max(12, (bot - top) // (n + 1))
        for y in sorted(range(top + sep // 2, bot - sep // 2), key=lambda y: sm[y]):
            if all(abs(y - c) >= sep for c in cuts): cuts.append(y)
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
def show(tag, l): print(f"   {tag}: y {l['base']:.0f} asc {l['asc']:.0f} | " + ' '.join(f"{w['text']}[{w['x0']}-{w['x1']}]" for w in l['words']))

# p. 459: number and legend of Fig. 6
ink = page(15).ink; L = P[459]; n0 = len(L['lines'])
L['lines'].append(manual_line(ink, 1270, 1520, 2835, 2950, ['Fig. 6.']))
for (ya, yb), ws in zip(text_rows(ink, 940, 3440, 1785, 3690, 3), [['Oikopleura', 'rufescens.'], ['Exemplaire', 'jeune ;', 'une', 'por-'], ['tion', 'des', 'organes', 'génitaux.']]):
    L['lines'].append(manual_line(ink, 940, 1785, ya, yb, ws))
pilot.FIG[459] = [dict(figs=[(n0, 6)], legend=[n0 + 1, n0 + 2, n0 + 3])]
# p. 461: the signature number without the speck that follows it
for l in P[461]['lines']:
    if l.get('furn') == 'sign': l['words'][-1]['x1'] = 1855
# p. 467: Figs 7 and 8 (numbers placed by the pipeline as print-only words, legends matched by the pipeline, letters of Fig. 7 read on the scan)
L = P[467]; first = lambda l: l['words'][0]['text']
f7 = next(i for i, l in enumerate(L['lines']) if l['words'] and first(l) == 'Fig. 7.'); f8 = next(i for i, l in enumerate(L['lines']) if l['words'] and first(l) == 'Fig. 8.')
leg = [i for i, l in enumerate(L['lines']) if l['words'] and not l.get('furn') and l['asc'] < 70 and i not in (f7, f8)]
pilot.FIG[467] = [dict(figs=[(f7, 7)], legend=[i for i in leg if L['lines'][i]['base'] < 4000]), dict(figs=[(f8, 8)], legend=[i for i in leg if L['lines'][i]['base'] > 4000])]
print('   p.467 legends:', [' '.join(w['text'] for w in L['lines'][i]['words'])[:40] for i in leg])
lab = json.load(open(WD2 + '/letters_467.json'))
for k, b in {0: [1431, 1600, 1478, 1668], 4: [1342, 2065, 1420, 2136], 9: [1008, 2562, 1068, 2624]}.items(): lab[k]['box'] = b
v3.LABS[467] = lab; json.dump(lab, open(WD2 + '/letters_467.json', 'w'), ensure_ascii=False)
# p. 468: legend of Fig. 9 (number matched by the pipeline)
ink = page(24).ink; L = P[468]; n0 = len(L['lines'])
for (ya, yb), ws in zip(text_rows(ink, 2045, 1280, 2345, 1412, 3), [['Oik.', 'dioica.', 'La', 'ter-'], ['minaison', 'des', 'nerfs'], ['dans', 'les', 'muscles.']]):
    L['lines'].append(manual_line(ink, 2045, 2345, ya, yb, ws)); show('p.468 legend', L['lines'][-1])
f9 = next(i for i, l in enumerate(L['lines']) if l['words'] and first(l) == 'Fig.' and l['words'][0]['x0'] > 2000)
pilot.FIG[468] = [dict(figs=[(f9, 9)], legend=[n0, n0 + 1, n0 + 2])]
# p. 469: sub-heading "(Pl. I, et Pl. II, fig. 1-7.)", a body line after the sub-heading above it
ink = page(25).ink; L = P[469]
ml = manual_line(ink, 955, 1352, 1096, 1160, ['(Pl.', 'I,', 'et', 'Pl.', 'II,', 'fig.']); m2 = manual_line(ink, 1352, 1495, 1096, 1160, ['1—7.)']); ml['words'] += m2['words']; show('p.469 sub-heading', ml)
k = max(i for i, l in enumerate(L['lines']) if l['words'] and not l.get('furn') and l['base'] < ml['base'] - 10)
k = max(i for i, l in enumerate(L['lines']) if l['words'] and not l.get('furn') and abs(l['base'] - L['lines'][k]['base']) < 1 and l['base'] < ml['base'] - 10)
print('   inserted after:', ' '.join(w['text'] for w in L['lines'][k]['words'])[:50]); L['lines'].insert(k + 1, ml)
# body or footnote: a footnote starts at a line that begins with a superscript digit; without one, small type below the last line of body size
SUP = set('¹²³⁴⁵⁶⁷⁸⁹')
for L in BASE:
    if L['printed'] == 445: continue
    sc = 2 if L['PTx'] < 0.2 else 1; figidx = {i for g in pilot.FIG.get(L['printed'], []) for i in [k for k, _ in g['figs']] + g['legend']}
    main = [l for i, l in enumerate(L['lines']) if l['words'] and not l.get('furn') and i not in figidx]
    marks = [l for l in main if l['words'][0]['text'][:1] in SUP]; fy = min(l['base'] for l in marks) if marks else None
    big = [l for l in main if l['asc'] / sc >= 34 and not (fy is not None and l['base'] >= fy - 5)]; yb = max(l['base'] for l in big)
    for l in main: l['isfoot'] = bool((fy is not None and l['base'] >= fy - 5) or (l['asc'] / sc < 34 and l['base'] > yb))
    n = sum(l['isfoot'] for l in main)
    if n and L['printed'] >= 456: print(f"   p.{L['printed']}: {n} footnote lines, first: {' '.join(w['text'] for w in next(l for l in main if l['isfoot'])['words'])[:45]}")
pilot.BASE = BASE; v3.PAGE_END_MARK = '​'
import unitfix; unitfix.fix_units(BASE, page)
layers, out = v3.build('b3', {452: {15}})
json.dump(layers, open(WD2 + '/layers_v3.json', 'w'), ensure_ascii=False)

def fig_page_tests(pr, beside):
    L = next(x for x in layers if x['printed'] == pr); n = pr - 444
    main = [l for l in L['lines'] if l.get('role') in ('body', 'foot')]; bysrc = {l['src']: l for l in main}
    x = subprocess.run(['pdftotext', '-bbox-layout', '-f', str(n), '-l', str(n), out, '-'], capture_output=True, text=True).stdout; desc = []
    for fi, flow in enumerate(re.findall(r'<flow>(.*?)</flow>', x, flags=re.S)):
        for m in re.finditer(r'<block [^>]*>(.*?)</block>', flow, flags=re.S):
            nw = len(re.findall(r'<word', m.group(1))); desc.append(f'f{fi}:{m.group(1).count("<line ")}l/{nw}w' if nw > 2 else '.')
    print(f'  p.{pr} Poppler blocks in reading order: ' + re.sub(r'(\. ){4,}', lambda m_: f'[{len(m_.group(0)) // 2} small] ', ' '.join(desc) + ' '))
    ia, ib = main.index(bysrc[beside[0]]), main.index(bysrc[beside[1]])
    for name, a, b in [('all main text', 0, len(main) - 1), ('lines beside the figure', ia, ib), ('from 3 lines above to 3 lines below', max(0, ia - 3), min(len(main) - 1, ib + 3))]:
        ls = main[a:b + 1]; exp = seltest.toks(' '.join(w['text'] for l in ls for w in l['words'])); res = []
        for eng, fn in seltest.SELECT:
            got = seltest.toks(fn(out, n, v3.pt(L, ls[0], ls[0]['words'][0], False), v3.pt(L, ls[-1], ls[-1]['words'][-1], True), L))
            ops = difflib.SequenceMatcher(None, exp, got, autojunk=False).get_opcodes()
            res.append(f"{eng} {sum(k2 - k1 for t, i1, i2, k1, k2 in ops if t in ('replace', 'insert'))}/{sum(i2 - i1 for t, i1, i2, k1, k2 in ops if t in ('replace', 'delete'))}")
        print(f'     drag {name} ({len(exp)} tokens): ' + '; '.join(res))
    leg = [l for l in L['lines'] if l.get('role') == 'legend']; let = [l for l in L['lines'] if l.get('role') in ('figletter', 'fignum')]
    e, m, ex = v3.drag(out, L, leg[0], leg[0], seltest.toks(' '.join(w['text'] for w in leg[0]['words'])))
    ok = sum(1 for l in let if v3.drag(out, L, l, l, seltest.toks(l['words'][0]['text']))[:2] == (0, 0))
    print(f'     Poppler drag over the first legend line: {e}/{m}; figure numbers and letters selected by a drag over them: {ok}/{len(let)}')
for pr, be in ((459, (13, 20)), (467, (1, 17)), (468, (5, 13))): fig_page_tests(pr, be)
sub = [L for L in layers if L['printed'] >= 466 or L['printed'] in (450, 452, 454, 459)]
seltest.report(out, sub, 'PAGES 466-475 AND FIGURE PAGES', verbose=False)
pilot.diag(out, [L for L in layers if L['printed'] >= 466])
src = pikepdf.open(out); tmp = pikepdf.Pdf.new()
for i in range(21, 31): tmp.pages.append(src.pages[i])
tmp.save('/home/claude/fig/tmp_new.pdf'); batch.verify(copy.deepcopy(layers[21:]), '/home/claude/fig/tmp_new.pdf')
# view of the Fig. 7 area with the word boxes that Poppler reports
Lp = next(x for x in layers if x['printed'] == 467); x0, y0, x1, y1 = 850, 1080, 2440, 3400; s = 0.66
bb = subprocess.run(['pdftotext', '-bbox', '-f', '23', '-l', '23', out, '-'], capture_output=True, text=True).stdout
im = page(23).rgb.crop((x0, y0, x1, y1)).convert('RGBA'); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
for a, b, c_, e, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', bb):
    r = [(float(a) / Lp['PTx'] - x0) * s, (float(b) / Lp['PTy'] - y0) * s, (float(c_) / Lp['PTx'] - x0) * s, (float(e) / Lp['PTy'] - y0) * s]
    if r[2] > 0 and r[3] > 0 and r[0] < im.width and r[1] < im.height: d.rectangle(r, fill=(0, 90, 255, 60), outline=(0, 0, 200, 200))
Image.alpha_composite(im, ov).convert('RGB').save('/home/claude/fig/boxes_467.png')
