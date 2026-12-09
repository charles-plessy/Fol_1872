"""Spacing of the sorts from the measured positions. Units: 600-dpi px.
Within a word the distance between the ink-left edges of two consecutive sorts is A[a] + L[b] (A: ink-left edge to the right side of the
body, L: left side bearing). Across a word space it is A[a] + S + L[b], with one space S per line (the lines are justified)."""
import sys, collections, numpy as np
sys.path.insert(0, '/home/claude/font'); import metrics, pipe
def words_of(res):
    W = collections.defaultdict(list)
    for g in res:
        if g['ok']: W[(g['pno'], g['li'], g['wi'])].append(g)
    for v in W.values(): v.sort(key=lambda g: g['k'])
    return W
def observations(res, loose_tail=True):
    """Pairs inside words (not across a thin space) and pairs across word spaces."""
    W = words_of(res); P = collections.defaultdict(list); X = []; T = collections.defaultdict(list)
    for (pno, li, wi), w in W.items():
        nb = w[0]['word'].count('\xa0'); m = 2.0 / w[0]['s']
        for i, (a, b) in enumerate(zip(w, w[1:])):
            d = (b['x'] - a['x']) * m
            if nb and i == len(w) - 2: T[b['key']].append((a['key'], d))          # before a mark set off by a thin space
            else: P[(a['key'], b['key'])].append(d)
        nx = W.get((pno, li, wi + 1))
        if nx: X.append(((pno, li), w[-1]['key'], nx[0]['key'], (nx[0]['x'] - w[-1]['x']) * m))
    return P, X, T
def fit(res, extra_pairs=None, nmin=8):
    P, X, T = observations(res)
    if extra_pairs:
        for k, v in extra_pairs.items(): P[k].extend(v)
    A, L, resid, nA, nL = metrics.fit(P); A = dict(A); L = dict(L)
    okA = {k for k in A if nA.get(k, 0) >= nmin}; okL = {k for k in L if nL.get(k, 0) >= nmin}
    # space of each line from the well-determined sorts
    by = collections.defaultdict(list)
    for ln, a, b, d in X:
        if a in okA and b in okL: by[ln].append(d - A[a] - L[b])
    S = {ln: float(np.median(v)) for ln, v in by.items() if len(v) >= 3}
    ca = collections.defaultdict(list); cb = collections.defaultdict(list)
    for ln, a, b, d in X:
        if ln not in S: continue
        if b in okL: ca[a].append(d - S[ln] - L[b])
        if a in okA: cb[b].append(d - S[ln] - A[a])
    src = {}
    def combine(k, tab, n_pair, cross, what):
        v1 = tab.get(k); n1 = n_pair.get(k, 0); c = cross.get(k, []); n2 = len(c)
        if n1 == 0 and n2 == 0: return None
        w1 = n1 / 1.0 ** 2; w2 = n2 / 3.5 ** 2; v2 = float(np.median(c)) if n2 else 0.0
        src[(what, k)] = (n1, n2); return ((v1 or 0.0) * w1 + v2 * w2) / (w1 + w2)
    keys = set(A) | set(L) | set(ca) | set(cb); A2 = {}; L2 = {}
    for k in keys:
        a = combine(k, A, nA, ca, 'A'); l = combine(k, L, nL, cb, 'L')
        if a is not None: A2[k] = a
        if l is not None: L2[k] = l
    spaces = np.array(list(S.values()))
    return dict(A=A2, L=L2, n=src, S=S, space=float(np.median(spaces)), thin=T, resid=resid, nA=dict(nA), nL=dict(nL), cross_A={k: len(v) for k, v in ca.items()}, cross_L={k: len(v) for k, v in cb.items()})
if __name__ == '__main__':
    res = pipe.load('align2_A.pkl'); H = pipe.load('align1_H.pkl'); extra = collections.defaultdict(list)
    for w in words_of(H).values():
        if all(g['key'].isdigit() for g in w):
            for a, b in zip(w, w[1:]): extra[(a['key'], b['key'])].append((b['x'] - a['x']) * 2.0 / a['s'])
    F = fit(res, extra); pipe.save(F, 'spacing2.pkl'); A, L = F['A'], F['L']
    print('sorts with A:', len(A), 'with L:', len(L), '| median word space', round(F['space'], 2), 'px =', round(F['space'] * 9.3831), 'units')
    for k in list('0123456789') + [',', '.', ';', ':', '(', ')', '’', '-', '—', 'T', 'U', 'L', 'C', 'I']:
        print(f"  {k}: A {A.get(k, float('nan')):6.2f} (pairs {F['nA'].get(k, 0)}, across spaces {F['cross_A'].get(k, 0)})   L {L.get(k, float('nan')):6.2f} (pairs {F['nL'].get(k, 0)}, across {F['cross_L'].get(k, 0)})   A+L {A.get(k, float('nan')) + L.get(k, float('nan')):6.2f}")
    for k, v in F['thin'].items():
        d = [x - A[a] for a, x in v if a in A]; print(f'  thin space + left bearing of {k!r}: median {np.median(d):.2f} px (n={len(d)}), quartiles {np.percentile(d, 25):.2f} {np.percentile(d, 75):.2f}')
