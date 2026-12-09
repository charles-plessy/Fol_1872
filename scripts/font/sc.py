"""Small capitals of the main size in the text (author names, headings): located with templates. The 13 letters that occur in the running
heads have good templates; for the other letters a reduced copy of the capital serves as a first template. The last letter of a word can
be taken as 'what remains' when it has no template (Y)."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import pipe, ink, segment, align
SC = 0.765; WIDE = 1.05                       # small capital / capital: height ratio, extra width
BLIND = {'W.sc': 62.0}                        # sorts stepped over when placing (ink width, 600-dpi px)
NAMES = set(pipe.VOC['smallcaps']) | {'Eschricht', 'Eysenhardt', 'Krohn', 'Forskal'}
def scaled(t, fx, fy):
    im = cv2.resize(t['img'], None, fx=fx, fy=fy, interpolation=cv2.INTER_AREA)
    return dict(img=np.ascontiguousarray(im, np.float32), base=t['base'] * fy, padl=t['padl'] * fx, inkw=t['inkw'] * fx, inkh=t.get('inkh', t['img'].shape[0] - 6) * fy, padt=t.get('padt', 3) * fy, derived=True, n=0)
def templates(zoom=1.0):
    TA = pipe.load('T2_A.pkl'); TH = pipe.templates_from(pipe.load('P1_H.pkl'), pipe.load('T1_H.pkl'), pipe.load('baseline1_H.pkl')['off']); T = {}
    for k, t in TA.items():
        if len(k) == 1 and k.isupper(): T[k] = dict(t)
    for k, t in TH.items():
        if k.endswith('.sc'): T[k] = dict(t, real=True)
    for k in list(T):
        if len(k) == 1 and k + '.sc' not in T: T[k + '.sc'] = scaled(T[k], SC * WIDE, SC)
    for k in ('R', 'N'):                                                           # capitals with poor or no template: enlarged small capital
        if k + '.sc' in TH: T[k + '_d'] = scaled(TH[k + '.sc'], 1 / SC / WIDE, 1 / SC)
    for k, t in TA.items():
        if k in ',.;:)(-’': T[k] = dict(t)
    import os, rare
    if os.path.exists(pipe.D + 'Psc1.pkl'):                                        # real small capitals found in a first round replace the reduced capitals
        for k, p in pipe.load('Psc1.pkl').items():
            if p['n'] >= 3 and not T.get(k, {}).get('real'):
                t = rare.to_template(p)
                if t: T[k] = t
    if zoom != 1.0: T = {k: dict(scaled(t, zoom, zoom), real=t.get('real', False)) for k, t in T.items()}
    return T
def candidates():
    cl = segment.size_classes()
    for P in ink.layers():
        for li, l in enumerate(P['lines']):
            if l.get('role') in ('head', 'figletter', 'fignum'): continue
            for wi, w in enumerate(l['words']):
                t = w['text']; core = t.strip(pipe.STRIP)
                if core in NAMES or (len(core) >= 4 and core.isalpha() and core.isupper() and not set(core) <= set('IVXLCM')): yield P, li, l, wi, w, core
def place(Tp, D, l, w, s, keys, zoom=1.0, gap=9.0):
    """Sequential placement with wide windows (the names are often letter-spaced)."""
    x = float(w['x0']); out = []
    for i, k in enumerate(keys):
        if k not in Tp: out.append(None); break
        if k in BLIND and i > 0:                                                    # no usable template: step over the expected width
            wd = BLIND[k] * zoom * s / 2; out.append(dict(key=k, x=x + 1.0 * s, y=0.0, v=-1.0, base=float(ink.base_at(l, x)), real=False, blind=True)); x = x + wd + (gap + 2.5) * zoom * s / 2; continue
        t = Tp[k][s]; yb = ink.base_at(l, x + t['inkw'] / 2); dx = (3.0 if i == 0 else 4.5) * s * zoom; dy = 2.5 * s
        r = align.locate(D, t['img'], x - t['padl'], yb - t['base'], dx, dy)
        if r is None: return None
        xl = r[0] + t['padl']
        if r[2] < 0.5 and i > 0: xl = x                                              # not found: keep the expected place and go on
        out.append(dict(key=k, x=xl, y=r[1], v=r[2], base=r[1] + t['base'], real=bool(Tp[k][2].get('real'))))
        x = xl + (t['inkw'] + (gap + 2.5) * zoom * s / 2)
    return out
def run(zoom=1.0, vreal=0.78):
    T = templates(zoom); Tp = align.prep(T)
    for k in T: Tp[k][2]['real'] = T[k].get('real', False)
    res = []; st = collections.Counter(); words = []
    for P, li, l, wi, w, core in candidates():
        Dk = ink.dark(P['pno']); s = ink.scale(P['pno']); st['words'] += 1; trail = w['text'][w['text'].index(core[0]) + len(core):]; lead = w['text'][:w['text'].index(core[0])]
        if lead: continue
        first = [core[0], core[0] + '.sc'] + ([core[0] + '_d'] if core[0] + '_d' in T else []); best = None
        for f0 in first:
            if f0 not in T: continue
            keys = [f0] + [c.upper() + '.sc' for c in core[1:]]; a = place(Tp, Dk, l, w, s, keys, zoom)
            if a is None: continue
            got = [g for g in a if g is not None and not g.get('blind')]; real = [g['v'] for g in got[1:] if g['real']]; sc = float(np.median(real)) if len(real) >= 2 else float(np.mean([g['v'] for g in got])) - 0.08
            if best is None or sc > best[0]: best = (sc, a, keys)
        if best is None: continue
        sc, a, keys = best; ok = sc >= vreal; st['small capitals' if ok else 'other'] += 1; words.append((core, P['pno'], round(sc, 2), ok))
        if not ok: continue
        for i, g in enumerate(a):
            if g is None:
                # the letter without template: what remains up to the end of the word (first ink group)
                prev = a[i - 1]; xa = int(np.ceil(prev['x'] + Tp[prev['key']][s]['inkw'] + 1.5 * s)); xb = int(w['x1'] + 2 * s); yb = ink.base_at(l, xa); top = int(yb - 70 * zoom * s / 2); bot = int(yb + 12 * s / 2)
                crop = np.asarray(Dk[top:bot, xa:xb], np.float32); groups, lab = segment.groups_of(crop > 0.3, 0, crop.shape[1], s, amin=5 * s * s)
                groups = [q for q in groups if (q['y1'] - q['y0']) > 30 * zoom * s / 2]
                if groups and i == len(keys) - 1:
                    q = groups[0]; res.append(dict(key=keys[i], x=float(xa + q['x0']), base=float(yb), v=0.0, pno=P['pno'], li=li, wi=wi, k=i, s=s, word=w['text'], zoom=1 / zoom, resid=True))
                break
            res.append(dict(key=g['key'].replace('_d', ''), x=g['x'], base=g['base'], v=g['v'], real=g['real'], blind=g.get('blind', False), pno=P['pno'], li=li, wi=wi, k=i, s=s, word=w['text'], zoom=1 / zoom))
    return res, st, words
if __name__ == '__main__':
    zoom = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0; tag = sys.argv[2] if len(sys.argv) > 2 else ''; res, st, words = run(zoom); print(dict(st)); pipe.save(res, f'sc_inst_{zoom:.2f}{tag}.pkl'); pipe.save(words, f'sc_words_{zoom:.2f}{tag}.pkl')
    print('accepted:', collections.Counter(w[0] for w in words if w[3]).most_common()); print('rejected:', [(w[0], w[1], w[2]) for w in words if not w[3]])
    c = collections.Counter(g['key'] for g in res); print(' '.join(f'{k}:{n}' for k, n in sorted(c.items())))
    low = collections.defaultdict(list)
    for g in res: low[g['key']].append(round(g['v'], 2))
    print('scores of derived templates:', {k: v for k, v in sorted(low.items()) if k.endswith('.sc') and k[0] in 'BFGHKMOVWXYQJ'})
