"""Geometry rules, third version: one font size per text region (so that Poppler builds one block per region),
word boxes adjusted so that 0.2 em <= gap <= 0.8 em, figure text in small type, optional split of a region."""
import sys, json, copy, re, html, subprocess, difflib
import numpy as np
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch, seltest, pilot
from pilot import A, D
LABS = {int(k): v for k, v in json.load(open('/home/claude/fig/letters.json')).items()}
FIGROLES = ('fignum', 'figletter', 'legend')
PAGE_END_MARK = ''

def zone_norm(L, splits):
    """One size of invisible type per text region: body, footnotes, and any named zone inside them (l['zone'], e.g. a table in small type)."""
    groups = {}
    for l in L['lines']:
        if l.get('role') in ('body', 'foot'): groups.setdefault((l['role'], l.get('zone')), []).append(l)
    for ls in groups.values():
        a = float(np.median([l['asc'] for l in ls])); d = float(np.median([l['desc'] for l in ls])); f = 1.0
        for l in ls:
            if l['src'] in splits: f *= 0.93
            half, cz = (a + d) * f / 2, (d - a) / 2
            l['asc'], l['desc'] = half - cz, half + cz

def widen_gaps(l, kmax=0.8):
    ws = l['words']; band = l['asc'] + l['desc']; s = band / (A + D); n = 0
    for a, b in zip(ws, ws[1:]):
        g = b['x0'] - a['x1']
        if kmax * s < g and (g <= 3 * band or l.get('closeall')):      # a row of a table is kept together whatever the width of its gaps
            e = (g - kmax * s) / 2; a['x1'] += e; b['x0'] -= e; n += 1
    return n

def flatten(L, trig=0.5, k=0.42):
    """Poppler builds a line from words whose baselines differ by less than 0.5 x font size from the first word. Where a slanted line drifts
    more than that between its first and last word, its words are written with less slope (pivot at mid-line), so that the line stays whole."""
    n, dev = 0, 0.0
    for l in L['lines']:
        ws = l['words']
        if len(ws) < 2: continue
        s_px = (l['asc'] + l['desc']) / (A + D); w = ws[-1]['x0'] - ws[0]['x0']
        if abs(l['slope']) * w > trig * s_px:
            new = (1 if l['slope'] > 0 else -1) * k * s_px / w; xm = (ws[0]['x0'] + ws[-1]['x0']) / 2
            dev = max(dev, abs(l['slope'] - new) * w / 2)
            l['base'] += (l['slope'] - new) * (xm - l['xr']); l['slope'] = new; n += 1
    # Lines that rise to the right, in the rows of a table: Poppler starts a line at the left-most word among the highest words of the page, and the
    # highest words are then the right ends of the lines. Below a short line that starts further right (a centred continuation line or heading), only the
    # right part of the next row may be among them, and Poppler then cuts that row into pieces. Such a row is written without slope.
    m, dev2 = 0, 0.0; ls = [l for l in L['lines'] if l['words']]
    at = lambda l, x: l['base'] + l['slope'] * (x - l['xr'])
    for r in ls:
        ws = r['words']
        if not (r.get('closeall') and r['slope'] < 0 and len(ws) >= 2): continue
        s_px = (r['asc'] + r['desc']) / (A + D); xm = (ws[0]['x0'] + ws[-1]['x0']) / 2
        above = [q for q in ls if q is not r and 0.3 * s_px < at(r, xm) - at(q, xm) < 1.6 * s_px and q['words'][0]['x0'] < ws[-1]['x1'] and q['words'][-1]['x1'] > ws[0]['x0']
                 and q['words'][0]['x0'] > ws[0]['x0'] + 3 * s_px]
        if above:
            dev2 = max(dev2, abs(r['slope']) * (ws[-1]['x0'] - ws[0]['x0']) / 2)
            r['base'] += r['slope'] * (xm - r['xr']); r['slope'] = 0.0; m += 1
    if n or m: print(f"   p.{L['printed']}: slope reduced in {n} lines (largest vertical shift of a word {dev:.1f} px = {dev * L['PTy']:.2f} pt); "
                     f"rows below a short line written without slope: {m} (largest shift {dev2:.1f} px = {dev2 * L['PTy']:.2f} pt)")
    return n

def build(name, SPLITS):
    layers, nw, nt = [], 0, 0
    for L0 in pilot.BASE:
        L = copy.deepcopy(L0)
        if L['printed'] != 445:
            L, info = pilot.rebuild(L, LABS.get(L['printed'], []), False)
            zone_norm(L, SPLITS.get(L['printed'], ()))
            s_small = 0.36 * min((l['asc'] + l['desc']) / (A + D) for l in L['lines'] if l.get('role') in ('body', 'foot'))
            L['lines'] = [pilot.shrink(l, s_small) if l.get('role') in FIGROLES else l for l in L['lines']]
        if PAGE_END_MARK:
            # a word split at the end of the page (body or footnote) gets U+200B after its hyphen, so that no software joins it to the text that follows
            for role in ('body', 'foot'):
                ls = [l for l in L['lines'] if l.get('role') == role]
                if ls and ls[-1]['words'][-1]['text'].endswith('-'):
                    ls[-1]['words'][-1]['text'] += PAGE_END_MARK; print(f"   p.{L['printed']}: page-final split word marked: {ls[-1]['words'][-1]['text']!r}")
        for l in L['lines']:
            if l.get('role') not in FIGROLES: nw += widen_gaps(l)
        nt += pilot.fix_gaps(L); flatten(L); layers.append(L)
    out = f'/home/claude/fig/v3_{name}.pdf'
    batch.write_pdf(layers, out); json.dump(layers, open(f'/home/claude/fig/v3_{name}.json', 'w'), ensure_ascii=False)
    print(f'##### VARIANT {name}: splits {SPLITS}; word gaps narrowed to 0.8 em: {nw}; widened to the minimum: {nt}')
    return layers, out

def pt(L, l, w, end):
    x = (w['x1'] - 1.0) if end else (w['x0'] + 1.0)
    return x * L['PTx'], (l['base'] + l['slope'] * (x - l['xr']) + (l['desc'] - l['asc']) / 2) * L['PTy']

def drag(pdf, L, la, lb, exp):
    got = seltest.toks(seltest.s_poppler(pdf, L['printed'] - 444, pt(L, la, la['words'][0], False), pt(L, lb, lb['words'][-1], True), L))
    ops = difflib.SequenceMatcher(None, exp, got, autojunk=False).get_opcodes()
    extra = [t for tag, i1, i2, k1, k2 in ops if tag in ('replace', 'insert') for t in got[k1:k2]]
    return len(extra), sum(i2 - i1 for tag, i1, i2, k1, k2 in ops if tag in ('replace', 'delete')), extra

CROSS = {450: [(2, 8), (20, 35)], 452: [(10, 20)], 454: [(10, 25), (16, 17)]}
def poppler_tests(layers, pdf):
    for L in layers:
        pr = L['printed']
        if pr not in (450, 452, 454): continue
        n = pr - 444
        x = subprocess.run(['pdftotext', '-bbox-layout', '-f', str(n), '-l', str(n), pdf, '-'], capture_output=True, text=True).stdout
        desc = []
        for fi, flow in enumerate(re.findall(r'<flow>(.*?)</flow>', x, flags=re.S)):
            for m in re.finditer(r'<block xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</block>', flow, flags=re.S):
                ws = [html.unescape(w) for w in re.findall(r'<word[^>]*>(.*?)</word>', m.group(5))]
                desc.append(f'f{fi}:{m.group(5).count("<line ")}l/{len(ws)}w' if len(ws) > 2 else '.')
        print(f'  p.{pr} Poppler blocks in reading order (flow:lines/words; . = 1-2 words): ' + re.sub(r'(\. ){4,}', lambda m_: f'[{len(m_.group(0)) // 2} small] ', ' '.join(desc) + ' '))
        main = [l for l in L['lines'] if l.get('role') in ('body', 'foot')]; bysrc = {l['src']: l for l in main}
        res = []
        for a, b in CROSS[pr]:
            ls = main[main.index(bysrc[a]):main.index(bysrc[b]) + 1]
            e, m, ex = drag(pdf, L, ls[0], ls[-1], seltest.toks(' '.join(w['text'] for l in ls for w in l['words'])))
            res.append(f'lines {a}-{b}: {e}/{m}')
        leg = {}
        for l in L['lines']:
            if l.get('role') == 'legend': leg.setdefault(0 if pr != 450 else (0 if l['src'] in (43, 44) else 1), []).append(l)
        for g, ls in leg.items():
            e, m, ex = drag(pdf, L, ls[0], ls[-1], seltest.toks(' '.join(w['text'] for l in ls for w in l['words'])))
            res.append(f'legend {g + 1}: {e}/{m}')
        ok = tot = 0
        for l in L['lines']:
            if l.get('role') in ('figletter', 'fignum'):
                e, m, ex = drag(pdf, L, l, l, seltest.toks(l['words'][0]['text'])); tot += 1; ok += (e == 0 and m == 0)
        res.append(f'figure numbers and letters selected by a drag over them: {ok}/{tot}')
        out = subprocess.run(['pdftotext', '-f', str(n), '-l', str(n), pdf, '-'], capture_output=True, text=True).stdout
        hy = [ln.split()[-1] for ln in out.split('\n') if ln.rstrip().endswith('-')]
        res.append(f'pdftotext: paragraphs {len([c for c in re.split(chr(10) + r"\s*" + chr(10), out) if c.strip()])}, line-end hyphens left: {hy}')
        print('     drags (extra/missing): ' + '; '.join(res))

if __name__ == '__main__':
    for name, SPLITS in (('N', {452: {15}}), ('S', {450: {4, 28}, 452: {15}, 454: {17}})):
        layers, out = build(name, SPLITS)
        poppler_tests(layers, out)
        seltest.report(out, layers, f'VARIANT {name}', verbose=False)
        pilot.diag(out, layers)
        if name == 'N': batch.verify(copy.deepcopy(layers), out)
