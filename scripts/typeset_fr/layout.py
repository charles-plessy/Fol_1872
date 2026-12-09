"""Layout of every page in 300-dpi pixel units: lines with their baseline, type size, segments and words; figures and rules.
The warp of the scan is taken out: the left and right edges of the text block are fitted as curves and mapped to straight verticals,
baselines are read at the centre of the block; left and right ends of lines that share an edge are set to the same value."""
import sys, pickle, collections, numpy as np
sys.path.insert(0, '/home/claude/font'); sys.path.insert(0, '/home/claude/repro'); import ink, lay, fmetrics as metrics, standins
D = '/home/claude/repro/'; EM_A = 53.288
WS = pickle.load(open(D + 'wordstyle.pkl', 'rb')); BL = pickle.load(open(D + 'baselines.pkl', 'rb')); SZ = pickle.load(open(D + 'sizes.pkl', 'rb')); SCW = pickle.load(open(D + 'smallcaps.pkl', 'rb'))['accepted']
E = SZ['e']
import re
LEADER = re.compile(r'^[.\s]{5,}$')
def text_of(ws): return ''.join(c for c, s in ws['chars'])
def bearings(ws):
    """Left bearing of the first and right bearing of the last glyph of a word, in em."""
    ch = ws['chars']
    def b(c, s, side):
        k = (c.upper() + '.sc') if (s in 'sS' and c.isalpha()) else c
        k = {'‐': '-'}.get(k, k)
        return metrics.R[k][side] / 1000.0 if (s in 'rsS' and k in metrics.R) else 0.035
    return b(ch[0][0], ch[0][1], 'lsb'), b(ch[-1][0], ch[-1][1], 'rsb')
def raw_lines(P):
    pno = P['pno']; s = ink.scale(pno); out = []
    for li, l in enumerate(P['lines']):
        if l.get('role') == 'figletter': continue
        yc, sl, xc, _ = BL[(pno, li)]; words = []
        for wi, w in enumerate(l['words']):
            ws = WS[(pno, li, wi)]
            if not ws['chars']: continue
            words.append(dict(x0=w['x0'] / s, x1=w['x1'] / s, ws=ws, key=(pno, li, wi), text=text_of(ws)))
        if not words: continue
        out.append(dict(li=li, role=l.get('role'), zone=l.get('zone'), words=words, yc=yc / s, slope=sl, xc=xc / s, asc=l['asc'] / s, fit=SZ['per'].get((pno, li)), nfit=SZ['n'].get((pno, li), 0), linefit=SZ.get('linefit', {}).get((pno, li))))
    return out
# ---------------------------------------------------------------- sizes
def wmedian(vals):
    v = sorted(vals); tot = sum(w for a, w in v); acc = 0
    for a, w in v:
        acc += w
        if acc >= tot / 2: return a
def assign_sizes(pages):
    """Size of a line = one of the few type sizes of the document x the scale of its page (the scans differ by up to 2 % from page to page).
    Lines with three or more measurable words form blocks of one size; the other lines join a neighbouring block when their own
    (weaker) evidence agrees with it, and get the nearest type size otherwise."""
    kap = np.median([l['fit'] / l['asc'] for ls in pages.values() for l in ls if l['fit'] and l['nfit'] >= 5 and l['role'] == 'body'])
    blocks = []; fp = {}
    for pno, ls in pages.items():
        a = [(l['fit'], l['nfit']) for l in ls if l['fit'] and l['nfit'] >= 4 and abs(l['fit'] / EM_A - 1) < 0.05]
        fp[pno] = wmedian(a) / EM_A if sum(w for v, w in a) >= 30 else None
        cur = None
        for i, l in enumerate(ls):
            l['strong'] = bool(l['fit'] and l['nfit'] >= 3) and l['role'] != 'head'; l['pos'] = i
            if not l['strong']: continue
            est = l['fit']; new = cur is None or cur['role'] != l['role'] or abs(l['asc'] / cur['asc'] - 1) > 0.12 or abs(est / cur['med'] - 1) > 0.10
            if new: cur = dict(role=l['role'], lines=[], med=None, pno=pno, w=0, asc=l['asc']); blocks.append(cur)
            cur['lines'].append(l); l['blk'] = cur; vals = [(q['fit'], q['nfit']) for q in cur['lines']]; cur['med'] = wmedian(vals); cur['w'] = sum(w for a_, w in vals); cur['asc'] = float(np.median([q['asc'] for q in cur['lines']]))
    known = [f for f in fp.values() if f]; fmed = float(np.median(known))
    for pno in fp:
        if fp[pno] is None:
            near = [fp[q] for q in (pno - 2, pno - 1, pno + 1, pno + 2) if fp.get(q)]; fp[pno] = float(np.median(near)) if near else fmed
    rel = [(b['med'] / fp[b['pno']], b['w']) for b in blocks if b['w'] >= 15]; noms = [EM_A]
    for lo, hi in ((43.4, 46.6), (40.0, 43.3), (35.0, 38.2)):
        v = [(a, w) for a, w in rel if lo <= a <= hi]
        if v: noms.append(wmedian(v))
    for b in blocks:
        r = b['med'] / fp[b['pno']]; near = min(noms, key=lambda n: abs(n / r - 1)); tol = 0.05 if b['w'] >= 12 else 0.08
        b['nominal'] = near if abs(near / r - 1) <= tol else None; b['size'] = near * fp[b['pno']] if b['nominal'] else b['med']
        for l in b['lines']: l['size'] = b['size']; l['nominal'] = b['nominal']
    # a single line that measures wider than its neighbours of the same height is letter-spaced, not set in a larger size
    for b in blocks:
        if len(b['lines']) != 1: continue
        ln = b['lines'][0]; ls = pages[b['pno']]; i = ln['pos']
        nb = [q for q in (ls[i - 1] if i > 0 else None, ls[i + 1] if i + 1 < len(ls) else None) if q is not None and q['strong'] and q['role'] == ln['role'] and q.get('blk') is not b and abs(q['asc'] / ln['asc'] - 1) < 0.06]
        if nb and all(0.05 < ln['fit'] / q['size'] - 1 < 0.22 for q in nb):
            ln['track'] = float(ln['fit'] / nb[0]['size'] - 1); ln['size'] = nb[0]['size']; ln['nominal'] = nb[0].get('nominal')
    # the other lines
    for pno, ls in pages.items():
        f = fp[pno]
        for i, l in enumerate(ls):
            if l['strong']: continue
            if l['role'] == 'head': l['size'] = EM_A * f; l['nominal'] = EM_A; continue
            scz = [SCW[w['key']]['zoom'] for w in l['words'] if w['key'] in SCW]
            ev = l['fit'] if (l['fit'] and l['nfit'] >= 1) else l.get('linefit')
            if ev is None and scz and len(scz) >= 0.4 * len(l['words']): ev = float(np.median(scz)) * EM_A
            prev = next((q for q in reversed(ls[:i]) if q['strong'] and q['role'] == l['role']), None); nxt = next((q for q in ls[i + 1:] if q['strong'] and q['role'] == l['role']), None)
            cands = [q for q in (prev, nxt) if q is not None and abs(q['pos'] - i) <= 3]
            if ev is not None:
                ok = [q for q in cands if abs(ev / q['size'] - 1) <= 0.12]
                if ok: q = min(ok, key=lambda q: abs(q['pos'] - i)); l['size'] = q['size']; l['nominal'] = q.get('nominal')
                else:
                    r = ev / f; near = min(noms, key=lambda n: abs(n / r - 1))
                    if abs(near / r - 1) <= 0.15: l['size'] = near * f; l['nominal'] = near
                    else: l['size'] = ev; l['nominal'] = None
            else:
                ok = [q for q in cands if abs(l['asc'] / q['asc'] - 1) <= 0.12]
                if ok: q = min(ok, key=lambda q: abs(q['pos'] - i)); l['size'] = q['size']; l['nominal'] = q.get('nominal')
                else: l['size'] = l['asc'] * kap; l['nominal'] = None
    # a weakly measured line between two lines of one size has that size, unless its own evidence is far off
    FORM = lambda l: {w['ws'].get('form') for w in l['words']} - {None}
    PLREF = re.compile(r'^\(Pl\. .*\)$'); PLANCHE = re.compile(r'^Planche [IVX]+\.$'); text = lambda l: ' '.join(w['text'] for w in l['words'])
    for pno, ls in pages.items():
        for i, l in enumerate(ls):
            if l['strong'] or l['role'] in ('head', 'fignum') or FORM(l) or PLREF.match(text(l)) or PLANCHE.match(text(l)) or not (0 < i < len(ls) - 1): continue
            p, q = ls[i - 1], ls[i + 1]
            if not (p['role'] == q['role'] == l['role'] and p.get('nominal') and p.get('nominal') == q.get('nominal') and l.get('nominal') != p['nominal']) or FORM(p) or FORM(q): continue
            ev = l['fit'] if (l['fit'] and l['nfit'] >= 1) else l.get('linefit'); tol = 0.25 if (p['strong'] and q['strong']) else 0.12
            if ev is None or abs(ev / p['size'] - 1) <= tol:
                l['size'] = p['size']; l['nominal'] = p['nominal']
                if ev is not None and l['nfit'] >= 2 and 0.05 < ev / p['size'] - 1 < 0.22: l['track'] = float(ev / p['size'] - 1)      # letter-spaced line
    # lines of one form are in one size: references to plates under a heading, headings of plates
    for rx in (PLREF, PLANCHE):
        grp = [(pno, l) for pno, ls in pages.items() for i, l in enumerate(ls) if rx.match(text(l)) and (rx is PLANCHE or any(FORM(q) & {'species', 'genre'} for q in ls[max(0, i - 2):i]))]
        if len(grp) >= 3:
            noms_g = [l['nominal'] for pno, l in grp if l.get('nominal')]; ev_g = [float((l['fit'] if (l['fit'] and l['nfit'] >= 1) else l.get('linefit')) / fp[pno]) for pno, l in grp if (l['fit'] or l.get('linefit'))]
            n = min(noms, key=lambda n_: abs(n_ - float(np.median(ev_g)))) if ev_g else collections.Counter(noms_g).most_common(1)[0][0]
            for pno, l in grp: l['size'] = n * fp[pno]; l['nominal'] = n; l.pop('track', None)
    # lines with a fixed form: headings of genera and species are in the size of the text, signature lines in the second size
    second = next((n for n in noms if 43.4 <= n <= 46.6), 44.37)
    for pno, ls in pages.items():
        for l in ls:
            forms = {w['ws'].get('form') for w in l['words']}
            if 'sign' in forms: l['size'] = second * fp[pno]; l['nominal'] = second; l.pop('track', None)
            elif forms & {'species', 'genre'}: l['size'] = EM_A * fp[pno]; l['nominal'] = EM_A; l.pop('track', None)
    return noms, kap, blocks, fp
# ---------------------------------------------------------------- word boxes
def ink_width(w, em):
    """Width the ink of a word should have at a size (em in px), from the fonts; None if unknown."""
    nat = standins.natural(w['ws']['chars'])
    if nat is None: return None
    lb, rb = bearings(w['ws']); return max(1.0, (nat - lb - rb) * em)
def resplit(P, l):
    """Where the boundary between two neighbouring words of the text layer is misplaced (one box much too wide for its word, the other
    much too narrow), put it into the white gap nearest to where the widths of the two words say it should be. Returns the number of repairs."""
    ws = l['words']; em = l['size']; s = ink.scale(P['pno']); n = 0
    if len(ws) < 2: return 0
    L0 = P['lines'][l['li']]; Dk = ink.dark(P['pno'])
    for i in range(len(ws) - 1):
        a, b = ws[i], ws[i + 1]; na, nb = ink_width(a, em), ink_width(b, em)
        if na is None or nb is None: continue
        ra = (a['x1'] - a['x0']) / na; rb = (b['x1'] - b['x0']) / nb
        if not ((ra > 1.18 and rb < 0.82) or (ra < 0.82 and rb > 1.18)): continue
        if b['x0'] - a['x1'] > 0.6 * em: continue                                 # a real, wide gap: not a misplaced boundary
        x0, x1 = a['x0'], b['x1']; S = x1 - x0; gap = min(0.25 * em, max(0.0, S - na - nb)); xb = x0 + (S - gap) * na / (na + nb) + gap / 2
        xs = np.arange(int(x0 * s), int(x1 * s) + 1); yb = ink.base_at(L0, xs); col = np.zeros(len(xs), bool)
        for r in range(-int(0.75 * em * s), int(0.28 * em * s)):
            col |= np.asarray(Dk[np.clip(np.round(yb + r).astype(int), 0, Dk.shape[0] - 1), xs], np.float32) > 0.35
        white = np.nonzero(~col)[0]; best = None
        if len(white):
            for run in np.split(white, np.nonzero(np.diff(white) > 1)[0] + 1):
                c0, c1 = xs[run[0]] / s, (xs[run[-1]] + 1) / s; d = abs((c0 + c1) / 2 - xb)
                if c0 > x0 + 0.3 * na and c1 < x1 - 0.3 * nb and d <= 0.45 * em and (best is None or d < best[0]): best = (d, c0, c1)
        if best: a['x1'], b['x0'] = float(best[1]), float(best[2])
        else: a['x1'] = b['x0'] = float(xb)
        n += 1; l.setdefault('resplit', []).append((a['text'], b['text'], round(ra, 2), round(rb, 2), bool(best)))
    return n
# ---------------------------------------------------------------- geometry
def ransac_line(pts, tol, prefer):
    """Straight line x = a + b y through most points within tol; prefer = -1 the leftmost, +1 the rightmost among equally good ones."""
    pts = np.asarray(pts, float); best = None; n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            if abs(pts[j, 0] - pts[i, 0]) < 150: continue
            b = (pts[j, 1] - pts[i, 1]) / (pts[j, 0] - pts[i, 0])
            if abs(b) > 0.04: continue
            a = pts[i, 1] - b * pts[i, 0]; r = pts[:, 1] - (a + b * pts[:, 0]); inl = np.abs(r) <= tol; sc = inl.sum() + 0.001 * prefer * a
            if best is None or sc > best[0]: best = (sc, a, b, inl)
    return best
def page_model(ls, slope_page, wpage):
    """Curves of the left and right edge of the text block, x = f(y)."""
    full = [l for l in ls if l['role'] in ('body', None, 'foot') and len(l['words']) >= 5]
    if not full: return None
    wmax = np.percentile([l['words'][-1]['x1'] - l['words'][0]['x0'] for l in full], 90); full = [l for l in full if (l['words'][-1]['x1'] - l['words'][0]['x0']) >= 0.86 * wmax]
    Lp = []; Rp = []
    for l in full:
        lb, _ = bearings(l['words'][0]['ws']); _, rb = bearings(l['words'][-1]['ws']); Lp.append((l['yc'], l['words'][0]['x0'] + E / 2 - lb * l['size'])); Rp.append((l['yc'], l['words'][-1]['x1'] - E / 2 + rb * l['size']))
    def fit(pts, prefer):
        if len(pts) >= 5:
            r = ransac_line(pts, 2.2, prefer)
            if r is not None and r[3].sum() >= 5:
                p = np.asarray(pts)[r[3]]; deg = 2 if (len(p) >= 9 and np.ptp(p[:, 0]) > 1200) else 1; return np.polyfit(p[:, 0], p[:, 1], deg), int(r[3].sum())
        return None, 0
    cl, nl = fit(Lp, -1); cr, nr = fit(Rp, +1); ymid = float(np.median([l['yc'] for l in ls]))
    if cl is None and cr is None:
        xl = min(p[1] for p in Lp); xr = max(p[1] for p in Rp); cl = np.array([-slope_page, xl + slope_page * ymid]); cr = np.array([-slope_page, xr + slope_page * ymid])
    elif cl is None: cl = cr.copy(); cl[-1] -= (np.polyval(cr, ymid) - min(p[1] + slope_page * (p[0] - ymid) for p in Lp))
    elif cr is None: cr = cl.copy(); cr[-1] += (max(p[1] + slope_page * (p[0] - ymid) for p in Rp) - np.polyval(cl, ymid))
    return dict(cl=cl, cr=cr, ymid=ymid, XL=float(np.polyval(cl, ymid)), XR=float(np.polyval(cr, ymid)), nl=nl, nr=nr)
def tx(m, x, y):
    ml = np.polyval(m['cl'], y); mr = np.polyval(m['cr'], y); return m['XL'] + (x - ml) / (mr - ml) * (m['XR'] - m['XL'])
def cluster_snap(vals, tol=1.7, nmin=3):
    """Values that lie within tol of their neighbours are gathered; groups of nmin or more are replaced by their median. Returns (values, in-a-group flags)."""
    idx = np.argsort(vals); out = list(vals); flag = [False] * len(vals); grp = [idx[0]] if len(idx) else []
    def close(g):
        if len(g) >= nmin:
            med = float(np.median([vals[i] for i in g]))
            for i in g: out[i] = med; flag[i] = True
    for a, b in zip(idx, idx[1:]):
        if vals[b] - vals[a] <= tol: grp.append(b)
        else: close(grp); grp = [b]
    close(grp); return out, flag
def layout_page(P, ls):
    pno = P['pno']; s = ink.scale(pno); sl_all = [l['slope'] for l in ls if (l['words'][-1]['x1'] - l['words'][0]['x0']) > 600]; slope_page = float(np.median(sl_all)) if sl_all else 0.0
    m = page_model(ls, slope_page, P['mb'][2] / (P['PTx'] * s))
    if m is None: m = dict(cl=np.array([0.0, 0.0]), cr=np.array([0.0, 1000.0]), ymid=0.0, XL=0.0, XR=1000.0, nl=0, nr=0)
    rel = sorted([(l['yc'], l['slope']) for l in ls if (l['words'][-1]['x1'] - l['words'][0]['x0']) > 600])
    def field(y):
        if not rel: return slope_page
        near = sorted(rel, key=lambda q: abs(q[0] - y))[:5]; return float(np.median([q[1] for q in near]))
    for l in ls:
        wd = l['words'][-1]['x1'] - l['words'][0]['x0']; sl = l['slope'] if wd > 600 else field(l['yc']); xmid = (np.polyval(m['cl'], l['yc']) + np.polyval(m['cr'], l['yc'])) / 2
        l['y'] = float(l['yc'] + sl * (xmid - l['xc'])); em = l['size']
        for w in l['words']:
            yw = l['yc'] + sl * ((w['x0'] + w['x1']) / 2 - l['xc']); lb, rb = bearings(w['ws'])
            w['a'] = float(tx(m, w['x0'] + E / 2, yw)) - lb * em; w['b'] = float(tx(m, w['x1'] - E / 2, yw)) + rb * em       # body edges
    # segments
    for l in ls:
        ws = l['words']; em = l['size']; gaps = [ws[j + 1]['a'] - ws[j]['b'] for j in range(len(ws) - 1)]; med = float(np.median(gaps)) if gaps else 0.0; segs = [[ws[0]]]
        for j, g in enumerate(gaps):
            lim = max(1.35 * em, 2.4 * med) if len(ws) >= 3 else 1.6 * em
            if g > lim or l['role'] == 'head' and g > 0.9 * em: segs.append([ws[j + 1]])
            else: segs[-1].append(ws[j + 1])
        if any(LEADER.match(w['text']) for w in ws): segs = [list(ws)]; l['leader'] = True
        l['segs'] = [dict(words=sg, a=sg[0]['a'], b=sg[-1]['b']) for sg in segs]
    # common edges
    firsts = [l['segs'][0] for l in ls if l['role'] != 'head']; lasts = [l['segs'][-1] for l in ls if l['role'] != 'head']
    if firsts:
        va, fa = cluster_snap([sg['a'] for sg in firsts]); vb, fb = cluster_snap([sg['b'] for sg in lasts])
        for sg, v, f in zip(firsts, va, fa): sg['a'] = v; sg['a_common'] = f
        for sg, v, f in zip(lasts, vb, fb): sg['b'] = v; sg['b_common'] = f
    for l in ls:                                              # where a single word is anchored: at a common left edge, a common right edge, or its centre
        n = len(l['segs'])
        for j, sg in enumerate(l['segs']):
            if len(sg['words']) != 1: continue
            if n > 1: sg['anchor'] = 'l' if j == 0 else ('r' if j == n - 1 else 'c')
            else: sg['anchor'] = 'l' if sg.get('a_common') else ('r' if sg.get('b_common') else 'c')
    return m, slope_page
def figures(P, m, slope_page, F):
    s = ink.scale(P['pno']); out = []
    for f in F.get(P['pno'], []):
        if f['kind'] == 'rule':
            x0, x1, y = f['x0'] / s, f['x1'] / s, f['y'] / s; xm = (x0 + x1) / 2; out.append(dict(kind='rule', x0=float(tx(m, x0, y)), x1=float(tx(m, x1, y)), y=float(y + slope_page * ((m['XL'] + m['XR']) / 2 - xm)), t=max(1.2, f['t'] / s)))
        else:
            x0, y0, x1, y1 = [f[k] / s for k in ('x0', 'y0', 'x1', 'y1')]; xm, ym = (x0 + x1) / 2, (y0 + y1) / 2; cx = float(tx(m, xm, ym)); cy = float(ym + slope_page * ((np.polyval(m['cl'], ym) + np.polyval(m['cr'], ym)) / 2 - xm))
            out.append(dict(kind='figure', x0=cx - (x1 - x0) / 2, y0=cy - (y1 - y0) / 2, w=x1 - x0, h=y1 - y0, file=f['file']))
    return out
def run():
    Ls = {P['pno']: P for P in lay.layers()}; pages = {pno: raw_lines(P) for pno, P in Ls.items()}; cents, kap, blocks, fp = assign_sizes(pages); F = pickle.load(open(D + 'figs.pkl', 'rb')); out = {}
    nres = sum(resplit(Ls[pno], l) for pno in pages for l in pages[pno])
    for pno, P in Ls.items():
        m, sp = layout_page(P, pages[pno]); out[pno] = dict(lines=pages[pno], model=m, slope=sp, figs=figures(P, m, sp, F), mb=P['mb'], pt=P['PTx'] * ink.scale(pno), printed=P['printed'], scale=fp[pno])
    return out, cents, kap, blocks
if __name__ == '__main__':
    out, noms, kap, blocks = run(); pickle.dump(out, open(D + 'layout.pkl', 'wb'))
    rs = [(p, l['li'], r) for p, v in out.items() for l in v['lines'] for r in l.get('resplit', [])]; print(len(rs), 'word boundaries moved:'); [print('  ', r) for r in rs]
    print('type sizes (px per em at 300 dpi; Didot points):', [(round(c, 2), round(c * 0.24 / 1.07007, 2)) for c in noms]); print('em / ascender measure', round(float(kap), 3))
    print('page scales:', {p: round(v['scale'], 3) for p, v in out.items()})
    cnt = collections.Counter(l.get('nominal') and round(l['nominal'], 1) for p in out.values() for l in p['lines']); print('lines per type size (None = own size):', cnt)
    own = [(p, l['li'], l['role'], round(l['size'], 1), round(l['asc'], 1), ' '.join(w['text'] for w in l['words'])[:40]) for p, v in out.items() for l in v['lines'] if not l.get('nominal')]; print(len(own), 'lines with a size of their own:'); [print('  ', o) for o in own[:70]]
