"""The chain for one text size (class): samples cut by ink groups -> first templates -> forced alignment -> averaged pictures;
then a second pass with templates made from the averaged pictures. Files carry the class letter and the pass number."""
import sys, os, json, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import ink, segment, proto0, templates, align, proto, metrics, baseline
D = '/home/claude/font/'; XHS = segment.XHS; THR = (0.3, 0.38, 0.25, 0.45); ROLES = ('body', 'foot', 'legend')
VOC = json.load(open(D + 'vocab.json')); ITAL = {w for w in VOC['italic'] if len(w) > 1}
STRIP = '.,;:()[]«»“”’\'!?\xa0'
SKIP2 = set('«»“”"…')                     # sorts made of pieces side by side that the cutter cannot take as one group
segment.SKIP = SKIP2
XHS = dict(XHS, H=XHS['A'])                   # 'H': the running heads (small capitals of the main size, page numbers)
def factor(c): return XHS[c] / XHS['A']
def italic_word(text): return text.strip(STRIP) in ITAL
def lines_of(cls, roles=ROLES):
    cl = segment.size_classes()
    for P in ink.layers():
        for li, l in enumerate(P['lines']):
            if cls == 'H':
                if l.get('role') == 'head': yield P, li, l
                continue
            c = cl.get((P['printed'], li))
            if c and c[0] == cls and l.get('role') in roles: yield P, li, l
# ---------------------------------------------------------------- pass 0: samples cut by ink groups
def boot(cls, roles=ROLES):
    S = collections.defaultdict(list); st = collections.Counter(); f = factor(cls)
    for P, li, l in lines_of(cls, roles):
        Dk = ink.dark(P['pno']); s = ink.scale(P['pno'])
        for wi, w in enumerate(l['words']):
            st['words'] += 1
            if italic_word(w['text']): st['italic vocabulary'] += 1; continue
            r = segment.cut_word(Dk, l, w, s, XHS[cls], thrs=THR)
            if r is None: st['not cut'] += 1; continue
            st['cut'] += 1
            for smp in r[1]:
                smp.update(pno=P['pno'], li=li, wi=wi, s=s, word=w['text']); S[smp['sort']].append(smp)
    return dict(S), st
def key_of(smp, f, force_sc=False):
    srt = smp['sort']
    if force_sc: return srt + '.sc' if (len(srt) == 1 and srt.isalpha() and srt.isupper()) else srt
    if len(srt) == 1 and srt.isalpha() and srt.isupper() and ord(srt) < 0x250:
        h = (smp['iy1'] - smp['iy0']) / f; acc = srt in 'ÀÂÉÈÊÔÙÛÎÇ'
        if (50 <= h < 66 and not acc) or (acc and h < 84): return srt + '.sc'
    return srt
def first_templates(S, cls, maxn=500, seed=1):
    f = factor(cls); rng = np.random.default_rng(seed); by = collections.defaultdict(list); H = cls == 'H'
    for v in S.values():
        for s in v:
            q = templates.up2(s) if s['s'] == 1 else s; by[key_of(q, f, H)].append(q)
    T = {}
    for k, ss in by.items():
        hi = [s for s in ss if not s.get('from300')]; lo = [s for s in ss if s.get('from300')]
        if len(lo) > maxn: lo = [lo[i] for i in rng.choice(len(lo), maxn, replace=False)]
        tpl, keep, sc = proto0.build(hi + lo, rounds=3); t = templates.crop(tpl)
        if t is None: continue
        t.update(n=len(hi) + len(lo), kept=int(keep.sum()), score=float(np.median(sc))); T[k] = t
    # distances between ink-left edges of consecutive sorts
    adv = collections.defaultdict(list); gaps = []; W = collections.defaultdict(list)
    for v in S.values():
        for s in v: W[(s['pno'], s['li'], s['wi'])].append(s)
    for w in W.values():
        w.sort(key=lambda s: s['k'])
        for p, q in zip(w, w[1:]):
            m = 2 // p['s']; kp = key_of(templates.up2(p) if p['s'] == 1 else p, f, H); kq = key_of(templates.up2(q) if q['s'] == 1 else q, f, H)
            adv[(kp, kq)].append((q['ix0'] - p['ix0']) * m); gaps.append((q['ix0'] - p['ix1']) * m)
    A = dict(pairs={k: (float(np.median(v)), len(v)) for k, v in adv.items()}, gap=float(np.median(gaps)) if gaps else 8.0 * f)
    return T, A
# ---------------------------------------------------------------- alignment
class Aligner(align.Aligner):
    def __init__(self, T, adv, f=1.0, vmin=0.8):
        super().__init__(T, adv); self.f = f; self.vmin = vmin
    def word2(self, D, l, x_start, s, keys, loose=()):
        """Like align.Aligner.word, with search windows scaled to the size and wider ones for sorts that follow a thin space."""
        x = float(x_start); out = []; f = self.f
        for i, k in enumerate(keys):
            t = self.T[k][s]; yb = ink.base_at(l, x + t['inkw'] / 2); dx = (2.6 if i == 0 else 2.0) * s * max(f, 0.8); dy = 2.2 * s
            if i in loose: x += 5.0 * s * f; dx = 5.5 * s * f
            r = align.locate(D, t['img'], x - t['padl'], yb - t['base'], dx, dy)
            if r is None: return None
            xl = r[0] + t['padl']; out.append(dict(key=k, x=xl, y=r[1], v=r[2], base=r[1] + t['base']))
            if i + 1 < len(keys): x = xl + self.adv(k, keys[i + 1]) * s / 2
        return out
    def hyps(self, text):
        """(name, keys, loose positions). Punctuation set off by a thin space (no-break space in the layer) is placed with a wider window."""
        text = text.replace('‐', '-'); parts = text.split('\xa0'); head = parts[0]; tail = [c for p in parts[1:] for c in p]; out = []
        if not head or any(ch.isspace() for ch in head) or any(ch in SKIP2 for ch in text): return out
        have = self.T; ok = lambda ks: all(k in have for k in ks)
        if not ok(tail): return out
        loose = lambda ks: (len(ks),) if tail else ()
        for toks in segment.tokenisations(head)[:4]:
            if ok(toks): out.append(('text', toks + tail, loose(toks)))
        plain = list(head); cap = lambda c: len(c) == 1 and c.isalpha() and c.isupper(); low = lambda c: c.isalpha() and c.islower()
        if any(cap(c) for c in plain) and not any(low(c) for c in plain):
            k = [c + '.sc' if cap(c) else c for c in plain]
            if ok(k): out.append(('allsc', k + tail, loose(k)))
        if sum(low(c) for c in plain) >= 2:
            k = [(c.upper() + '.sc') if low(c) else c for c in plain]
            if ok(k): out.append(('name', k + tail, loose(k)))
        return out
    def run2(self, cls, roles=ROLES):
        res = []; st = collections.Counter()
        for P, li, l in lines_of(cls, roles):
            Dk = ink.dark(P['pno']); s = ink.scale(P['pno'])
            for wi, w in enumerate(l['words']):
                text = w['text'].replace('​', ''); st['words'] += 1; hs = self.hyps(text) if text else []
                if not hs: st['no hypothesis'] += 1; continue
                best = None
                for name, keys, loose in hs:
                    a = self.word2(Dk, l, w['x0'], s, keys, loose)
                    if a is None: continue
                    vs = [g['v'] for g in a]; end = a[-1]['x'] + self.T[keys[-1]][s]['inkw']; ok = min(vs) >= self.vmin and abs(end - w['x1']) <= 3.0 * s
                    cand = (ok, float(np.mean(vs)), name, a)
                    if best is None or cand[:2] > best[:2]: best = cand
                if best is None: st['off page'] += 1; continue
                ok, mv, name, a = best; st['ok' if ok else 'low'] += 1; st['hyp ' + name] += ok
                for k, g in enumerate(a): g.update(pno=P['pno'], li=li, wi=wi, k=k, n=len(a), s=s, ok=ok, hyp=name, word=text, size=cls, ital=italic_word(text))
                res.extend(a)
        return res, st

# ---------------------------------------------------------------- sorts that the first pass did not give
def tail_samples(A, cls, roles=ROLES):
    """Punctuation set off by a thin space (; : ? !): the word before it is placed with the templates, what follows it is the mark."""
    out = collections.defaultdict(list)
    for P, li, l in lines_of(cls, roles):
        Dk = ink.dark(P['pno']); s = ink.scale(P['pno'])
        for wi, w in enumerate(l['words']):
            text = w['text'].replace('\u200b', '')
            if text.count('\xa0') != 1: continue
            head, tail = text.replace('‐', '-').split('\xa0')
            if len(tail) != 1 or not head or any(ch in SKIP2 or ch.isspace() for ch in head): continue
            toks = next((t for t in segment.tokenisations(head) if all(k in A.T for k in t)), None)
            if toks is None: continue
            a = A.word2(Dk, l, w['x0'], s, toks)
            if a is None or min(g['v'] for g in a) < A.vmin: continue
            end = a[-1]['x'] + A.T[toks[-1]][s]['inkw']; xa = int(np.ceil(end + 1.0 * s)); xb = int(w['x1'] + 3 * s)
            if xb - xa < 3 * s: continue
            xs_ = XHS[cls] * s; yb = ink.base_at(l, (xa + xb) / 2); top, bot = int(round(yb - 2.05 * xs_)), int(round(yb + 0.85 * xs_))
            if top < 0 or bot >= Dk.shape[0] or xb + 6 * s >= Dk.shape[1]: continue
            crop = np.asarray(Dk[top:bot, xa:xb], np.float32); n, lab, stt, cen = cv2.connectedComponentsWithStats((crop > 0.3).astype(np.uint8), connectivity=8); keep = np.zeros(crop.shape, bool)
            for i in range(1, n):
                x, y, cw, ch, ar = stt[i]
                if ar < 5 * s * s or y + ch <= 0.38 * xs_ or x == 0: continue
                keep |= lab == i
            if not keep.any(): continue
            ys, xs = np.nonzero(keep); ix0, ix1, iy0, iy1 = xa + xs.min(), xa + xs.max() + 1, top + ys.min(), top + ys.max() + 1; m = 6 * s
            px0 = ix0 - m; px1 = ix1 + m; big = np.asarray(Dk[top:bot, px0:px1], np.float32).copy()
            near = cv2.dilate(keep.astype(np.uint8), np.ones((2 * s + 1, 2 * s + 1), np.uint8)); full = np.zeros(big.shape, np.uint8)
            c0, c1 = max(px0, xa), min(px1, xb); full[:, c0 - px0:c1 - px0] = near[:, c0 - xa:c1 - xa]           # only what is near the kept ink
            patch = np.where(full > 0, big, 0.0).clip(0, 1.3)
            out[tail].append(dict(sort=tail, patch=(patch * 190).astype(np.uint8), px0=px0, ptop=top, ix0=ix0, ix1=ix1, iy0=iy0, iy1=iy1, base=float(yb), thr=0.3, k=len(toks), n=len(toks) + 1, pno=P['pno'], li=li, wi=wi, s=s, word=text))
    return dict(out)
def extra_samples(cls, chars='ïëüÏËÜ', roles=ROLES):
    """Words with dieresis letters, left out of the first cutting."""
    S = collections.defaultdict(list)
    for P, li, l in lines_of(cls, roles):
        Dk = ink.dark(P['pno']); s = ink.scale(P['pno'])
        for wi, w in enumerate(l['words']):
            if not any(c in chars for c in w['text']) or italic_word(w['text']): continue
            r = segment.cut_word(Dk, l, w, s, XHS[cls], thrs=THR)
            if r is None: continue
            for smp in r[1]:
                if smp['sort'] in chars: smp.update(pno=P['pno'], li=li, wi=wi, s=s, word=w['text']); S[smp['sort']].append(smp)
    return dict(S)
def seed(A, cls, T, roles=ROLES, min_have=3):
    """Templates for sorts that have none yet (or nearly none)."""
    S = tail_samples(A, cls, roles); S2 = extra_samples(cls, roles=roles)
    for k, v in S2.items(): S.setdefault(k, []).extend(v)
    Tn, _ = first_templates(S, cls) if S else ({}, None); added = {}
    for k, t in Tn.items():
        if k not in T or T[k].get('n', 0) < min_have: added[k] = t
    return added, {k: len(v) for k, v in S.items()}
# ---------------------------------------------------------------- averaged pictures
def protos(res, T, cap=1000, keys=None, verbose=False):
    Tp = align.prep(T); by = collections.defaultdict(list)
    for g in res:
        if g['ok']: by[g['key']].append(g)
    lb = proto.line_base_rows([g for g in res if g['ok']], Tp); P = {}
    for k in (keys or sorted(by, key=lambda q: -len(by[q]))):
        if k not in by: continue
        p = proto.build(sorted(by[k], key=lambda g: g['pno']), Tp[k], ink.dark, cap=cap)
        if p is None: continue
        rows = [lb[m] + dy for m, (dx, dy), kp in zip(p['meta'], p['shift'], p['keep']) if kp]; p['base'] = float(np.median(rows)); p['dy_med'] = float(np.median([d[1] for d, kp in zip(p['shift'], p['keep']) if kp])); p['dx_med'] = float(np.median([d[0] for d, kp in zip(p['shift'], p['keep']) if kp]))
        P[k] = {q: v for q, v in p.items() if q not in ('meta', 'shift', 'keep')}
        if verbose: print(k, p['n'], round(p['score'], 3), flush=True)
    return P
def templates_from(P, T, off):
    """Second-pass templates: the averaged pictures on the 600-dpi grid, in the frame of the first template; baseline corrected by the measured offset."""
    out = {}
    for k, t in T.items():
        p = P.get(k)
        if p is None or p['n'] < 3: out[k] = dict(t); continue
        a = p['all']; h, w = a.shape; im = cv2.resize(a, (w // proto.U6, h // proto.U6), interpolation=cv2.INTER_AREA)[proto.MARG:-proto.MARG, proto.MARG:-proto.MARG]
        q = dict(t); q['img'] = np.ascontiguousarray(im, np.float32); q['base'] = t['base'] - off.get(k, 0.0); q['n'] = p['n']; q['from_proto'] = True; out[k] = q
    return out
def adv_from(res, f):
    P = metrics.pairs(res); return dict(pairs={k: (float(np.median(v)), len(v)) for k, v in P.items()}, gap=8.0 * f)
def save(obj, name): pickle.dump(obj, open(D + name, 'wb'), protocol=4)
def load(name): return pickle.load(open(D + name, 'rb'))
def pass1(cls, roles=ROLES):
    f = factor(cls); S, st = boot(cls, roles); print(cls, 'samples:', dict(st), '| sorts', len(S), flush=True); save(S, f'boot_{cls}.pkl')
    T, adv = first_templates(S, cls); save(T, f'T1_{cls}.pkl'); save(adv, f'adv0_{cls}.pkl'); print(cls, 'templates', len(T), flush=True)
    A = Aligner(T, adv, f); res, st = A.run2(cls, roles); save(res, f'align1_{cls}.pkl'); print(cls, 'alignment 1:', dict(st), flush=True)
    P = protos(res, T); save(P, f'P1_{cls}.pkl'); off, sd, cnt = baseline.refine(res); save(dict(off=off, sd=sd), f'baseline1_{cls}.pkl'); print(cls, 'averaged pictures', len(P), flush=True)
def pass2(cls, roles=ROLES, tag1='1', tag2='2', vmin=0.8):
    f = factor(cls); sfx = '' if (cls == 'A' and tag1 == '1') else f'_{cls}'
    T = load(f'T{tag1}{sfx}.pkl'); P = load(f'P{tag1}{sfx}.pkl'); off = load(f'baseline{tag1}{sfx}.pkl')['off']; res1 = load(f'align{tag1}{sfx}.pkl')
    T2 = templates_from(P, T, off); adv = adv_from(res1, f)
    added, cnt = seed(Aligner(T2, adv, f, vmin), cls, T2, roles); T2.update(added); print(cls, 'new templates:', {k: cnt.get(k) for k in added}, flush=True); save(T2, f'T{tag2}_{cls}.pkl')
    A = Aligner(T2, adv, f, vmin); res, st = A.run2(cls, roles); save(res, f'align{tag2}_{cls}.pkl'); print(cls, f'alignment {tag2}:', dict(st), flush=True)
    c = collections.Counter(g['key'] for g in res if g['ok']); print('  ', ' '.join(f'{k}:{n}' for k, n in c.most_common()), flush=True)
    P2 = protos(res, T2); save(P2, f'P{tag2}_{cls}.pkl'); off, sd, cnt = baseline.refine(res); save(dict(off=off, sd=sd), f'baseline{tag2}_{cls}.pkl'); print(cls, 'averaged pictures', len(P2), flush=True)
if __name__ == '__main__':
    what, cls = sys.argv[1], sys.argv[2]
    if what == 'pass1': pass1(cls)
    elif what == 'pass2': pass2(cls, tag1=sys.argv[3] if len(sys.argv) > 3 else '1', tag2=sys.argv[4] if len(sys.argv) > 4 else '2')
