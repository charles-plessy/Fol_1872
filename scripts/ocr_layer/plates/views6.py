"""Six region views per plate (2 columns x 3 rows) with the candidate boxes, their numbers and a coordinate scale (full-resolution pixels)."""
import sys, json
from PIL import Image, ImageDraw, ImageFont
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)
FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
def views(k, accepted=None, cols=2, rows=3, ov=70, width=1500):
    pno = 55 + 2 * k; d_ = json.load(open(f'/home/claude/plates/pl{k:02d}_labels.json')); labels, fr = d_['labels'], d_['frame']
    im = Image.open(f'/home/claude/batch/p{pno:02d}.jpg').convert('RGB'); out = []
    X0, X1, Y0, Y1 = fr[0] - 30, fr[2] + 30, fr[1] - 30, fr[3] + 30
    xs = [X0 + i * (X1 - X0) // cols for i in range(cols + 1)]; ys = [Y0 + i * (Y1 - Y0) // rows for i in range(rows + 1)]
    for r in range(rows):
        for c in range(cols):
            x0, x1, y0, y1 = xs[c] - ov, xs[c + 1] + ov, ys[r] - ov, ys[r + 1] + ov; z = width / (x1 - x0)
            v = im.crop((x0, y0, x1, y1)).resize((width, round((y1 - y0) * z)), Image.LANCZOS); d = ImageDraw.Draw(v)
            for l in labels:
                bx0, by0, bx1, by1 = l['box']
                if by1 < y0 or by0 > y1 or bx1 < x0 or bx0 > x1: continue
                if accepted is not None:
                    if str(l['id']) not in accepted: continue
                    col = (0, 140, 0); t = accepted[str(l['id'])]
                else: col = (225, 0, 0) if l['cls'] == 'A' else (0, 100, 255); t = str(l['id'])
                d.rectangle([(bx0 - x0) * z - 3, (by0 - y0) * z - 3, (bx1 - x0) * z + 3, (by1 - y0) * z + 3], outline=col, width=1)
                d.text(((bx1 - x0) * z + 4, (by0 - y0) * z - 12), t, fill=col, font=FB)
            for gx in range((x0 // 100 + 1) * 100, x1, 100):
                d.line([((gx - x0) * z, 0), ((gx - x0) * z, 8 if gx % 200 else 14)], fill=(160, 0, 160), width=1)
                if gx % 200 == 0: d.text(((gx - x0) * z + 2, 1), str(gx), fill=(160, 0, 160), font=FS)
            for gy in range((y0 // 100 + 1) * 100, y1, 100):
                d.line([(0, (gy - y0) * z), (8 if gy % 200 else 14, (gy - y0) * z)], fill=(160, 0, 160), width=1)
                if gy % 200 == 0: d.text((2, (gy - y0) * z + 1), str(gy), fill=(160, 0, 160), font=FS)
            f = f'/home/claude/plates/pl{k:02d}_v{r * cols + c + 1}.png'; v.save(f); out.append((f, v.size, (x0, y0, round(z, 4))))
    return out
if __name__ == '__main__':
    for k in [int(a) for a in sys.argv[1:]]:
        for o in views(k): print(k, o)
