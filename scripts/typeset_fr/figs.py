"""Everything on a page that is not typeset text (inset figures with their engraved letters, rules, ornaments): found as the ink that
remains when the boxes of the typeset words are taken away; cropped, with the paper turned white and neighbouring text blanked."""
import sys, os, json, pickle, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); sys.path.insert(0, '/home/claude/repro'); import ink, lay
from PIL import Image
OUT = '/home/claude/repro/img/'; os.makedirs(OUT, exist_ok=True)
def text_mask(P, s, shape):
    """Boxes of all typeset words (not the letters engraved in the figures), a little enlarged."""
    m = np.zeros(shape, np.uint8)
    for l in P['lines']:
        if l.get('role') == 'figletter': continue
        asc = max(l['asc'], 12 * s); desc = max(l.get('desc') or 0, 0.34 * asc)
        for w in l['words']:
            yb = ink.base_at(l, (w['x0'] + w['x1']) / 2); x0 = int(w['x0'] - 3 * s); x1 = int(w['x1'] + 3 * s); y0 = int(yb - 1.12 * asc - 2 * s); y1 = int(yb + desc + 3 * s)
            m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 1
    return m
def content_box(P, s, shape, margin=70):
    xs0 = []; xs1 = []; ys0 = []; ys1 = []
    for l in P['lines']:
        if not l['words']: continue
        xs0.append(l['words'][0]['x0']); xs1.append(l['words'][-1]['x1']); ys0.append(l['base'] - l['asc']); ys1.append(l['base'] + (l.get('desc') or 0))
    m = margin * s; return max(0, int(min(xs0) - m)), max(0, int(min(ys0) - m)), min(shape[1], int(max(xs1) + m)), min(shape[0], int(max(ys1) + m))
def page_figures(P, thr=0.30, save=True):
    pno = P['pno']; s = ink.scale(pno); D = np.asarray(ink.dark(pno), np.float32); H, W = D.shape; tm = text_mask(P, s, D.shape); bx0, by0, bx1, by1 = content_box(P, s, D.shape)
    inkm = (D > thr).astype(np.uint8); inkm[tm > 0] = 0; inkm[:by0] = 0; inkm[:, :bx0] = 0; inkm[:, bx1:] = 0
    # below the last line only a closing ornament is looked for: a flat, wide mark centred under the text block (other ink there is dirt or show-through)
    below = inkm[by1:min(H, by1 + 700 * s)].copy(); inkm[by1:] = 0; kb = 2 * int(7 * s) + 1
    nb, labb, stb, _ = cv2.connectedComponentsWithStats(cv2.dilate(below, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kb, kb))), connectivity=8); xc = (bx0 + bx1) / 2
    for i in range(1, nb):
        x, y, w, h, a = stb[i]
        if 150 * s <= w <= 0.5 * (bx1 - bx0) and h <= 70 * s and abs(x + w / 2 - xc) <= 0.06 * (bx1 - bx0) and int(below[y:y + h, x:x + w][labb[y:y + h, x:x + w] == i].sum()) >= 300 * s * s:
            inkm[by1 + y:by1 + y + h, x:x + w][labb[y:y + h, x:x + w] == i] = below[y:y + h, x:x + w][labb[y:y + h, x:x + w] == i]
    # specks: single small components far from other ink are dropped after clustering
    k = 2 * int(7 * s) + 1; grp = cv2.dilate(inkm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))); n, lab, st, _ = cv2.connectedComponentsWithStats(grp, connectivity=8); out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]; sel = (lab[y:y + h, x:x + w] == i) & (inkm[y:y + h, x:x + w] > 0); area = int(sel.sum())
        if area == 0: continue
        ys, xs = np.nonzero(sel); ix0, ix1, iy0, iy1 = x + xs.min(), x + xs.max() + 1, y + ys.min(), y + ys.max() + 1; iw, ih = ix1 - ix0, iy1 - iy0
        if area < 60 * s * s or max(iw, ih) < 14 * s: continue                                  # specks
        kind = 'rule' if (ih <= 26 * s and iw >= 40 * s and area / iw <= 4.2 * s and iw >= 6 * ih) else 'figure'
        out.append(dict(pno=pno, x0=int(ix0), y0=int(iy0), x1=int(ix1), y1=int(iy1), area=area, kind=kind, lab=i))
    # merge figure pieces that lie close together or overlap into blocks
    figs = [o for o in out if o['kind'] == 'figure']; changed = True
    while changed:
        changed = False
        for a in figs:
            for b in figs:
                if a is b: continue
                g = 22 * s
                if a['x0'] - g < b['x1'] and b['x0'] - g < a['x1'] and a['y0'] - g < b['y1'] and b['y0'] - g < a['y1']:
                    a.update(x0=min(a['x0'], b['x0']), y0=min(a['y0'], b['y0']), x1=max(a['x1'], b['x1']), y1=max(a['y1'], b['y1']), area=a['area'] + b['area']); figs.remove(b); changed = True; break
            if changed: break
    figs = [f for f in figs if f['area'] >= 400 * s * s or (f['x1'] - f['x0']) * (f['y1'] - f['y0']) >= 3000 * s * s]
    # a thin stroke inside the band of a text line (top or bottom strokes of tall display letters that stick out of the word boxes) is not a rule
    def in_line(o):
        for l in P['lines']:
            if l.get('role') == 'figletter' or not l['words']: continue
            yb = ink.base_at(l, (o['x0'] + o['x1']) / 2); asc = max(l['asc'], 12 * s)
            if yb - 2.6 * asc <= (o['y0'] + o['y1']) / 2 <= yb + 0.45 * asc:
                ov = sum(max(0, min(o['x1'], w['x1'] + 4 * s) - max(o['x0'], w['x0'] - 4 * s)) for w in l['words'])
                if ov >= 0.6 * (o['x1'] - o['x0']): return True
        return False
    out = [o for o in out if not (o['kind'] == 'rule' and in_line(o))]
    res = []
    for j, f in enumerate(figs + [o for o in out if o['kind'] == 'rule']):
        m = 4 * s; x0, y0, x1, y1 = max(0, f['x0'] - m), max(0, f['y0'] - m), min(W, f['x1'] + m), min(H, f['y1'] + m)
        crop = D[y0:y1, x0:x1].copy(); crop[tm[y0:y1, x0:x1] > 0] = 0.0                            # typeset words inside the box are blanked: they are set again
        if f['kind'] == 'rule':
            yy = (f['y0'] + f['y1']) / 2; th = f['area'] / max(1, f['x1'] - f['x0']); res.append(dict(kind='rule', pno=pno, x0=f['x0'], x1=f['x1'], y=yy, t=th)); continue
        g = np.clip((crop - 0.06) / 0.62, 0, 1) ** 0.9; im = (255 - g * 255).astype(np.uint8); name = f'p{pno:02d}_f{j}.png'
        if save: Image.fromarray(im).save(OUT + name, dpi=(300 * s, 300 * s))
        res.append(dict(kind='figure', pno=pno, x0=x0, y0=y0, x1=x1, y1=y1, file=name, area=f['area']))
    return res
if __name__ == '__main__':
    allf = {}
    for P in lay.layers():
        r = page_figures(P); allf[P['pno']] = r
        if r: print(P['pno'], P['printed'], [(f['kind'], f['x1'] - f['x0'], (f.get('y1', 0) - f.get('y0', 0)) if f['kind'] == 'figure' else round(f['t'], 1)) for f in r])
    pickle.dump(allf, open('/home/claude/repro/figs.pkl', 'wb'))
