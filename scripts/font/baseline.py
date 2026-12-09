"""Baselines: the text layer gives a straight baseline per line; the placed letters show how the real baseline wanders around it.
For each line the local deviation is estimated from the common letters, then each sort's own vertical offset is the median of what remains."""
import sys, pickle, collections, numpy as np
sys.path.insert(0, '/home/claude/font'); import ink
def refine(res, rounds=3, win=10, nmin=30):
    L = {P['pno']: P for P in ink.layers()}; G = [g for g in res if g['ok']]
    # e = baseline implied by the placed template minus baseline of the line in the text layer, 600-dpi px
    for g in G:
        l = L[g['pno']]['lines'][g['li']]; g['_e'] = (g['base'] - ink.base_at(l, g['x'])) * 2 / g['s']
    off = collections.defaultdict(float); cnt = collections.Counter(g['key'] for g in G); lines = collections.defaultdict(list)
    for g in G: lines[(g['pno'], g['li'])].append(g)
    for v in lines.values(): v.sort(key=lambda g: g['x'])
    for it in range(rounds):
        for v in lines.values():
            e = np.array([g['_e'] - off[g['key']] for g in v]); good = np.array([cnt[g['key']] >= nmin for g in v])
            for i, g in enumerate(v):
                a, b = max(0, i - win), min(len(v), i + win + 1); sel = good[a:b].copy(); sel[i - a] = False       # leave the glyph itself out
                g['_c'] = float(np.median(e[a:b][sel])) if sel.sum() >= 4 else (float(np.median(e[good])) if good.sum() >= 4 else 0.0)
        d = collections.defaultdict(list)
        for g in G: d[g['key']].append(g['_e'] - g['_c'])
        off = collections.defaultdict(float, {k: float(np.median(v)) for k, v in d.items()})
    sd = {k: float(np.std(v)) for k, v in d.items()}
    return dict(off), sd, cnt
if __name__ == '__main__':
    res = pickle.load(open('/home/claude/font/align1.pkl', 'rb')); off, sd, cnt = refine(res)
    pickle.dump(dict(off=off, sd=sd), open('/home/claude/font/baseline1.pkl', 'wb'))
    print('offset of each sort from the first estimate of its baseline (600-dpi px) and spread after removing the local deviation of the line:')
    print(' '.join(f'{k}:{off[k]:+.2f}({sd[k]:.2f},{cnt[k]})' for k in sorted(off, key=lambda k: -cnt[k])))
    print('median spread', round(float(np.median([sd[k] for k in off if cnt[k] >= 50])), 3))
