"""Height of the tall letters of a line (capitals, ascenders, parentheses) above its baseline, in 300-dpi px: evidence of the type size that does
not depend on the widths of words."""
import sys, pickle, numpy as np
sys.path.insert(0, '/home/claude/font'); import ink, lay
D = '/home/claude/repro/'
def word_top(Dk, l, w, s):
    xs = np.arange(int(w['x0']), int(w['x1']) + 1)
    if len(xs) < 3: return None
    yb = ink.base_at(l, xs); rows = np.arange(-int(62 * s), 1); S = np.zeros(len(rows))
    for i, r in enumerate(rows):
        yy = np.clip(np.round(yb + r).astype(int), 0, Dk.shape[0] - 1); S[i] = (np.asarray(Dk[yy, xs], np.float32) >= 0.40).sum()
    on = S >= 2 * s; core = np.nonzero(on & (rows >= -12 * s))[0]
    if len(core) == 0: return None
    top = core[0]; gap = 0; i = top - 1
    while i >= 0:
        if on[i]: top = i; gap = 0
        else:
            gap += 1
            if gap > 5 * s: break
        i -= 1
    return -rows[top] / s
def line_tall(pno, l):
    Dk = ink.dark(pno); s = ink.scale(pno); tops = [t for t in (word_top(Dk, l, w, s) for w in l['words'] if any(c.isalnum() for c in w['text'])) if t is not None]
    if not tops: return None
    tops.sort(); return tops[-2] if len(tops) >= 4 else tops[-1]
def run():
    out = {}
    for P in lay.layers():
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter': continue
            out[(P['pno'], li)] = line_tall(P['pno'], l)
    pickle.dump(out, open(D + 'tall.pkl', 'wb')); return out
if __name__ == '__main__':
    T = run(); LO = pickle.load(open(D + 'layout.pkl', 'rb')); import collections
    r = collections.defaultdict(list)
    for pno, P in LO.items():
        for l in P['lines']:
            t = T.get((pno, l['li']))
            if t and l['strong'] and l.get('nominal') and len(l['words']) >= 5: r[round(l['nominal'], 1)].append(t / l['size'])
    for k, v in sorted(r.items()): print(k, len(v), 'tall height / size: median %.3f, 5-95 %%: %.3f-%.3f' % (np.median(v), np.percentile(v, 5), np.percentile(v, 95)))
