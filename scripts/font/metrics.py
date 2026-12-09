"""Spacing from the measured positions: the distance between the ink-left edges of two consecutive sorts is modelled as
A[a] + L[b]  (A = ink-left edge of a sort to its right side, L = left side bearing). Units: 600-dpi px."""
import sys, pickle, collections, numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import lsqr
def pairs(res, hyps=('text', 'allsc', 'name')):
    W = collections.defaultdict(list)
    for g in res:
        if g['ok'] and g['hyp'] in hyps: W[(g['pno'], g['li'], g['wi'])].append(g)
    out = collections.defaultdict(list)
    for w in W.values():
        w.sort(key=lambda g: g['k'])
        for a, b in zip(w, w[1:]): out[(a['key'], b['key'])].append((b['x'] - a['x']) * 2 / a['s'])
    return out
def fit(P, nmin=1):
    keys = sorted(set(k for p in P for k in p)); idx = {k: i for i, k in enumerate(keys)}; n = len(keys)
    rows = [(a, b, float(np.median(v)), len(v)) for (a, b), v in P.items() if len(v) >= nmin]
    M = lil_matrix((len(rows) + 1, 2 * n)); y = np.zeros(len(rows) + 1)
    for r, (a, b, d, cnt) in enumerate(rows):
        w = np.sqrt(min(cnt, 50)); M[r, idx[a]] = w; M[r, n + idx[b]] = w; y[r] = w * d
    M[len(rows), n + idx['o']] = 100.0; y[len(rows)] = 0.0                       # gauge: L['o'] = 0 for now
    sol = lsqr(M.tocsr(), y, atol=1e-10, btol=1e-10, iter_lim=20000)[0]
    A = {k: sol[idx[k]] for k in keys}; L = {k: sol[n + idx[k]] for k in keys}
    resid = [(a, b, d - A[a] - L[b], cnt) for a, b, d, cnt in rows]
    nA = collections.Counter(); nL = collections.Counter()
    for a, b, d, cnt in rows: nA[a] += cnt; nL[b] += cnt
    return A, L, resid, nA, nL
if __name__ == '__main__':
    res = pickle.load(open('/home/claude/font/align1.pkl', 'rb')); P = pairs(res); A, L, resid, nA, nL = fit(P)
    tot = sum(len(v) for v in P.values()); print('pairs observed', tot, 'distinct', len(P))
    r = np.array([x[2] for x in resid]); w = np.array([x[3] for x in resid]); print('residual of pair medians (600-dpi px): weighted rms', round(float(np.sqrt((w * r ** 2).sum() / w.sum())), 3), '| pairs with n>=10:', int((w >= 10).sum()), 'rms', round(float(np.sqrt((r[w >= 10] ** 2).mean())), 3))
    # spread of single observations around their pair median
    sd = [np.std(v) for v in P.values() if len(v) >= 20]; print('spread of single measurements within a pair (sd, 600-dpi px): median', round(float(np.median(sd)), 3))
    big = sorted([x for x in resid if x[3] >= 8], key=lambda x: -abs(x[2]))[:40]; print('largest deviations from the additive model (pair, px, n):', [(a + b, round(d, 2), n) for a, b, d, n in big])
    pickle.dump(dict(A=A, L=L, nA=dict(nA), nL=dict(nL), resid=resid), open('/home/claude/font/spacing1.pkl', 'wb'))
    for k in 'eanolidpbqhmurstcfgvxyzjkw':
        if k in A: print(k, 'A', round(A[k], 2), 'L', round(L[k], 2), 'n as left', nA[k], 'as right', nL[k])
