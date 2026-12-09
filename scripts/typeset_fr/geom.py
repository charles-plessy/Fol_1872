"""Baselines measured again on the scans (some lines of the text layer carry a slope of zero or a noisy slope):
for each line the slope is searched that makes the lower edge of the letters sharpest; the search is anchored at the reference point of the layer."""
import sys, pickle, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import ink
def page_slope(P, s):
    sl = [l['slope'] for l in P['lines'] if l.get('role') in ('body', 'foot', None) and len(l['words']) >= 5 and (l['words'][-1]['x1'] - l['words'][0]['x0']) > 600 * s]
    return float(np.median(sl)) if sl else 0.0
def refit_line(D, l, s, theta):
    ws = l['words']; x0 = int(ws[0]['x0']); x1 = int(ws[-1]['x1']) + 1; wd = x1 - x0; xr = l['xr']; xc = (x0 + x1) / 2.0; asc = max(l['asc'], 12 * s); H = int(2.0 * asc) | 1; h2 = H // 2
    if wd < 6 * s: return l['base'] + l['slope'] * (xc - xr), l['slope'], xc, 0.0
    cols = np.zeros(wd, np.float32)
    for w in ws: cols[max(0, int(w['x0']) - x0):int(w['x1']) - x0 + 1] = 1.0
    cands = [l['slope']] + [theta + k * 0.0015 for k in range(-22, 23)] if wd > 150 * s else [l['slope'] if abs(l['slope'] - theta) < 0.006 else theta]
    best = None; win = int(7 * s); yc0 = l['base'] + l['slope'] * (xc - xr)          # the layer is trusted at the centre of the line
    for i, sl in enumerate(cands):
        y_at_x0 = yc0 + sl * (x0 - xc) - h2; ya = max(0, int(y_at_x0 - abs(sl) * wd - 4))
        strip = cv2.warpAffine(np.asarray(D[ya:int(y_at_x0 + H + abs(sl) * wd + 4), x0:x1], np.float32), np.float32([[1, 0, 0], [sl, 1, y_at_x0 - ya]]), (wd, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        prof = (np.clip(strip, 0, 1) * cols[None, :]).sum(axis=1); k = 2 * s
        drop = np.array([prof[v - k:v].mean() - prof[v:v + k].mean() for v in range(h2 - win, h2 + win + 1)]); j = int(drop.argmax()); sc = float(drop[j]) * (1.03 if i == 0 else 1.0)
        if best is None or sc > best[0]: best = (sc, sl, j - win)
    sc, sl, dv = best; return yc0 + dv, sl, xc, sc
def refit_all():
    out = {}
    for P in ink.layers():
        s = ink.scale(P['pno']); D = ink.dark(P['pno']); th = page_slope(P, s)
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter': continue
            out[(P['pno'], li)] = refit_line(D, l, s, th)
    return out
if __name__ == '__main__':
    out = refit_all(); pickle.dump(out, open('/home/claude/repro/baselines.pkl', 'wb'))
    L = {P['pno']: P for P in ink.layers()}; d = []
    for (pno, li), (yc, sl, xc, sc) in out.items():
        l = L[pno]['lines'][li]; s = ink.scale(pno); old = l['base'] + l['slope'] * (xc - l['xr']); wd = l['words'][-1]['x1'] - l['words'][0]['x0']; d.append((abs(yc - old) / s, abs(sl - l['slope']) * wd / s, pno, li))
    d = np.array(d); print('lines', len(d), '| shift of the baseline at the line centre (px at 300 dpi): median %.2f, 95th percentile %.2f, max %.1f' % (np.median(d[:, 0]), np.percentile(d[:, 0], 95), d[:, 0].max()))
    print('change of slope x width: median %.2f, 95th %.2f; lines changed by more than 4 px: %d' % (np.median(d[:, 1]), np.percentile(d[:, 1], 95), (d[:, 1] > 4).sum()))
    for li in (16, 17, 18, 19, 22, 23, 25): print(50, li, [round(float(v), 4) for v in out[(50, li)]], 'layer', round(L[50]['lines'][li]['base']), L[50]['lines'][li]['slope'])
