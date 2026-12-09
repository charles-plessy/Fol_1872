"""Initial capitals: the ink of the first letter of every word that begins with a capital, in all text sizes.
A capital broken into several ink groups (hairlines) is put together again with the help of its expected width."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import pipe, ink, segment
CAPH = {'A': 73.4, 'B': 67.1, 'C': 57.1, 'D': 50.5}      # height of capitals in the four sizes, 600-dpi px
WREL = dict(I=0.41, J=0.50, L=0.72, E=0.80, F=0.74, P=0.73, S=0.62, B=0.78, T=0.80, Z=0.74, A=0.92, C=0.78, D=0.88, G=0.86, H=0.95, K=0.94, N=0.90, O=0.88, Q=0.88, R=0.90, U=0.88, V=0.90, X=0.88, Y=0.90, M=1.08, W=1.32)
def size_of(h):
    """Text size whose capitals have this height (ink height at the cutting threshold is about 2 px more than the outline)."""
    return min(CAPH, key=lambda c: abs(CAPH[c] + 2.0 - h))
def harvest(cls, letters=None, roles=pipe.ROLES + (None,)):
    out = []; xh = pipe.XHS[cls]
    for P, li, l in pipe.lines_of(cls, roles):
        Dk = ink.dark(P['pno']); s = ink.scale(P['pno']); m = 2 // s
        for wi, w in enumerate(l['words']):
            t = w['text']
            if not t or not (t[0].isalpha() and t[0].isupper()) or (letters and t[0] not in letters): continue
            ch = t[0]; xs = xh * s; x0, x1 = int(w['x0']) - 4 * s, int(w['x1']) + 4 * s + 1; yb = ink.base_at(l, w['x0'] + 10 * s); top, bot = int(round(yb - 2.05 * xs)), int(round(yb + 0.95 * xs))
            if top < 0 or bot >= Dk.shape[0] or x0 < 0 or x1 >= Dk.shape[1]: continue
            crop = np.asarray(Dk[top:bot, x0:x1], np.float32); thr = 0.3
            groups, lab = segment.groups_of(crop > thr, 2 * s, crop.shape[1] - 2 * s, s, amin=5 * s * s); groups = [g for g in groups if g['y1'] > 0.38 * xs]
            if not groups: continue
            g0 = groups[0]; h = (g0['y1'] - g0['y0']) * m
            if ch == 'Q': h = min(h, (yb - top - g0['y0']) * m + 2)                 # the tail does not count
            wmax = (WREL.get(ch, 0.9) + 0.12) * h / m; take = [g0]
            for g in groups[1:]:
                if g['x1'] - g0['x0'] <= wmax and len(t) > 1 or (len(t) == 1 and g['x1'] - g0['x0'] <= wmax): take.append(g)
                else: break
            gx0 = min(g['x0'] for g in take); gx1 = max(g['x1'] for g in take); gy0 = min(g['y0'] for g in take); gy1 = max(g['y1'] for g in take); ids = [i for g in take for i in g['ids']]
            wd = (gx1 - gx0) * m; nxt = groups[len(take)]['x0'] - gx1 if len(groups) > len(take) else 99
            out.append(dict(sort=ch, px0=x0, ptop=top, ix0=x0 + gx0, ix1=x0 + gx1, iy0=top + gy0, iy1=top + gy1, base=float(ink.base_at(l, x0 + (gx0 + gx1) / 2)), pno=P['pno'], li=li, wi=wi, s=s, word=t, cls=cls,
                            h=h, w=wd, parts=len(take), gap=nxt * m, ital=pipe.italic_word(t), role=l.get('role'), size=size_of(h)))
    return out
def tile(q, pad=10, zoom_to='A'):
    """Picture of an instance, enlarged to the size of the main text."""
    Dk = ink.dark(q['pno']); s = q['s']; m = 2 // s; z = CAPH[zoom_to] / CAPH[q['size']] if zoom_to else 1.0
    c = np.asarray(Dk[int(q['iy0'] - pad * s / 2):int(q['iy1'] + pad * s / 2), int(q['ix0'] - pad * s / 2):int(q['ix1'] + pad * s / 2)], np.float32)
    c = cv2.resize(c, None, fx=m * z, fy=m * z, interpolation=cv2.INTER_CUBIC); return (255 - np.clip(c / 0.75, 0, 1) * 255).astype(np.uint8)
def sheet(items, path, cols=12, cw=150, ch=190):
    from PIL import Image, ImageDraw, ImageFont
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12); rows = (len(items) + cols - 1) // cols; sh = Image.new('L', (cols * cw, rows * ch), 255); d = ImageDraw.Draw(sh)
    for j, q in enumerate(items):
        x, y = (j % cols) * cw, (j // cols) * ch; t = tile(q)[:ch - 32, :cw - 6]; sh.paste(Image.fromarray(t), (x + 3, y + 30))
        d.text((x + 3, y + 1), f"{j} {q['sort']} {q['cls']}>{q['size']} p{q['pno']} h{q['h']:.0f}", fill=0, font=F); d.text((x + 3, y + 14), q['word'][:14] + (' it' if q['ital'] else '') + f" x{q['parts']}", fill=0, font=F)
    sh.save(path); return sh.size
if __name__ == '__main__':
    letters = sys.argv[1] if len(sys.argv) > 1 else 'HKWRNBZQ'; items = []
    for c in 'ABCD': items += harvest(c, letters)
    items.sort(key=lambda q: (letters.index(q['sort']), 'ABCD'.index(q['size']), q['pno'])); pipe.save(items, f'initials_{letters}.pkl')
    print(len(items), collections.Counter((q['sort'], q['size']) for q in items)); print(sheet(items, f'/home/claude/font/initials_{letters}.png'))
