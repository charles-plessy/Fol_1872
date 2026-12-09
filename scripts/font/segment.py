"""Cut the words of the text lines into single sorts (letters, ligatures, punctuation) with the help of the text layer.
A word is used only if the number of ink groups found equals the number of sorts expected from its text."""
import sys, json, pickle, collections, itertools, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import ink
XH = 25.5                                    # x-height of the main size, px at 300 dpi
LIGS = ['ffi', 'ffl', 'ff', 'fi', 'fl']
SKIP = set('ïëüÏËÜ«»“”"…')                   # sorts made of pieces that stand side by side: not handled here
def tokenisations(text):
    """Possible sequences of sorts: every f-ligature site may be a ligature or separate letters. Ligature version first."""
    sites = []; i = 0; out = [[]]
    while i < len(text):
        lig = next((g for g in LIGS if text.startswith(g, i)), None)
        if lig:
            alts = [[lig]] + ([['ff', lig[2]]] if len(lig) == 3 else []) + [list(lig)]
            out = [o + a for o in out for a in alts]; i += len(lig)
        else:
            out = [o + [text[i]] for o in out]; i += 1
        if len(out) > 16: out = out[:16]
    return out
def groups_of(mask, x_lo, x_hi, s, amin):
    n, lab, st, cen = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8); comps = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < amin: continue
        if not (x_lo <= x + w / 2 <= x_hi): continue
        comps.append([x, y, x + w, y + h, a, i])
    comps.sort(key=lambda c: (c[0] + c[2]) / 2); groups = []
    for c in comps:
        if groups:
            g = groups[-1]; ov = min(g['x1'], c[2]) - max(g['x0'], c[0])
            if ov > 0.4 * min(g['x1'] - g['x0'], c[2] - c[0]):
                g['x0'] = min(g['x0'], c[0]); g['x1'] = max(g['x1'], c[2]); g['y0'] = min(g['y0'], c[1]); g['y1'] = max(g['y1'], c[3]); g['ids'].append(c[5]); g['a'] += c[4]; continue
        groups.append(dict(x0=c[0], y0=c[1], x1=c[2], y1=c[3], ids=[c[5]], a=c[4]))
    return groups, lab
def cut_word(D, l, w, s, xh, thrs=(0.5, 0.62, 0.4)):
    """Returns (sorts, list of samples) or None. A sample: patch (darkness of that sort only), its place and its baseline."""
    text = w['text'].replace('​', '')
    if not text or any(ch.isspace() for ch in text) or any(ch in SKIP for ch in text): return None
    xs = xh * s; x0, x1 = int(w['x0']) - 4 * s, int(w['x1']) + 4 * s + 1; xc = (w['x0'] + w['x1']) / 2; yb = ink.base_at(l, xc)
    top, bot = int(round(yb - 2.05 * xs)), int(round(yb + 0.85 * xs))
    if top < 0 or bot >= D.shape[0] or x0 < 0 or x1 >= D.shape[1]: return None
    crop = np.asarray(D[top:bot, x0:x1], np.float32); toks = tokenisations(text)
    for thr in thrs:
        groups, lab = groups_of(crop > thr, 4 * s - 2 * s, crop.shape[1] - 4 * s + 2 * s, s, amin=5 * s * s)
        # pieces lying wholly in the top margin belong to the line above
        groups = [g for g in groups if g['y1'] > 0.38 * xs]
        cand = [t for t in toks if len(t) == len(groups)]
        if cand: break
    else: return None
    if len(cand) > 1: return None                      # ambiguous (ligature or not)
    sorts = cand[0]
    # nearest-group map: every pixel goes to the closest group
    seed = np.zeros(crop.shape, np.int32)
    for gi, g in enumerate(groups):
        for i in g['ids']: seed[lab == i] = gi + 1
    dist, near = cv2.distanceTransformWithLabels((seed == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    # labels returned index the zero pixels of the input; map them to group ids
    ys, xs_ = np.nonzero(seed); lut = np.zeros(near.max() + 1, np.int32); lut[near[ys, xs_]] = seed[ys, xs_]; owner = lut[near]
    out = []; m = 6 * s
    for gi, (g, srt) in enumerate(zip(groups, sorts)):
        a, b = max(0, g['x0'] - m), min(crop.shape[1], g['x1'] + m)
        patch = np.where(owner[:, a:b] == gi + 1, crop[:, a:b], 0.0).clip(0, 1.3)
        gx = x0 + (g['x0'] + g['x1']) / 2
        out.append(dict(sort=srt, patch=(patch * 190).astype(np.uint8), px0=x0 + a, ptop=top, ix0=x0 + g['x0'], ix1=x0 + g['x1'], iy0=top + g['y0'], iy1=top + g['y1'],
                        base=float(ink.base_at(l, gx)), thr=thr, k=gi, n=len(sorts)))
    return sorts, out
def size_classes():
    xh = json.load(open('/home/claude/font/xheights.json')); cl = {}
    for pg, li, role, zone, x, top, bot, txt in xh:
        c = 'A' if 24.7 <= x <= 27.5 else 'B' if 22.3 <= x < 24.7 else 'C' if 20.3 <= x < 22.3 else 'D' if 17 <= x < 20.3 else None
        cl[(pg, li)] = (c, x)
    return cl
XHS = {'A': 25.5, 'B': 23.2, 'C': 21.2, 'D': 18.2}
def run(classes=('A',), out='/home/claude/font/samples_%s.pkl'):
    cl = size_classes(); stats = collections.Counter()
    for C in classes:
        samples = collections.defaultdict(list)
        for P in ink.layers():
            D = ink.dark(P['pno']); s = ink.scale(P['pno'])
            for li, l in enumerate(P['lines']):
                c = cl.get((P['printed'], li))
                if not c or c[0] != C or l.get('role') not in ('body', 'foot', 'legend'): continue
                for wi, w in enumerate(l['words']):
                    stats[C, 'words'] += 1
                    r = cut_word(D, l, w, s, XHS[C])
                    if r is None: stats[C, 'skipped'] += 1; continue
                    for smp in r[1]:
                        smp.update(pno=P['pno'], li=li, wi=wi, s=s, word=w['text']); samples[smp['sort']].append(smp)
                    stats[C, 'cut'] += 1; stats[C, 'sorts'] += len(r[1])
        pickle.dump(dict(samples), open(out % C, 'wb'), protocol=4)
        print(C, {k[1]: v for k, v in stats.items() if k[0] == C}, '| classes:', len(samples))
        print('   ', ' '.join(f'{k}:{len(v)}' for k, v in sorted(samples.items(), key=lambda q: -len(q[1]))))
if __name__ == '__main__':
    run(tuple(sys.argv[1:]) or ('A',))
