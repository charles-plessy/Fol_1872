"""Type size of every line, from the widths of its plain roman words compared with the same words in the font."""
import sys, pickle, json, collections, numpy as np
sys.path.insert(0, '/home/claude/font'); sys.path.insert(0, '/home/claude/repro'); import ink, lay, fmetrics as metrics
D = '/home/claude/repro/'
def fits(e=0.0):
    WS = pickle.load(open(D + 'wordstyle.pkl', 'rb')); out = {}
    for P in lay.layers():
        s = ink.scale(P['pno'])
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter': continue
            v = []
            for wi, w in enumerate(l['words']):
                ws = WS[(P['pno'], li, wi)]; t = ''.join(c for c, st in ws['chars'])
                if len(t) < 3 or sum(c.isalpha() for c in t) < 3 or '\xa0' in t or any(st != 'r' for c, st in ws['chars']): continue
                m = metrics.width(t)
                if m is None: continue
                tot, lsb, rsb = m; inkw = tot - lsb - rsb
                if inkw < 800: continue
                v.append((((w['x1'] - w['x0']) / s - e) / inkw * 1000.0, inkw))                     # px (300 dpi) per em
            out[(P['pno'], li)] = v
    return out
if __name__ == '__main__':
    F = fits(); cl = None
    sys.path.insert(0, '/home/claude/font'); import segment; cl = segment.size_classes(); L = {P['pno']: P for P in ink.layers()}
    # edge allowance: the word boxes of the layer are wider than the outlines by a fixed amount; found from the lines of the main size (em = 53.29 px at 300 dpi)
    A = [(pno, li) for (pno, li), v in F.items() if v and cl.get((L[pno]['printed'], li), ('?',))[0] == 'A' and pno < 49]
    num = []; 
    for k in A:
        for sz, inkw in F[k]: num.append((sz * inkw / 1000.0, inkw))                               # measured width px, natural units
    num = np.array(num); e = float(np.median(num[:, 0] - num[:, 1] * 53.288 / 1000.0)); print('words of the main size:', len(num), '| measured box minus font width at 12 Didot points: median %.2f px (300 dpi)' % e)
    def wmed(v):
        v = sorted(v); tot = sum(b for a, b in v); acc = 0
        for a, b in v:
            acc += b
            if acc >= tot / 2: return float(a)
    F = fits(e); per = {k: wmed(v) if v else None for k, v in F.items()}
    # whole-line estimate for lines without long words: ink extent of the line against the font with spaces of 0.3 em
    WS = pickle.load(open(D + 'wordstyle.pkl', 'rb')); linefit = {}
    for P in lay.layers():
        s = ink.scale(P['pno'])
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter' or not l['words']: continue
            tot = 0.0; ok = True; first = last = None
            for wi, w in enumerate(l['words']):
                ws = WS[(P['pno'], li, wi)]; t = ''.join(c for c, st in ws['chars']); sc = any(st == 's' for c, st in ws['chars'])
                if any(st not in 'rs' for c, st in ws['chars']): ok = False; break
                m = metrics.width(t.lower() if sc else t, sc=sc) if not sc else metrics.width(''.join(c for c, st in ws['chars']), sc=True)
                if m is None: ok = False; break
                tot += m[0]; first = m[1] if first is None else first; last = m[2]
            if ok and tot > 0:
                nat = tot + 300.0 * (len(l['words']) - 1) - first - last; linefit[(P['pno'], li)] = ((l['words'][-1]['x1'] - l['words'][0]['x0']) / s - e) / nat * 1000.0
    pickle.dump(dict(e=e, per=per, n={k: len(v) for k, v in F.items()}, linefit=linefit), open(D + 'sizes.pkl', 'wb'))
    vals = np.array([v for k, v in per.items() if v and len(F[k]) >= 3]); h = np.histogram(vals, bins=np.arange(24, 80, 1.0)); print('histogram of line sizes (px per em at 300 dpi):', [(int(a), int(b)) for a, b in zip(h[1], h[0]) if b])
    by = collections.defaultdict(list)
    for k, v in per.items():
        if v and len(F[k]) >= 3: by[cl.get((L[k[0]]['printed'], k[1]), ('?',))[0]].append(v)
    print({c: (len(v), round(float(np.median(v)), 2), round(float(np.std(v)), 2)) for c, v in by.items()})
