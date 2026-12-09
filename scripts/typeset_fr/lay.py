"""The text layer with baselines measured again and word boxes drawn tight around the ink (the layer widens boxes next to wide gaps)."""
import sys, pickle, copy, numpy as np, cv2, functools
sys.path.insert(0, '/home/claude/font'); import ink
D = '/home/claude/repro/'
def tighten_line(Dk, l, s):
    ws = l['words']; asc = max(l['asc'], 12 * s); pad = 8 * s; xa = max(0, int(ws[0]['x0']) - pad); xb = min(Dk.shape[1], int(ws[-1]['x1']) + pad + 1); wd = xb - xa; H = int(1.5 * asc); top = int(1.08 * asc); sl = l['slope']
    y0 = l['base'] + sl * (xa - l['xr']) - top; ya = max(0, int(y0 - abs(sl) * wd - 3)); src = np.asarray(Dk[ya:int(y0 + H + abs(sl) * wd + 4), xa:xb], np.float32)
    strip = cv2.warpAffine(src, np.float32([[1, 0, 0], [sl, 1, y0 - ya]]), (wd, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
    col = strip.max(axis=0) > 0.32; col &= (np.clip(strip, 0, 1).sum(axis=0) > 0.9 * s)
    out = []
    for i, w in enumerate(ws):
        lo = w['x0'] - 3 * s if i == 0 else (ws[i - 1]['x1'] + w['x0']) / 2; hi = w['x1'] + 3 * s if i == len(ws) - 1 else (w['x1'] + ws[i + 1]['x0']) / 2
        if i > 0 and ws[i - 1]['x1'] > w['x0']: lo = (ws[i - 1]['x1'] + w['x0']) / 2
        a = int(max(0, np.floor(lo - xa))); b = int(min(wd, np.ceil(hi - xa) + 1)); idx = np.nonzero(col[a:b])[0]
        if len(idx) == 0: out.append((w['x0'], w['x1'])); continue
        # runs of ink columns; only those that touch the box of the layer, or lie within a quarter em of such a run, belong to the word
        # (specks and stains in the white next to a word do not)
        cut = np.nonzero(np.diff(idx) > 1)[0]; runs = [(xa + a + r[0], xa + a + r[-1] + 1) for r in np.split(idx, cut + 1)]; tol = 0.35 * asc
        if w['text'].startswith('«') or w['text'].endswith('»'): tol = 0.75 * asc              # guillemets stand off the word by a space
        keep = [r for r in runs if r[1] > w['x0'] - 3 * s and r[0] < w['x1'] + 3 * s]
        if not keep: out.append((w['x0'], w['x1'])); continue
        grown = True
        while grown:
            grown = False; k0 = min(r[0] for r in keep); k1 = max(r[1] for r in keep)
            for r in runs:
                if r not in keep and (0 <= k0 - r[1] <= tol or 0 <= r[0] - k1 <= tol): keep.append(r); grown = True
        out.append((float(min(r[0] for r in keep)), float(max(r[1] for r in keep))))
    # two boxes that touch: the boundary of the layer lies inside a letter. It is moved to the widest white gap within about half an em.
    for i in range(len(ws) - 1):
        if out[i + 1][0] - out[i][1] > 1.5 * s: continue
        B = (out[i][1] + out[i + 1][0]) / 2; r = 0.85 * asc; a = int(max(out[i][0] + 2 * s, B - r) - xa); b = int(min(out[i + 1][1] - 2 * s, B + r) - xa)
        if b - a < 3: continue
        white = np.nonzero(~col[a:b])[0]
        if len(white) == 0: continue
        runs = np.split(white, np.nonzero(np.diff(white) > 1)[0] + 1); run = max(runs, key=len)
        if len(run) >= 2 * s: out[i] = (out[i][0], float(xa + a + run[0])); out[i + 1] = (float(xa + a + run[-1] + 1), out[i + 1][1])
    return out
def build():
    BL = pickle.load(open(D + 'baselines.pkl', 'rb')); L = copy.deepcopy(ink.layers()); ch = []
    for P in L:
        s = ink.scale(P['pno']); Dk = ink.dark(P['pno'])
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter': continue
            yc, sl, xc, _ = BL[(P['pno'], li)]; l['base_layer'] = l['base']; l['base'] = float(yc); l['slope'] = float(sl); l['xr'] = float(xc)
            for w, (a, b) in zip(l['words'], tighten_line(Dk, l, s)):
                ch.append(((w['x1'] - w['x0']) - (b - a)) / s); w['x0_layer'], w['x1_layer'] = w['x0'], w['x1']; w['x0'], w['x1'] = a, b
    pickle.dump(L, open(D + 'layer2.pkl', 'wb')); return L, np.array(ch)
@functools.lru_cache(1)
def layers(): return pickle.load(open(D + 'layer2.pkl', 'rb'))
if __name__ == '__main__':
    L, ch = build(); print('words', len(ch), '| box width minus ink width (px at 300 dpi): median %.2f, 90th percentile %.1f, more than 6 px: %d, more than 20 px: %d' % (np.median(ch), np.percentile(ch, 90), (ch > 6).sum(), (ch > 20).sum()))
