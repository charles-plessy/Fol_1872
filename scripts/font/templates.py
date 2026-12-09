"""Templates of all sorts on the 600-dpi grid, from the samples cut by ink groups on all pages (300-dpi samples enlarged twice).
Capital letters are split by height into capitals and small capitals (key 'X' and 'X.sc')."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import proto0
PAD = 3                                       # margin kept around the ink of a template (600-dpi px)
def up2(smp):
    q = dict(smp); p = smp['patch']; q['patch'] = cv2.resize(p, (p.shape[1] * 2, p.shape[0] * 2), interpolation=cv2.INTER_CUBIC)
    for k in ('px0', 'ptop', 'ix0', 'ix1', 'iy0', 'iy1'): q[k] = smp[k] * 2
    q['base'] = smp['base'] * 2 + 0.5; q['s'] = 2; q['from300'] = True
    return q
def key_of(smp):
    srt = smp['sort']
    if len(srt) == 1 and srt.isalpha() and srt.isupper() and ord(srt) < 0x250:
        h = smp['iy1'] - smp['iy0']; acc = srt in 'ÀÂÉÈÊÔÙÛÎÇ'
        if (50 <= h < 66 and not acc) or (acc and h < 84): return srt + '.sc'
    return srt
def load(maxn=500, seed=1):
    a = pickle.load(open('/home/claude/font/boot600.pkl', 'rb')); b = pickle.load(open('/home/claude/font/boot300.pkl', 'rb')); rng = np.random.default_rng(seed)
    hi = collections.defaultdict(list); lo = collections.defaultdict(list)
    for v in a.values():
        for s in v: hi[key_of(s)].append(s)
    for v in b.values():
        for s in v: q = up2(s); lo[key_of(q)].append(q)
    out = {}
    for k in sorted(set(hi) | set(lo)):
        L = lo.get(k, [])
        if len(L) > maxn: L = [L[i] for i in rng.choice(len(L), maxn, replace=False)]
        out[k] = hi.get(k, []) + L
    return out, {k: (len(hi.get(k, [])), len(lo.get(k, []))) for k in out}
def crop(T, thr=0.2, pad=10):
    ys, xs = np.nonzero(T > thr)
    if len(ys) == 0: return None
    y0, y1, x0, x1 = max(0, ys.min() - PAD), min(T.shape[0], ys.max() + 1 + PAD), max(0, xs.min() - PAD), min(T.shape[1], xs.max() + 1 + PAD)
    return dict(img=np.ascontiguousarray(T[y0:y1, x0:x1], dtype=np.float32), base=float(pad + proto0.BASE_ROW - y0), inkw=int(xs.max() + 1 - xs.min()), inkh=int(ys.max() + 1 - ys.min()),
                padl=int(xs.min() - x0), padt=int(ys.min() - y0))
def sheet(T, name, order=None, cell_h=190, base_y=120):
    from PIL import Image, ImageDraw, ImageFont
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14); x = 4; y = 0; sh = Image.new('L', (1700, 6000), 255); d = ImageDraw.Draw(sh)
    for k in (order or sorted(T, key=lambda q: -T[q].get('n', 0))):
        v = T[k]; im = Image.fromarray((255 - np.clip(v['img'], 0, 1) * 255).astype(np.uint8)); w = max(im.width, 84)
        if x + w > 1690: x = 4; y += cell_h
        oy = y + 22 + int(round(base_y - v['base'])); sh.paste(im, (x, oy)); d.line([x, y + 22 + base_y, x + w, y + 22 + base_y], fill=160); d.text((x, y + 2), f"{k} {v.get('label', '')}", fill=0, font=F); x += w + 12
    sh.crop((0, 0, 1700, y + cell_h)).save(name); return (1700, y + cell_h)
if __name__ == '__main__':
    S, counts = load(); T = {}
    for k, ss in S.items():
        tpl, keep, sc = proto0.build(ss, rounds=3); t = crop(tpl)
        if t is None: continue
        t.update(n=len(ss), kept=int(keep.sum()), score=float(np.median(sc)), n600=counts[k][0], n300=counts[k][1], label=f'{counts[k][0]}+{counts[k][1]}'); T[k] = t
    pickle.dump(T, open('/home/claude/font/T1.pkl', 'wb'), protocol=4); print(len(T), 'templates')
    # distances between the ink-left edges of consecutive sorts in the words that were cut (600-dpi px)
    adv = collections.defaultdict(list); gaps = []
    for src, f in ((2, 'boot600.pkl'), (1, 'boot300.pkl')):
        allw = collections.defaultdict(list)
        for v in pickle.load(open('/home/claude/font/' + f, 'rb')).values():
            for s in v: allw[(s['pno'], s['li'], s['wi'])].append(s)
        for w in allw.values():
            w.sort(key=lambda s: s['k']); m = 2 // src
            for p, q in zip(w, w[1:]):
                kp, kq = key_of(up2(p) if src == 1 else p), key_of(up2(q) if src == 1 else q)
                adv[(kp, kq)].append((q['ix0'] - p['ix0']) * m); gaps.append((q['ix0'] - p['ix1']) * m)
    A = {k: (float(np.median(v)), len(v)) for k, v in adv.items()}; pickle.dump(dict(pairs=A, gap=float(np.median(gaps))), open('/home/claude/font/adv0.pkl', 'wb'))
    print('pairs', len(A), 'median gap between ink boxes (600-dpi px)', np.median(gaps), 'p10', np.percentile(gaps, 10), 'p90', np.percentile(gaps, 90))
    print(sheet(T, '/home/claude/font/T1.png'))
    print(' '.join(f"{k}:{v['label']}" for k, v in sorted(T.items(), key=lambda q: -q[1]['n']) if '.sc' in k or (len(k) == 1 and k.isupper())))
