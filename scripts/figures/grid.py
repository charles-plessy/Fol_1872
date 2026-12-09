import json, sys
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
b = json.load(open('/home/claude/svg/boxes.json'))
nm, x0, y0, x1, y1, step, out = sys.argv[1], *map(int, sys.argv[2:7]), sys.argv[7]
v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif')
im = Image.open(sp).convert('RGB').crop((v['x'] + x0, v['y'] + y0, v['x'] + x1, v['y'] + y1))
k = min(1, 900 / max(im.size)); im = im.resize((int(im.width * k), int(im.height * k)))
d = ImageDraw.Draw(im)
for g in range((x0 // step + 1) * step, x1, step): X = (g - x0) * k; d.line((X, 0, X, im.height), fill=(255, 0, 0)); d.text((X + 2, 2), str(g), fill=(255, 0, 0))
for g in range((y0 // step + 1) * step, y1, step): Y = (g - y0) * k; d.line((0, Y, im.width, Y), fill=(0, 0, 255)); d.text((2, Y + 2), str(g), fill=(0, 0, 255))
im.save(S + out)
