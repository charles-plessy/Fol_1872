"""Rare capitals: instances of all text sizes (checked by eye), brought to the size of the main text and averaged."""
import sys, collections, numpy as np; sys.path.insert(0, '/home/claude/font'); import pipe, rare, pool, initials, glyphs, render
KEEP = dict(H=list(range(0, 9)), K=list(range(9, 19)) + [20, 21, 22, 24, 27], W=[30, 31], R=[32, 33, 35, 36, 37, 38], N=[39, 41, 42, 43, 44, 45], B=list(range(46, 52)) + list(range(53, 60)), Z=list(range(61, 66)), Q=list(range(66, 73)))
def instances():
    items = pipe.load('initials_HKWRNBZQ.pkl'); by = collections.defaultdict(list)
    for ch, idx in KEEP.items():
        for i in idx:
            q = items[i]; assert q['sort'] == ch, (ch, i, q['sort']); size = q['cls'] if (q['cls'] in 'AB' and q['size'] in 'AB') else q['size']
            by[ch].append(dict(pno=q['pno'], s=q['s'], x=float(q['ix0']), base=float(q['base']), zoom=initials.CAPH['A'] / initials.CAPH[size], size=size, word=q['word']))
    # capitals that begin names set in small capitals (main size only)
    for g in pipe.load('sc_inst_all.pkl'):
        if len(g['key']) == 1 and g['zoom'] == 1.0 and g['v'] >= 0.8 and g['key'] in 'HKRNBQGMFUOV':
            if not any(q['pno'] == g['pno'] and abs(q['x'] - g['x']) < 6 * g['s'] and abs(q['base'] - g['base']) < 12 * g['s'] for q in by[g['key']]):
                by[g['key']].append(dict(pno=g['pno'], s=g['s'], x=g['x'], base=g['base'], zoom=1.0, size='A', word=g['word']))
    return by
if __name__ == '__main__':
    by = instances(); P = {}
    for k, v in sorted(by.items()):
        if k not in KEEP: continue
        best = None
        for first in range(min(len(v), 6)):
            W, H, ox, oy = rare.canvas_for(k); mw = rare.maxw(k); mask = np.zeros((H, W), np.float32); mask[:, int(ox - 4 * 4):int(ox + (mw + 3) * 4)] = 1.0
            p = pool.build(v, W, H, ox, oy, r=20, rounds=3, mask=mask, first=first)
            if best is None or p['score'] > best['score']: best = p
        p = best; P[k] = dict(all=p['img'], n=p['n'], n_in=len(v), score=p['score'], xr=float(ox), br=float(oy), zoom=p['zoom'], pooled=True, maxw=mw, key=k)
        print(k, 'instances', len(v), collections.Counter(q['size'] for q in v), 'kept', p['n'], 'score', round(p['score'], 3), 'mean zoom', round(p['zoom'], 2), flush=True)
    pipe.save(P, 'Pcaps.pkl'); G = glyphs.trace_pooled(P); pipe.save(G, 'Gcaps.pkl'); print(render.sheet(P, G, {}, {}, sorted(G), '/home/claude/font/ov_caps_pool.png', cols=8))
