"""Assemble the roman font of the main text size from all sources.
Sources of a glyph (recorded in 'src'):
  text    averaged instances of the main-size text (second pass)
  text+heads   the same, merged with the page numbers of the running heads (figures)
  heads+names  small capitals: running heads and author names / headings
  pooled  rare capitals: instances of all text sizes brought to the main size
  derived a scaled or combined copy of another glyph (stated in 'from')"""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import pipe, outline, glyphs, proto, shape, fontbuild, rare
U = outline.U600; U6 = proto.U6
SC_H, SC_W = 0.704, 0.740                      # small capital / capital: height and width (measured on well-sampled letters)
# ------------------------------------------------------------------ helpers on contours
def xf(cs, sx=1.0, sy=1.0, tx=0.0, ty=0.0):
    f = lambda p: (p[0] * sx + tx, p[1] * sy + ty); out = [(f(s), [(t[0],) + tuple(f(q) for q in t[1:]) for t in segs]) for s, segs in cs]
    return [glyphs.reverse(c) for c in out] if sx * sy < 0 else out
def bbox(cs): return glyphs.bounds(cs)
def cbox(c): return glyphs.bounds([c])
def left_bottom(cs, frac=0.35):
    """Lowest point of the left part of a glyph (for letters whose left foot stands on the baseline)."""
    l, b, r, t = bbox(cs); lim = l + (r - l) * frac; ys = []
    for s, segs in cs:
        for p in [s] + [q[-1] for q in segs]:
            if p[0] <= lim: ys.append(p[1])
    return min(ys) if ys else b
# ------------------------------------------------------------------ 1. main-size text
def main_glyphs():
    P = pipe.load('P2_A.pkl'); T = pipe.load('T2_A.pkl'); off = pipe.load('baseline2_A.pkl')['off']; G = pipe.load('G2_A.pkl')
    return P, T, off, G
def merge_digits(P, T, off):
    """Figures: text instances and page numbers of the running heads, registered on each other and averaged with weights n."""
    PH = pipe.load('P1_H.pkl'); TH = pipe.load('T1_H.pkl'); offH = pipe.load('baseline1_H.pkl')['off']; out = {}; shifts = []
    def frame(p, t, o, k): return (proto.MARG + t['padl']) * U6, (proto.MARG + t['base'] - o.get(k, 0.0)) * U6
    def place(img, xr, br, W, Hh, ox, oy):
        M = np.float32([[1, 0, ox - xr], [0, 1, oy - br]]); return cv2.warpAffine(img.astype(np.float32), M, (W, Hh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    W, Hh, ox, oy = 420, 470, 60.0, 370.0; todo = []
    for k in '0123456789':
        a = P.get(k); h = PH.get(k); ia = ih = None
        if a is not None and k in T: ia = place(a['all'], *frame(a, T[k], off, k), W, Hh, ox, oy)
        if h is not None and k in TH: ih = place(h['all'], *frame(h, TH[k], offH, k), W, Hh, ox, oy)
        if ia is not None and ih is not None:
            r = 14; res = cv2.matchTemplate(ih, ia[r:-r, r:-r], cv2.TM_CCOEFF_NORMED); _, mx, _, loc = cv2.minMaxLoc(res); dx, dy = r - loc[0], r - loc[1]; shifts.append((dx, dy, a['n'], h['n']))
            ih2 = np.roll(np.roll(ih, dy, axis=0), dx, axis=1); na, nh = a['n'], h['n']; out[k] = dict(all=(ia * na + ih2 * nh) / (na + nh), n=na + nh, xr=ox, br=oy, src='text+heads', parts=(na, nh), match=float(mx))
        elif ia is not None: out[k] = dict(all=ia, n=a['n'], xr=ox, br=oy, src='text', parts=(a['n'], 0))
        elif ih is not None: todo.append((k, ih, h['n']))
    mdx = int(round(np.median([s[0] for s in shifts]))); mdy = int(round(np.median([s[1] for s in shifts])))
    for k, ih, n in todo: out[k] = dict(all=np.roll(np.roll(ih, mdy, axis=0), mdx, axis=1), n=n, xr=ox, br=oy, src='heads', parts=(0, n))
    return out, shifts
# ------------------------------------------------------------------ 2. the composite W
def mask_of(p, t, off, k):
    """Clean ink image (grid UP x fine) of a main-size sort, with its reference column and baseline row (fine px)."""
    br = (proto.MARG + t['base'] - off.get(k, 0.0)) * U6; xr = (proto.MARG + t['padl']) * U6; up = outline.UP
    box = [v * up for v in ((proto.MARG + t['padl'] - 1) * U6, 0, (proto.MARG + t['padl'] + t['inkw'] + 1) * U6, 10 ** 6)]
    m = outline.clean(shape.ink_mask(p['all'], n=p['n'], up=up, post=glyphs.post_for(p['n'])), box); return m, xr, br
def composite_w(P, T, off, d_units, v='V'):
    """W as two V overlapping by d (font units): the usual construction in this kind of face; d is taken from the real W."""
    m, xr, br = mask_of(P[v], T[v], off, v); up = outline.UP; d = int(round(d_units / outline.K)); H, W = m.shape
    big = np.zeros((H, W + d + 8), bool); big[:, :W] |= m; big[:, d:d + W] |= m
    cs = glyphs.orient(outline.trace_units(big, br, xr)); return cs
# ------------------------------------------------------------------ 3. accents
def split_accent(cs, above=None, below=None):
    """(body, accent): contours wholly above a height (or below one) are the accent."""
    acc = [c for c in cs if (above is not None and cbox(c)[1] >= above) or (below is not None and cbox(c)[3] <= below)]
    body = [c for c in cs if c not in acc]; return body, acc
def put_accent(base_cs, acc, top_of_base, src_top, squeeze=1.0, centre=None, x_shift=0.0):
    """Accent placed over a base glyph: horizontally centred on the base (or on 'centre'), raised by the difference of the tops."""
    l, b, r, t = bbox(base_cs); al, ab, ar, at = bbox(acc); cx = centre if centre is not None else (l + r) / 2
    return base_cs + xf(acc, tx=cx - (al + ar) / 2 + x_shift, ty=(top_of_base - src_top) * squeeze)
# ------------------------------------------------------------------ 4. spacing tables
STEM_L = set('BDEFHIKLMNPR'); ROUND_L = set('CGOQ'); DIAG_L = set('AVWXY')
STEM_R = set('HIMNU'); ROUND_R = set('DOQBPS'); OPEN_R = set('CEFGLTKXZVWYR')
def cap_lsb(ch, known): return known.get('I', 48.0) if ch in STEM_L else known.get('O', 50.0) if ch in ROUND_L else known.get('A', 33.0) if ch in DIAG_L else {'T': 38.0, 'S': 45.0, 'J': 50.0, 'Z': 40.0, 'U': 48.0}.get(ch, 45.0)
def cap_rsb(ch, known): return known.get('I', 44.0) if ch in STEM_R else known.get('O', 46.0) if ch in ROUND_R else 34.0 if ch in OPEN_R else {'A': 50.0, 'J': 50.0}.get(ch, 40.0)
BASE = {'É': 'E', 'È': 'E', 'Ê': 'E', 'Ë': 'E', 'À': 'A', 'Â': 'A', 'Ä': 'A', 'Ç': 'C', 'Ô': 'O', 'Ö': 'O', 'Î': 'I', 'Ï': 'I', 'Ù': 'U', 'Û': 'U', 'Ü': 'U'}
FLAT = set('nmihlrfkxzILPEFTDHKNBRMXZAY')            # stand on the baseline with a flat foot or serif
def build(path='/home/claude/font/Fol1872-Roman.otf', family_name='Fol 1872', version='1.0', verbose=True):
    P, T, off, G = main_glyphs(); F = pipe.load('spacing2.pkl'); A, L = F['A'], F['L']; R = {}                # R: final glyph records
    # gauges of the main text
    dy0 = -float(np.median([G[k]['box'][1] for k in 'nmihlrfxzILPE'])); cs_ = []
    for k in 'oxvOIXAV.':
        l, b, r, t = G[k]['box']; cs_.append((A[k] - r / U - L[k] - l / U) / 2)
    C = float(np.median(cs_))
    npair = lambda what, k: F['n'].get((what, k), (0, 0))[0]; ncross = lambda what, k: F['n'].get((what, k), (0, 0))[1]
    def measured(k, box):
        l, b, r, t = box; iscap = len(k) == 1 and k.isalpha() and k.isupper()
        okL = k in L and (npair('L', k) >= 4 if iscap else npair('L', k) + ncross('L', k) / 12.0 >= 4); okA = k in A and npair('A', k) + ncross('A', k) / 12.0 >= 4
        return ((L[k] + C) * U + l) if okL else None, ((A[k] - C) * U - r) if okA else None
    def add(k, cs, lsb, rsb, src, n, **kw):
        l, b, r, t = bbox(cs); cs = xf(cs, tx=lsb - l); R[k] = dict(contours=cs, box=bbox(cs), adv=lsb + (r - l) + rsb, lsb=lsb, rsb=rsb, src=src, n=n, **kw)
    skip_main = set('HKNBQRZWY0123456789*°º¹²') | {k for k in G if k.endswith('.sc') or (len(k) == 1 and 0x370 <= ord(k) <= 0x3FF)} | {'‐', '′', 'ü', 'û'}
    capL = {}; capR = {}
    for k, g in G.items():
        if k in skip_main: continue
        cs = xf(g['contours'], ty=dy0); ls, rs = measured(k, g['box'])
        if len(k) == 1 and k.isalpha() and k.isupper():
            if ls is not None: capL[k] = ls
            if rs is not None: capR[k] = rs
        R[k] = dict(raw=cs, ls=ls, rs=rs, n=g['n'], src='text')
    # capitals: bearings from the measurements where they exist, else from letters with the same kind of side
    for k in list(R):
        r_ = R.pop(k); cs = r_['raw']; ls, rs = r_['ls'], r_['rs']; base = BASE.get(k, k)
        if len(base) == 1 and base.isalpha() and base.isupper():
            if ls is None: ls = cap_lsb(base, capL)
            if rs is None: rs = cap_rsb(base, capR)
        elif k == 'w': ls, rs = R_bear['v'] if False else (None, None)
        if ls is None or rs is None:
            ref = {'w': 'v', ';': ',', ':': '.', '?': None, 'ï': 'i', '—': None}.get(k)
            if k == '—': ls = ls if ls is not None else 0.0; rs = rs if rs is not None else 0.0
            elif k == '?': ls, rs = 45.0, 45.0
            elif ref and ref in G:
                l2, r2 = measured(ref, G[ref]['box']); ls = ls if ls is not None else l2; rs = rs if rs is not None else r2
        if ls is None: ls = 40.0
        if rs is None: rs = 40.0
        add(k, cs, ls, rs, 'text', r_['n'])
    for k in (';', ':'):                                         # in the print these stand after a thin space; here they get the bearings of , and .
        ref = ',' if k == ';' else '.'
        if k in R: add(k, R[k]['contours'], R[ref]['lsb'], R[ref]['rsb'], 'text', R[k]['n'], note='bearings of ' + ref)
    # figures: text + heads, all on the half-em body
    Pd = pipe.load('Pdigits.pkl'); Gd = glyphs.trace_pooled(Pd)
    for k, g in Gd.items():
        cs = xf(g['contours'], ty=dy0); l, b, r, t = bbox(cs); ls = (L[k] + C) * U + l if k in L else None; w = r - l
        if ls is None or k == '9': ls = (500 - w) / 2
        tot = 500.0; rs0 = (A[k] - C) * U - r if k in A else tot - ls - w; sh = (tot - (ls + w + rs0)) / 2; add(k, cs, ls + sh, tot - (ls + sh) - w, Pd[k]['src'], Pd[k]['n'], parts=Pd[k]['parts'])
    # rare capitals pooled over the sizes
    Gc = pipe.load('Gcaps.pkl'); otop = R['O']['box'][3]
    for k in 'HKNBRZQ':
        g = Gc[k]; cs = g['contours']
        dy = -(left_bottom(cs) if k in 'N' else bbox(cs)[1]) if k != 'Q' else otop - bbox(cs)[3]
        add(k, xf(cs, ty=dy), cap_lsb(k, capL), capR.get(k) if (k in capR and npair('A', k) >= 8) else cap_rsb(k, capR), 'pooled', g['n'])
    # w: two v (7 instances of its own are too few for a clean outline); the offset from the width of the real w
    if 'w' in R:
        wreal = G['w']['box'][2] - G['w']['box'][0]; vb = G['v']['box']; dw = wreal - (vb[2] - vb[0]); cs = xf(composite_w(P, T, off, dw, 'v'), ty=dy0)
        add('w', cs, R['v']['lsb'], R['v']['rsb'], 'derived', 0, **{'from': f"two v, offset {dw:.0f} units from the width of the real w ({G['w']['n']} instances)"})
    # W: two V; the offset from the width of the real W (2 instances)
    wreal = Gc['W']['box'][2] - Gc['W']['box'][0]; vbox = G['V']['box']; d = wreal - (vbox[2] - vbox[0]); cs = xf(composite_w(P, T, off, d), ty=dy0)
    add('W', cs, R['V']['lsb'], R['V']['rsb'], 'derived', 0, **{'from': f'two V, offset {d:.0f} units from the width of the real W (2 instances)'})
    # small capitals
    Gs = pipe.load('Gsc2.pkl'); sc_src = {}
    for k, g in Gs.items():
        ch = k[0]; cs = g['contours']; n = g['n']
        if ch in 'WX' or (n < 8 and ch in R and R[ch]['n'] >= 2 * n and ch not in 'M'): continue         # few instances: the reduced capital is used instead
        flat = BASE.get(ch, ch) in FLAT; dy = -(left_bottom(cs) if ch in 'NM' else bbox(cs)[1]) if flat else None
        sc_src[k] = (cs, dy, n)
    flat_tops = [bbox(xf(cs, ty=dy))[3] for k, (cs, dy, n) in sc_src.items() if dy is not None and k[0] in 'EILPDTHF']; sc_top = float(np.median(flat_tops)); cap_top = float(np.median([R[k]['box'][3] for k in 'EILPDT']))
    for k, (cs, dy, n) in sc_src.items():
        ch = BASE.get(k[0], k[0])
        if dy is None:                                           # round letters: the overshoot of the capital, reduced
            ov = (R[ch]['box'][1] if ch in R else -18.0) * SC_H; dy = ov - bbox(cs)[1]
        add(k, xf(cs, ty=dy), cap_lsb(ch, capL) * 0.85, (capR.get(ch) or cap_rsb(ch, capR)) * 0.85, 'heads+names', n)
    # Y: no capital Y in the print; the small capital Y enlarged
    if 'Y.sc' in R: add('Y', xf(R['Y.sc']['contours'], sx=1 / SC_W, sy=1 / SC_H), cap_lsb('Y', capL), cap_rsb('Y', capR), 'derived', 0, **{'from': f"small capital Y ({R['Y.sc']['n']} instances) enlarged"})
    # small capitals without (enough) instances: reduced capitals
    for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        k = ch + '.sc'
        if k in R or ch not in R: continue
        add(k, xf(R[ch]['contours'], sx=SC_W, sy=SC_H), cap_lsb(ch, capL) * 0.85, R[ch]['rsb'] * 0.85, 'derived', 0, **{'from': f'capital {ch} reduced'})
    # the long dash: the accepted instances came from lines of a smaller type, so it is taken from the six dashes of the main-size text (pooled)
    gd = pipe.load('Gdash.pkl')['—']; cs = xf(gd['contours'], ty=dy0); w = bbox(cs)[2] - bbox(cs)[0]; sb = max(0.0, (1000 - w) / 2)
    add('—', cs, sb, sb, 'pooled', gd['n'], note='body taken as 1 em'); add('–', xf(cs, sx=0.5), sb, sb, 'derived', 0, **{'from': 'long dash at half length'})
    # accents
    xtop = bbox(split_accent(R['é']['contours'], above=500)[0])[3]; ACC = {}; lim = xtop + 8
    for name, srck in (('acute', 'é'), ('grave', 'è'), ('circ', 'ê'), ('dier', 'ï')):
        if srck in R:
            body, acc = split_accent(R[srck]['contours'], above=lim)
            if acc: ACC[name] = acc
    comp = {'ë': ('e', 'dier'), 'ü': ('u', 'dier'), 'ö': ('o', 'dier'), 'ä': ('a', 'dier'), 'û': ('u', 'circ'), 'â': ('a', 'circ'),
            'É': ('E', 'acute'), 'È': ('E', 'grave'), 'Ê': ('E', 'circ'), 'Ë': ('E', 'dier'), 'À': ('A', 'grave'), 'Â': ('A', 'circ'), 'Ä': ('A', 'dier'), 'Ô': ('O', 'circ'), 'Ö': ('O', 'dier'),
            'Î': ('I', 'circ'), 'Ï': ('I', 'dier'), 'Ù': ('U', 'grave'), 'Û': ('U', 'circ'), 'Ü': ('U', 'dier')}
    for k, (b, a) in comp.items():
        if b in R and a in ACC and (k not in R or R[k]['n'] < 8):
            top = R[b]['box'][3] if b.isupper() else xtop; cs = put_accent(R[b]['contours'], ACC[a], cap_top if b.isupper() else xtop, xtop)
            add(k, cs, R[b]['lsb'], R[b]['rsb'], 'derived', 0, **{'from': f'{b} with the accent of {dict(acute="é", grave="è", circ="ê", dier="ï")[a]}'})
    for k, (b, a) in list(comp.items()):
        if b.isupper() and k in R and k + '.sc' not in R and b + '.sc' in R:
            cs = put_accent(R[b + '.sc']['contours'], xf(ACC[a], sx=0.9, sy=0.9), sc_top, xtop * 0.9); add(k + '.sc', cs, R[b + '.sc']['lsb'], R[b + '.sc']['rsb'], 'derived', 0, **{'from': f'small capital {b} with an accent'})
    # quotation marks from the apostrophe
    q = R['’']; l, b, r, t = q['box']; w = r - l
    add('‘', xf(q['contours'], sx=-1, sy=-1, tx=l + r, ty=b + t), q['rsb'], q['lsb'], 'derived', 0, **{'from': 'apostrophe turned'})
    add('”', q['contours'] + xf(q['contours'], tx=w * 1.45), q['lsb'], q['rsb'], 'derived', 0, **{'from': 'two apostrophes'})
    add('“', R['‘']['contours'] + xf(R['‘']['contours'], tx=w * 1.45), q['rsb'], q['lsb'], 'derived', 0, **{'from': 'two turned apostrophes'})
    R['_info'] = dict(C=C, dy0=dy0, capL=capL, capR=capR, sc_top=sc_top, cap_top=cap_top, d_w=d, xtop=xtop)
    return R
FEA_LIGA = ('ffi', 'ff', 'fi', 'fl')
def features(R):
    gn = fontbuild.gname; lines = ['languagesystem DFLT dflt;', 'languagesystem latn dflt;', 'feature liga {']
    for k in FEA_LIGA:
        if k in R: lines.append(f'  sub {" ".join(k)} by {gn(k)};')
    lines.append('} liga;'); low = []; up = []
    for k in R:
        if k.endswith('.sc') and len(k) == 4:
            ch = k[0]
            if ch in R: up.append((gn(ch), gn(k)))
            if ch.lower() != ch and ch.lower() in R: low.append((gn(ch.lower()), gn(k)))
    lines.append('feature smcp {'); lines += [f'  sub {a} by {b};' for a, b in low]; lines.append('} smcp;')
    lines.append('feature c2sc {'); lines += [f'  sub {a} by {b};' for a, b in up]; lines.append('} c2sc;')
    # the f overhangs its body (a kerned sort, as in the metal type); before tall or raised glyphs that have no ligature a small space is added, as a compositor did by hand
    tall = [gn(k) for k in ('b', 'h', 'k', 'l', 'ï', 'î', '’', '”', '‘', '“', ')', '?') if k in R] + [gn(k) for k in R if len(k) == 1 and k.isalpha() and k.isupper()]
    lines.append('feature kern {')
    for k in ('f', 'ff'):
        if k in R and R[k]['rsb'] < 0: lines.append(f"  pos {gn(k)} [{' '.join(tall)}] {int(round(-R[k]['rsb'] + 25))};")
    lines.append('} kern;'); return '\n'.join(lines) + '\n'

def make_font(R, path, family_name='Fol 1872', style='Regular', version='1.0'):
    G = {k: dict(contours=v['contours'], box=v['box'], adv=v['adv']) for k, v in R.items() if not k.startswith('_')}
    notes = 'Outlines traced from averaged scans of a text printed in 1871-1872 (H. Fol, Etudes sur les Appendiculaires du detroit de Messine).'
    order, boxes = fontbuild.make(G, path, family=family_name, style=style, version=version, space=333, asc=740, desc=-260, gap=234, xh=460, caph=690, fea=features(R), notes=notes, hhea=(920, -260, 54),
                                  spaces={0x2009: 125, 0x202F: 125, 0x2002: 500, 0x2003: 1000}, extra_cmap={0x22: '”', 0x2212: '–'})
    return order
if __name__ == '__main__':
    R = build(); info = R.pop('_info'); pipe.save(dict(R, _info=info), 'R1.pkl'); order = make_font(R, '/home/claude/font/Fol1872-Roman.otf'); print(len(order), 'glyphs in the font'); print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in info.items() if k not in ('capL', 'capR')})
    print('glyphs', len(R), collections.Counter(v['src'] for v in R.values()))
    print('capital bearings measured: left', {k: round(v) for k, v in info['capL'].items()}, 'right', {k: round(v) for k, v in info['capR'].items()})
    for grp in ('ABCDEFGHIJKLMNOPQRSTUVWXYZ', [c + '.sc' for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'] + ['É.sc'], '0123456789', '.,;:?-—’()'):
        print('  ' + ' '.join(f"{k}:{R[k]['lsb']:.0f}/{R[k]['adv']:.0f}/{R[k]['rsb']:.0f}[{R[k]['src'][0]}{R[k]['n']}]" for k in grp if k in R))
