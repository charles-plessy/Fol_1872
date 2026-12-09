"""Candidate annotation letters on a plate: isolated ink components of letter size, grouped into labels."""
import sys, json
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)

FRAMES = {}

def detect(k):
    ink = np.load(f'/home/claude/plates/pl{k:02d}_ink.npy'); H, W = ink.shape
    lab, n = ndimage.label(ink, structure=np.ones((3, 3))); objs = ndimage.find_objects(lab)
    area = ndimage.sum(ink, lab, index=np.arange(1, n + 1))
    box = np.array([[sl[1].start, sl[0].start, sl[1].stop, sl[0].stop] for sl in objs]); w = box[:, 2] - box[:, 0]; h = box[:, 3] - box[:, 1]
    # frame of the plate: the component with the largest box
    # frame of the plate: long thin lines, looked for on a coarse grid (the lines are slightly slanted)
    def pool(qy, qx): return ink[:H // qy * qy, :W // qx * qx].reshape(H // qy, qy, W // qx, qx).any(axis=(1, 3))
    rr = pool(40, 8); rs = rr[:, int(0.15 * rr.shape[1]):int(0.80 * rr.shape[1])].mean(axis=1)
    cc = pool(8, 40); cs = cc[int(0.15 * cc.shape[0]):int(0.80 * cc.shape[0]), :].mean(axis=0)
    def peak(v, lo, hi): return max(range(lo // 40, hi // 40 + 1), key=lambda i: v[i])
    t, bm, lf, rt = peak(rs, 400, 800), peak(rs, 5900, 6300), peak(cs, 500, 900), peak(cs, 4450, 4850)
    assert min(rs[t], rs[bm], cs[lf], cs[rt]) > 0.5, (k, rs[t], rs[bm], cs[lf], cs[rt])
    frame = FRAMES.get(k, [lf * 40, t * 40, rt * 40 + 40, bm * 40 + 40])
    big = np.maximum(w, h) >= 12
    integ = np.pad(ink.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    def cnt(x0, y0, x1, y1):
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        return integ[y1, x1] - integ[y0, x1] - integ[y1, x0] + integ[y0, x0]
    cand, cls, small = [], {}, []
    for i in range(n):
        inside = box[i, 0] > frame[0] + 45 and box[i, 2] < frame[2] - 45 and box[i, 1] > frame[1] + 45 and box[i, 3] < frame[3] - 45
        if not inside: continue
        if 10 <= h[i] <= 30 and 4 <= w[i] <= 14 and area[i] >= 20 and h[i] > 1.2 * w[i]: small.append(i)     # a prime or the like
        if not (20 <= h[i] <= 82 and 8 <= w[i] <= 105 and area[i] >= 80): continue
        fill = area[i] / (w[i] * h[i])
        if fill < 0.10 or fill > 0.80 or h[i] / w[i] > 7 or w[i] / h[i] > 4: continue
        m = 46
        near = big & (box[:, 2] > box[i, 0] - m) & (box[:, 0] < box[i, 2] + m) & (box[:, 3] > box[i, 1] - m) & (box[:, 1] < box[i, 3] + m); near[i] = False
        nb = np.nonzero(near)[0]; nsmall = sum(1 for j in nb if max(w[j], h[j]) <= 150)
        if nsmall > 6: continue
        r = 34; ring = (cnt(box[i, 0] - r, box[i, 1] - r, box[i, 2] + r, box[i, 3] + r) - cnt(*box[i])) / ((w[i] + 2 * r) * (h[i] + 2 * r) - w[i] * h[i])
        cand.append(i); cls[i] = 'A' if ring <= 0.055 else 'B'
    parent = {i: i for i in cand}
    def find(a):
        while parent[a] != a: a = parent[a]
        return a
    for a in cand:
        for b in cand:
            if a < b and box[b, 0] - box[a, 2] < 16 and box[a, 0] - box[b, 2] < 16 and min(box[a, 3], box[b, 3]) - max(box[a, 1], box[b, 1]) > -12:
                parent[find(b)] = find(a)
    groups = {}
    for i in cand: groups.setdefault(find(i), []).append(i)
    labels = []
    for g in groups.values():
        b = [int(box[g, 0].min()), int(box[g, 1].min()), int(box[g, 2].max()), int(box[g, 3].max())]
        for j in small:                                   # a prime to the upper right of the letter
            if j not in g and 0 <= box[j, 0] - b[2] <= 14 and box[j, 1] < b[1] + 0.5 * (b[3] - b[1]) and box[j, 3] > b[1] - 12:
                b = [b[0], min(b[1], int(box[j, 1])), int(box[j, 2]), b[3]]
        labels.append(dict(box=b, n=len(g), cls='A' if all(cls[i] == 'A' for i in g) else 'B'))
    labels.sort(key=lambda l: (round((l['box'][1] + l['box'][3]) / 2 / 220), l['box'][0]))
    for q, l in enumerate(labels): l['id'] = q
    return labels, (W, H), frame

def sheets(k, labels, pno, per=77, cols=11, t=136):
    im = Image.open(f'/home/claude/batch/p{pno:02d}.jpg').convert('RGB'); out = []
    for s in range(0, len(labels), per):
        part = labels[s:s + per]; rows = (len(part) + cols - 1) // cols
        sh = Image.new('RGB', (cols * (t + 2), rows * (t + 20)), 'white'); d = ImageDraw.Draw(sh)
        for q, l in enumerate(part):
            x0, y0, x1, y1 = l['box']; cx, cy = (x0 + x1) // 2, (y0 + y1) // 2; hh = max(70, (x1 - x0) // 2 + 30, (y1 - y0) // 2 + 30)
            cr = im.crop((cx - hh, cy - hh, cx + hh, cy + hh)).resize((t, t), Image.LANCZOS); dd = ImageDraw.Draw(cr); z = t / (2 * hh)
            dd.rectangle([(x0 - cx + hh) * z - 2, (y0 - cy + hh) * z - 2, (x1 - cx + hh) * z + 2, (y1 - cy + hh) * z + 2], outline=(230, 0, 0), width=1)
            X, Y = (q % cols) * (t + 2), (q // cols) * (t + 20); sh.paste(cr, (X, Y + 18)); d.text((X + 3, Y + 1), str(l['id']), fill=(0, 0, 160), font=F)
        f = f'/home/claude/plates/pl{k:02d}_tiles_{s // per}.png'; sh.save(f); out.append(f)
    return out

def overview(k, labels, pno, frame, scale=1500):
    im = Image.open(f'/home/claude/batch/p{pno:02d}.jpg').convert('RGB'); W, H = im.size; z = scale / W
    ov = im.resize((scale, round(H * z)), Image.LANCZOS); d = ImageDraw.Draw(ov)
    for l in labels:
        x0, y0, x1, y1 = l['box']; col = (230, 0, 0) if l['cls'] == 'A' else (0, 110, 255)
        d.rectangle([x0 * z - 2, y0 * z - 2, x1 * z + 2, y1 * z + 2], outline=col, width=1)
        d.text((x1 * z + 3, y0 * z - 6), str(l['id']), fill=col, font=FB)
    f = f'/home/claude/plates/pl{k:02d}_boxes.png'; ov.save(f)
    # strips with the printed text outside the frame: plate number (top), signatures and caption (bottom)
    top = im.crop((frame[0] - 60, max(0, frame[1] - 190), frame[2] + 160, frame[1] + 20)); bot = im.crop((frame[0] - 60, frame[3] - 20, frame[2] + 160, min(H, frame[3] + 330)))
    st = Image.new('RGB', (top.width, top.height + bot.height + 8), 'white'); st.paste(top, (0, 0)); st.paste(bot, (0, top.height + 8))
    st = st.resize((1500, round(st.height * 1500 / st.width)), Image.LANCZOS); st.save(f'/home/claude/plates/pl{k:02d}_strips.png')
    return f

if __name__ == '__main__':
    for k in [int(a) for a in sys.argv[1:]]:
        pno = 55 + 2 * k
        labels, size, frame = detect(k); json.dump(dict(labels=labels, frame=frame, size=size), open(f'/home/claude/plates/pl{k:02d}_labels.json', 'w'))
        A = [l for l in labels if l['cls'] == 'A']
        print(k, 'frame', frame, 'labels', len(labels), 'A', len(A), sheets(k, A, pno), overview(k, labels, pno, frame), flush=True)
