import json, sys
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
b = json.load(open('/home/claude/svg/boxes.json')); MONO = json.load(open('/home/claude/svg/monograms.json')); F = json.load(open('/home/claude/svg/mono_strokes_fit.json'))['strokes']
tiles = []
for n in sys.argv[2:]:
    nm, x0, y0, x1, y1 = MONO[n]; v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif'); k = 5
    a = Image.open(sp).convert('RGB').crop((v['x'] + x0, v['y'] + y0, v['x'] + x1, v['y'] + y1)); a = a.resize((a.width * k, a.height * k), Image.LANCZOS)
    d = ImageDraw.Draw(a)
    for g in range((x0 // 10 + 1) * 10, x1, 10): X = (g - x0) * k; d.line((X, 0, X, a.height), fill=(190, 190, 255)); d.text((X + 2, 2), str(g % 1000), fill=(0, 0, 200))
    for g in range((y0 // 10 + 1) * 10, y1, 10): Y = (g - y0) * k; d.line((0, Y, a.width, Y), fill=(190, 190, 255)); d.text((2, Y + 2), str(g % 1000), fill=(0, 0, 200))
    for s in F[n]: d.line([((x - x0) * k, (y - y0) * k) for x, y in s], fill=(255, 0, 0), width=1)
    d.text((a.width - 60, a.height - 15), 'fig ' + n, fill=(200, 0, 0)); tiles.append(a)
W = sum(t.width + 10 for t in tiles); o = Image.new('RGB', (W, max(t.height for t in tiles)), 'white'); x = 0
for t in tiles: o.paste(t, (x, 0)); x += t.width + 10
o.save(S + sys.argv[1]); print(o.size)
