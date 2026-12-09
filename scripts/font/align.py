"""Forced alignment: place the template of every expected sort in every word by local template matching (grey values, no threshold)."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import ink, segment
def prep(T):
    """Templates at both scan resolutions. Positions are those of the template's top-left corner; padl/base locate the ink-left edge and the baseline."""
    out = {}
    for k, t in T.items():
        im = t['img']; h, w = im.shape; im2 = np.pad(im, ((0, h % 2), (0, w % 2)))
        lo = cv2.resize(im2, (im2.shape[1] // 2, im2.shape[0] // 2), interpolation=cv2.INTER_AREA)
        out[k] = {2: dict(img=im, base=t['base'], padl=float(t['padl']), inkw=float(t['inkw'])), 1: dict(img=np.ascontiguousarray(lo), base=t['base'] / 2, padl=t['padl'] / 2, inkw=t['inkw'] / 2)}
    return out
def parab(a, b, c):
    d = a - 2 * b + c
    return 0.0 if d >= -1e-9 else float(np.clip(0.5 * (a - c) / d, -0.5, 0.5))
def locate(D, tpl, xp, yp, dx, dy):
    h, w = tpl.shape; x0 = int(np.floor(xp - dx)); y0 = int(np.floor(yp - dy)); x1 = int(np.ceil(xp + dx)) + w; y1 = int(np.ceil(yp + dy)) + h
    if x0 < 0 or y0 < 0 or x1 > D.shape[1] or y1 > D.shape[0]: return None
    res = cv2.matchTemplate(np.asarray(D[y0:y1, x0:x1], np.float32), tpl, cv2.TM_CCOEFF_NORMED); iy, ix = np.unravel_index(int(res.argmax()), res.shape); v = float(res[iy, ix])
    fx = parab(res[iy, ix - 1], v, res[iy, ix + 1]) if 0 < ix < res.shape[1] - 1 else 0.0
    fy = parab(res[iy - 1, ix], v, res[iy + 1, ix]) if 0 < iy < res.shape[0] - 1 else 0.0
    return x0 + ix + fx, y0 + iy + fy, v
def hypotheses(text, have):
    """Sequences of template keys to try for a word: as written; all capitals as small capitals; a name in small capitals."""
    out = []
    for toks in segment.tokenisations(text):
        if all(t in have for t in toks): out.append(('text', toks)); break
    plain = list(text); cap = lambda c: len(c) == 1 and c.isalpha() and c.isupper(); low = lambda c: c.isalpha() and c.islower()
    if any(cap(c) for c in plain) and not any(low(c) for c in plain):
        k = [c + '.sc' if cap(c) else c for c in plain]
        if all(t in have for t in k): out.append(('allsc', k))
    if sum(low(c) for c in plain) >= 2:
        k = [(c.upper() + '.sc') if low(c) else c for c in plain]
        if all(t in have for t in k): out.append(('name', k))
    return out
class Aligner:
    def __init__(self, T, adv):
        self.T = prep(T); self.pairs = adv['pairs']; self.gap = adv['gap']
    def adv(self, a, b):
        p = self.pairs.get((a, b))
        if p and p[1] >= 3: return p[0]
        return self.T[a][2]['inkw'] + self.gap
    def word(self, D, l, w, s, keys):
        x = float(w['x0']); out = []
        for i, k in enumerate(keys):
            t = self.T[k][s]; yb = ink.base_at(l, x + t['inkw'] / 2); dx = (2.6 if i == 0 else 2.0) * s; dy = 2.2 * s
            r = locate(D, t['img'], x - t['padl'], yb - t['base'], dx, dy)
            if r is None: return None
            xl = r[0] + t['padl']; out.append(dict(key=k, x=xl, y=r[1], v=r[2], base=r[1] + t['base']))
            if i + 1 < len(keys): x = xl + self.adv(k, keys[i + 1]) * s / 2
        return out
    def run(self, classes=('A',), roles=('body',)):
        cl = segment.size_classes(); res = []; st = collections.Counter()
        for P in ink.layers():
            D = ink.dark(P['pno']); s = ink.scale(P['pno'])
            for li, l in enumerate(P['lines']):
                c = cl.get((P['printed'], li))
                if not c or c[0] not in classes or l.get('role') not in roles: continue
                for wi, w in enumerate(l['words']):
                    text = w['text'].replace('​', ''); st['words'] += 1
                    if not text or any(ch.isspace() for ch in text) or any(ch in segment.SKIP for ch in text): st['skip'] += 1; continue
                    best = None
                    for name, keys in hypotheses(text, self.T):
                        a = self.word(D, l, w, s, keys)
                        if a is None: continue
                        vs = [g['v'] for g in a]; end = a[-1]['x'] + self.T[keys[-1]][s]['inkw']; ok = min(vs) >= 0.8 and abs(end - w['x1']) <= 3.0 * s
                        cand = (ok, float(np.mean(vs)), name, a, end - w['x1'])
                        if best is None or cand[:2] > best[:2]: best = cand
                        if ok and name == 'text': break
                    if best is None: st['no template'] += 1; continue
                    ok, mv, name, a, de = best; st['ok' if ok else 'low'] += 1; st['hyp ' + name] += ok
                    for k, g in enumerate(a): g.update(pno=P['pno'], li=li, wi=wi, k=k, n=len(a), s=s, ok=ok, hyp=name, word=text, size=c[0])
                    res.extend(a)
        return res, st
if __name__ == '__main__':
    T = pickle.load(open('/home/claude/font/T1.pkl', 'rb')); adv = pickle.load(open('/home/claude/font/adv0.pkl', 'rb'))
    A = Aligner(T, adv); res, st = A.run(); pickle.dump(res, open('/home/claude/font/align1.pkl', 'wb'), protocol=4)
    print(dict(st)); ok = [g for g in res if g['ok']]; print('glyphs placed', len(res), 'in accepted words', len(ok))
    c = collections.Counter(g['key'] for g in ok); print(' '.join(f'{k}:{n}' for k, n in c.most_common()))
    low = collections.Counter(g['word'] for g in res if not g['ok'] and g['k'] == 0); print('words not accepted (most frequent):', low.most_common(40))
