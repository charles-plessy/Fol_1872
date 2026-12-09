import sys, json, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch
from labels import LABELS
PNO = {450: 6, 452: 8, 454: 10}
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)

def snap_label(ink, cx, cy, R=105, r0=60):
    win = ink[cy - R:cy + R, cx - R:cx + R]
    lab, n = ndimage.label(ndimage.binary_dilation(win, structure=np.ones((3, 3), bool)))
    C = []
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = sl
        C.append(dict(x0=xs.start, x1=xs.stop, y0=ys.start, y1=ys.stop, area=int((lab[sl] == k).sum()),
                      edge=ys.start == 0 or xs.start == 0 or ys.stop == 2 * R or xs.stop == 2 * R))
    free = [c for c in C if not c['edge']]
    seed = [c for c in free if max(c['y1'] - c['y0'], c['x1'] - c['x0']) >= 18 and c['area'] >= 60
            and abs((c['x0'] + c['x1']) / 2 - R) <= r0 and abs((c['y0'] + c['y1']) / 2 - R) <= r0]
    if not seed:
        return None
    box = [min(c['x0'] for c in seed), min(c['y0'] for c in seed), max(c['x1'] for c in seed), max(c['y1'] for c in seed)]
    grown = True
    while grown:
        grown = False
        for c in free:
            if c in seed or c['area'] < 12: continue
            if c['x0'] < box[2] + 14 and c['x1'] > box[0] - 14 and c['y0'] < box[3] + 8 and c['y1'] > box[1] - 8:
                seed.append(c); grown = True
                box = [min(box[0], c['x0']), min(box[1], c['y0']), max(box[2], c['x1']), max(box[3], c['y1'])]
    return [cx - R + box[0] + 1, cy - R + box[1] + 1, cx - R + box[2] - 1, cy - R + box[3] - 1]

if __name__ == '__main__':
    out, tiles = {}, []
    for pr, labs in LABELS.items():
        pg = batch.Page(PNO[pr])
        for i, (txt, cx, cy, fig) in enumerate(labs):
            b = snap_label(pg.ink, cx, cy)
            out.setdefault(pr, []).append(dict(id=f'{pr}.{i}', text=txt, fig=fig, c=[cx, cy], box=b))
            T = 100
            im = pg.rgb.crop((cx - T, cy - T, cx + T, cy + T)).copy(); d = ImageDraw.Draw(im)
            if b: d.rectangle((b[0] - cx + T - 4, b[1] - cy + T - 4, b[2] - cx + T + 4, b[3] - cy + T + 4), outline=(255, 0, 0))
            tiles.append((pr, f'{pr}.{i} f{fig} {txt}' + ('' if b else ' NOSNAP'), im))
    json.dump(out, open('/home/claude/fig/snapped.json', 'w'), ensure_ascii=False, indent=0)
    for name, sel, cols, z in (('zoomA', [t for t in tiles if t[0] == 450], 7, 1.0), ('zoomB', [t for t in tiles if t[0] != 450], 6, 1.25)):
        tw = int(200 * z); rows = -(-len(sel) // cols)
        sh = Image.new('RGB', (cols * (tw + 4), rows * (tw + 24)), 'white'); d = ImageDraw.Draw(sh)
        for k, (pr, cap, im) in enumerate(sel):
            x, y = (k % cols) * (tw + 4), (k // cols) * (tw + 24)
            sh.paste(im.resize((tw, tw), Image.LANCZOS), (x, y + 22)); d.text((x + 3, y + 1), cap, fill=(0, 0, 160), font=F)
        sh.save(f'/home/claude/fig/{name}.png'); print(name, sh.size, len(sel))
    print('no snap:', [o['id'] for v in out.values() for o in v if not o['box']])
