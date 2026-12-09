"""erasecheck.py page erased.tif out.png id,id,...: scan / scan with the letters erased, around each letter."""
import sys, json
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
page, E, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]; ids = sys.argv[4].split(',') if len(sys.argv) > 4 else None
L = [l for l in json.load(open('/home/claude/letters/labels.json')) if l['page'] == page and (ids is None or l['id'] in ids)]
A = Image.open('/mnt/user-data/uploads/20220907-%04d.tif' % page).convert('RGB'); B = Image.open(E); Z = 160; C = 6
o = Image.new('RGB', (C * (2 * Z + 10), ((len(L) + C - 1) // C) * (Z + 16)), 'white'); d = ImageDraw.Draw(o)
for i, l in enumerate(L):
    x0, y0, x1, y1 = l['box']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h = 110; r, c = divmod(i, C)
    for j, im in enumerate((A, B)): o.paste(im.crop((int(cx - h / 2), int(cy - h / 2), int(cx + h / 2), int(cy + h / 2))).resize((Z, Z)), (c * (2 * Z + 10) + j * Z, r * (Z + 16) + 14))
    d.text((c * (2 * Z + 10) + 2, r * (Z + 16)), '%s %s' % (l['id'], l['text']), fill=(0, 0, 160))
o.save(out)
