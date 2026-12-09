"""Half-plate views with the candidate boxes, their numbers and a coordinate scale (full-resolution pixels)."""
import sys, json
from PIL import Image, ImageDraw, ImageFont
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 12)
FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
def views(k, accepted=None, parts=2):
    pno = 55 + 2 * k; d_ = json.load(open(f'/home/claude/plates/pl{k:02d}_labels.json')); labels, fr = d_['labels'], d_['frame']
    im = Image.open(f'/home/claude/batch/p{pno:02d}.jpg').convert('RGB')
    x0, x1 = fr[0] - 40, fr[2] + 40; ys = [fr[1] - 40 + i * (fr[3] - fr[1] + 80) // parts for i in range(parts + 1)]; out = []
    for p in range(parts):
        y0, y1 = max(0, ys[p] - 60), ys[p + 1] + 60; z = 1500 / (x1 - x0)
        v = im.crop((x0, y0, x1, y1)).resize((1500, round((y1 - y0) * z)), Image.LANCZOS); d = ImageDraw.Draw(v)
        for l in labels:
            bx0, by0, bx1, by1 = l['box']
            if by1 < y0 or by0 > y1: continue
            if accepted is not None:
                if l['id'] not in accepted: continue
                col = (0, 140, 0)
            else: col = (230, 0, 0) if l['cls'] == 'A' else (0, 110, 255)
            d.rectangle([(bx0 - x0) * z - 2, (by0 - y0) * z - 2, (bx1 - x0) * z + 2, (by1 - y0) * z + 2], outline=col, width=1)
            d.text(((bx1 - x0) * z + 3, (by0 - y0) * z - 7), str(l['id']) if accepted is None else accepted[l['id']], fill=col, font=FB)
        for gx in range((x0 // 200 + 1) * 200, x1, 200):
            d.line([((gx - x0) * z, 0), ((gx - x0) * z, 7 if gx % 400 else 12)], fill=(160, 0, 160), width=1)
            if gx % 400 == 0: d.text(((gx - x0) * z + 2, 1), str(gx), fill=(160, 0, 160), font=FS)
        for gy in range((y0 // 200 + 1) * 200, y1, 200):
            d.line([(0, (gy - y0) * z), (7 if gy % 400 else 12, (gy - y0) * z)], fill=(160, 0, 160), width=1)
            if gy % 400 == 0: d.text((2, (gy - y0) * z + 1), str(gy), fill=(160, 0, 160), font=FS)
        f = f'/home/claude/plates/pl{k:02d}_half_{"abcd"[p]}.png'; v.save(f); out.append((f, v.size, (x0, y0, round(z, 4))))
    return out
if __name__ == '__main__':
    for k in [int(a) for a in sys.argv[1:]]: print(k, views(k))
