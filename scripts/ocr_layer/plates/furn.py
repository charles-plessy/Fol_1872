"""Check sheet of the texts outside the frames: plate number, signatures, caption with its word boxes."""
import sys, json
sys.path.insert(0, '/home/claude/plates'); import plates, review
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
def sheet(ks, name, width=1500):
    rows = []
    for k in ks:
        layer, notes = plates.build(k); im, ink = review.page(k); ls = [l for l in layer['lines'] if l['role'] == 'plate']
        parts = []
        for l in ls:
            x0, x1 = l['words'][0]['x0'], l['words'][-1]['x1']; y1 = l['base'] + l['desc']; y0 = l['base'] - l['asc']
            c = im.crop((int(x0 - 25), int(y0 - 22), int(x1 + 25), int(y1 + 12))); d = ImageDraw.Draw(c)
            for w in l['words']:
                d.rectangle([w['x0'] - x0 + 25, 22, w['x1'] - x0 + 25, y1 - y0 + 22], outline=(220, 0, 0), width=1); d.text((w['x0'] - x0 + 26, 2), w['text'], fill=(0, 0, 150), font=F)
            d.line([0, l['base'] - y0 + 22, c.width, l['base'] - y0 + 22], fill=(0, 150, 0), width=1)
            parts.append(c)
        del review._c[k]
        cap = parts[-1]; z = min(1.0, width / cap.width); cap = cap.resize((round(cap.width * z), round(cap.height * z)), Image.LANCZOS)
        top = Image.new('RGB', (width, max(p.height for p in parts[:-1])), 'white'); x = 0
        for p in parts[:-1]: top.paste(p, (x, 0)); x += p.width + 30
        rows += [top, cap]
    sh = Image.new('RGB', (width, sum(r.height + 5 for r in rows)), 'white'); y = 0
    for r in rows: sh.paste(r, (0, y)); y += r.height + 5
    sh.save(name); return sh.size
if __name__ == '__main__':
    print(sheet([1, 2, 3, 4, 5, 6], '/home/claude/plates/furn_a.png')); print(sheet([7, 8, 9, 10, 11], '/home/claude/plates/furn_b.png'))
