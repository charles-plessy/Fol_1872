"""Cumulative post-processing (printed pp. 445-499): pipeline layers -> manual lines and figure settings -> geometry rules v3 -> tests."""
import sys, json, copy, re, html, subprocess, difflib
import numpy as np
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch, seltest, pilot, v3
from PIL import Image, ImageDraw
import pikepdf
WD2 = '/home/claude/batch2'; batch.WD = WD2
BASE = json.load(open(WD2 + '/layers.json')); prev = json.load(open(WD2 + '/layers_b5.json'))
print('pages 445-493 whose pipeline output changed since batch 5:', [a['printed'] for a, b in zip(prev, BASE) if json.dumps(a['lines'], sort_keys=True) != json.dumps(b['lines'], sort_keys=True)])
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
# p. 491: Fig. 10 (number, letters and legend; nothing of it comes from the pipeline)
ink = page(47).ink; L = P[491]; n0 = len(L['lines'])
L['lines'].append(manual_line(ink, 1420, 1700, 1290, 1375, ['Fig. 10.'])); show('p.491 number', L['lines'][-1])
for (ya, yb), ws in zip(text_rows(ink, 940, 3000, 2160, 3170, 2), [['Kowalewskaia', 'tenuis,', 'adulte,', 'l’extrémité'], ['de', 'la', 'queue', 'grossie', '200', 'fois.']]):
    L['lines'].append(manual_line(ink, 940, 2160, ya, yb, ws)); show('p.491 legend', L['lines'][-1])
pilot.FIG[491] = [dict(figs=[(n0, 10)], legend=[n0 + 1, n0 + 2])]
lab = []
for k, (t, c) in enumerate([('χ', [1530, 1535, 1585, 1600]), ('N', [1618, 1770, 1690, 1848]), ('τ', [1318, 2640, 1368, 2685])]):
    b = pilot.clip_box(ink, c); lab.append(dict(id=f'491.{k}', text=t, fig=10, c=[(c[0] + c[2]) // 2, (c[1] + c[3]) // 2], box=[int(v) for v in b]))
v3.LABS[491] = lab; json.dump(lab, open(WD2 + '/letters_491.json', 'w'), ensure_ascii=False); print('   p.491 letters:', [(x['text'], x['box']) for x in lab])
# p. 492: synoptic key in three columns, stored in reading order: family, first tribe, its two genera, second tribe, its genus (the order in which Poppler reads it)
ink = page(48).ink; L = P[492]; key = []
def manual_line_core(ink, x0, x1, ya, yb, words):
    """Like manual_line, but the gaps between words are looked for in the band of the lower-case letters only,
    because with tight leading the descenders of the line above reach into the top of the line."""
    ml = manual_line(ink, x0, x1, ya, yb, words); base = int(ml['base'])
    r0, r1 = int(base - 0.78 * ml['asc']), int(base + 0.6 * ml['desc']) + 1
    cols = ink[r0:r1, x0:x1].any(axis=0); runs, s_ = [], None
    for x in range(len(cols) + 1):
        v = x < len(cols) and cols[x]
        if v and s_ is None: s_ = x
        if not v and s_ is not None: runs.append((s_, x)); s_ = None
    cut = sorted(sorted(range(len(runs) - 1), key=lambda i: runs[i + 1][0] - runs[i][1], reverse=True)[:len(words) - 1]); a_ = 0
    for w, c in zip(ml['words'], cut + [len(runs) - 1]):
        w['x0'], w['x1'] = int(x0 + runs[a_][0]), int(x0 + runs[c][1]); a_ = c + 1
    return ml
def block(x0, x1, y0, y1, rows):
    for (ya, yb), ws in zip(text_rows(ink, x0, y0, x1, y1, len(rows)), rows):
        ml = manual_line_core(ink, x0, x1, ya, yb, ws); ml['zone'] = 'key'; key.append(ml); show('p.492 key', ml)
block(840, 1140, 1700, 1845, [['Famille'], ['des'], ['Appendiculaires.']])
block(1168, 1576, 1480, 1745, [['Tribu', 'des', 'Endostylés,'], ['possédant', 'un', 'cœur,', 'un'], ['endostyle', 'avec', 'lignes', 'vi-'], ['bratiles,', 'un', 'intestin', 'plus'], ['ou', 'moins', 'long.']])
block(1850, 2075, 1436, 1486, [['Oikopleura.']])
block(1612, 2365, 1488, 1618, [['Corps', 'ramassé,', 'endostyle', 'droit,', 'queue', 'de'], ['3', 'à', '4', '½', 'fois', 'plus', 'longue', 'que', 'le', 'corps\xa0;', 'pas'], ['de', 'capuchon.']])
block(1870, 2070, 1622, 1670, [['Fritillaria.']])
block(1612, 2365, 1672, 1805, [['Corps', 'allongé,', 'endostyle', 'recourbé\xa0;', 'queue'], ['1', '½', 'fois', 'plus', 'longue', 'que', 'le', 'corps\xa0;', 'un', 'repli'], ['de', 'l’épiderme', 'en', 'forme', 'de', 'capuchon.']])
block(1168, 1576, 1835, 2098, [['Tribu', 'des', 'Anendostyles,'], ['ni', 'cœur,', 'ni', 'endostyle.'], ['Le', 'pharynx', 'est', 'garni', 'de'], ['quatre', 'rangées', 'de', 'dents\xa0;'], ['intestin', 'nul.']])
block(1830, 2100, 1925, 1975, [['Kowalewskaia.']])
k = next(i for i, l in enumerate(L['lines']) if l['words'] and l['words'][0]['text'] == 'vent' and l['words'][-1]['text'].startswith('suit'))
L['lines'][k + 1:k + 1] = key; print('   p.492: key lines inserted after:', ' '.join(w['text'] for w in L['lines'][k]['words']), '| before:', ' '.join(w['text'] for w in L['lines'][k + 1 + len(key)]['words'])[:40])
# p. 493: second line of the first reference (not matched by the pipeline)
ink = page(49).ink; L = P[493]
ml = manual_line(ink, 570, 870, 1736, 1790, ['p.', '363.', '—', '1818.']); show('p.493 reference line', ml)
k = next(i for i, l in enumerate(L['lines']) if l['words'] and [w['text'] for w in l['words'][:3]] == ['A.', 'De', 'Chamisso.'])
L['lines'].insert(k + 1, ml)
# pp. 494-497: rows of the reference list and of the plate explanations
import table
for pr in (494, 495, 496, 497):
    L = P[pr]; pg = page(L['pno']); n = 0
    for l in L['lines']:
        if l.get('furn') or not l['words']: continue
        l['closeall'] = True
        ws2 = []
        for k, a in enumerate(l['words']):                 # "1. —" (one token of the Word document, matched on the number): the number and the dash become two words, each on its ink
            ws2.append(a); b = l['words'][k + 1] if k + 1 < len(l['words']) else None
            if b is not None and re.fullmatch(r'\d+\.\xa0—', a['text']):
                rs = table.band_runs(pg.ink, a['x0'], b['x0'] - 1, lambda x: l['base'] + l['slope'] * (x - l['xr']), l['asc'], pg.sc)
                wide = [r for r in rs if r[1] - r[0] >= 18 * pg.sc and r[3] - r[2] <= 12 * pg.sc]
                if wide:
                    d0, d1 = int(wide[-1][0]), int(wide[-1][1]); left = [r for r in rs if r[1] <= d0]
                    a['text'] = a['text'].split('\xa0')[0]; a['x1'] = int(left[-1][1]) if left else d0 - 1
                    ws2.append(dict(text='—', x0=d0, x1=d1, nbsp=False, id=None, W=None, cat='manual')); n += 1
        l['words'] = ws2
    print(f'   p.{pr}: figure numbers separated from their dash: {n}')
# pp. 498-499: list of letters. Each row is built from the ink: words of the label, the dot leader (one word of as many full stops as printed dots), the letter
doc = subprocess.run(['pandoc', '-t', 'plain', '--wrap=none', '/mnt/user-data/uploads/Fol_1872_FR.docx'], capture_output=True, text=True).stdout
rows_w = [ln.split() for ln in doc[doc.index('savoir\xa0:') + 8:doc.index('Pl.\xa0I.')].split('\n') if ln.strip()]
assert len(rows_w) == 55, len(rows_w)
ect = [i for i, r in enumerate(rows_w) if any('ectoderme' in t for t in r)]; assert ect == [0, 1, 10], ect
rows_w = [[t.replace('ectoderme', 'ectothélium') for t in r] for r in rows_w]
def list_rows(pr, x0, x1, y0, y1, rws):
    L = P[pr]; pg = page(L['pno']); ink, sc = pg.ink, pg.sc; out = []
    for (ya, yb), ws in zip(text_rows(ink, x0, y0, x1, y1, len(rws)), rws):
        prof = ink[ya:yb, x0:x1].sum(axis=1); base0 = ya + int(np.nonzero(prof >= 0.35 * prof.max())[0].max()) + 1
        top0 = ya + int(np.nonzero(prof > 0)[0].min()); asc0 = max(base0 - top0, 25 * sc); fn = lambda x, b=base0: b
        for _ in range(2):                                   # baseline through the feet of the dots
            ld = table.leader(ink, x0, x1, fn, asc0, sc); assert ld and ld[2] >= 2, (pr, ws)
            dots = [r for r in table.band_runs(ink, ld[0], ld[1], fn, asc0, sc) if table.is_dot(r, sc)]
            xs = np.array([(r[0] + r[1]) / 2 for r in dots]); ys = np.array([fn(x) + r[3] for x, r in zip(xs, dots)])
            k, c = (np.polyfit(xs, ys, 1) if len(dots) >= 6 and np.ptp(xs) > 300 * sc else (0.0, float(np.median(ys))))
            fn = lambda x, k=k, c=c: k * x + c
        lab = table.band_runs(ink, x0, ld[0] - 1, fn, asc0, sc); let = table.band_runs(ink, ld[1] + 1, x1, fn, asc0, sc)
        lab = [r for r in lab if not (r[1] - r[0] < 4 * sc and r[3] - r[2] < 4 * sc)]; let = [r for r in let if not (r[1] - r[0] < 4 * sc and r[3] - r[2] < 4 * sc)]
        assert lab and let, (pr, ws)
        nw = len(ws) - 1
        cut = sorted(sorted(range(len(lab) - 1), key=lambda i: lab[i + 1][0] - lab[i][1], reverse=True)[:nw - 1]); words, a_ = [], 0
        for t, c_ in zip(ws[:-1], cut + [len(lab) - 1]):
            words.append(dict(text=t, x0=int(lab[a_][0]), x1=int(lab[c_][1]), nbsp=False, id=None, W=None, cat='manual')); a_ = c_ + 1
        words.append(dict(text='.' * ld[2], x0=int(ld[0]), x1=int(ld[1]), nbsp=False, id=None, W=None, cat='leader'))
        words.append(dict(text=ws[-1], x0=int(let[0][0]), x1=int(let[-1][1]), nbsp=False, id=None, W=None, cat='manual'))
        rs = lab + let; xr = float(words[0]['x0'])
        out.append(dict(base=float(fn(xr)), slope=float(k), xr=xr, asc=float(-min(r[2] for r in rs)), desc=float(max(1, max(r[3] for r in rs))), furn=None, closeall=True, isfoot=False, words=words))
    return out
r498 = list_rows(498, 1800, 4470, 1620, 5420, rows_w[:36]); assert len(r498) == 36, len(r498); P[498]['lines'] += r498
r499 = list_rows(499, 520, 1850, 590, 1600, rows_w[36:]); assert len(r499) == 19, len(r499)
ml = manual_line(page(55).ink, 1040, 1990, 535, 582, ['APPENDICULAIRES.', '499']); ml['furn'] = 'head'
P[499]['lines'] = [ml] + [l for l in P[499]['lines'] if l['words']] + r499
for pr, rr in ((498, r498), (499, r499)):
    print(f'   p.{pr}: {len(rr)} rows; dots per leader {min(len(l["words"][-2]["text"]) for l in rr)}-{max(len(l["words"][-2]["text"]) for l in rr)}; slope {np.median([l["slope"] for l in rr]):.4f}')
    for l in rr[:3] + rr[-2:]: show(f'p.{pr} row', l)
for l in P[498]['lines']:
    if l['words'] and not l.get('furn'): l['closeall'] = True
# body or footnote: a footnote starts at a line that begins with a superscript digit; without one, small type below the last line of body size
SUP = set('¹²³⁴⁵⁶⁷⁸⁹')
for L in BASE:
    if L['printed'] == 445: continue
    if L['printed'] >= 494:          # references, plate explanations and list of letters: one type size, no footnotes
        for l in L['lines']: l['isfoot'] = False
        continue
    sc = 2 if L['PTx'] < 0.2 else 1; figidx = {i for g in pilot.FIG.get(L['printed'], []) for i in [k for k, _ in g['figs']] + g['legend']}
    main = [l for i, l in enumerate(L['lines']) if l['words'] and not l.get('furn') and i not in figidx]
    marks = [l for l in main if l['words'][0]['text'][:1] in SUP]; fy = min(l['base'] for l in marks) if marks else None
    big = [l for l in main if l['asc'] / sc >= 34 and not (fy is not None and l['base'] >= fy - 5)]; yb = max(l['base'] for l in big)
    for l in main: l['isfoot'] = bool((fy is not None and l['base'] >= fy - 5) or (l['asc'] / sc < 34 and l['base'] > yb))
    n = sum(l['isfoot'] for l in main)
    if n and L['printed'] >= 486: print(f"   p.{L['printed']}: {n} footnote lines, first: {' '.join(w['text'] for w in next(l for l in main if l['isfoot'])['words'])[:45]}")
pilot.BASE = BASE; v3.PAGE_END_MARK = '​'
import unitfix; unitfix.fix_units(BASE, page)
layers, out = v3.build('b6', {452: {15}})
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
for pr, be in ((459, (13, 20)), (467, (1, 17)), (468, (5, 13)), (491, (1, 16))): fig_page_tests(pr, be)
sub = [L for L in layers if L['printed'] >= 494 or L['printed'] in (450, 452, 454, 459, 467, 468, 491, 492)]
seltest.report(out, sub, 'PAGES 494-499 AND FIGURE PAGES', verbose=False)
pilot.diag(out, [L for L in layers if L['printed'] >= 494])
src = pikepdf.open(out); tmp = pikepdf.Pdf.new()
for i in range(49, 55): tmp.pages.append(src.pages[i])
tmp.save('/home/claude/fig/tmp_new.pdf'); batch.verify(copy.deepcopy(layers[49:]), '/home/claude/fig/tmp_new.pdf')
# the layers of pp. 445-475 must be the same as in the previous delivery
old = json.load(open('/home/claude/fig/v3_b5.json'))
print('pages 445-493 whose final layer differs from the previous delivery:', [a['printed'] for a, b in zip(old, layers) if json.dumps(a['lines'], sort_keys=True) != json.dumps(b['lines'], sort_keys=True)])
# lines built by Poppler: one per layer line, plus one where a running head or a signature line has its number far from its text
for n, Lq in enumerate(layers, 1):
    x = subprocess.run(['pdftotext', '-bbox-layout', '-f', str(n), '-l', str(n), out, '-'], capture_output=True, text=True).stdout
    nl = len(re.findall(r'<line ', x)); ex = len([l for l in Lq['lines'] if l['words']]) + sum(1 for l in Lq['lines'] if l.get('role') in ('head', 'sign') and len(l['words']) > 1)
    if nl != ex: print(f"   p.{Lq['printed']}: Poppler builds {nl} lines, expected {ex}")
print('line count check done')
