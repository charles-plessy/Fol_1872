import json, sys
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
b = json.load(open('/home/claude/svg/boxes.json')); MONO = json.load(open('/home/claude/svg/monograms.json')); C = json.load(open('/home/claude/svg/mono_canon.json'))
tiles = []
for n in C:
    nm, x0, y0, x1, y1 = MONO[n]; v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif'); k = 4
    a = Image.open(sp).convert('RGB').crop((v['x'] + x0, v['y'] + y0, v['x'] + x1, v['y'] + y1)); a = a.resize((a.width * k, a.height * k), Image.LANCZOS)
    d = ImageDraw.Draw(a)
    for p, q in C[n]['lines'].values(): d.line(((p[0] - x0) * k, (p[1] - y0) * k, (q[0] - x0) * k, (q[1] - y0) * k), fill=(255, 0, 0), width=2)
    d.text((4, 4), 'fig ' + n, fill=(0, 0, 255)); tiles.append(a)
for half, sel in (('a', tiles[:4]), ('b', tiles[4:])):
    W = sum(t.width + 10 for t in sel); o = Image.new('RGB', (W, max(t.height for t in sel)), 'white'); x = 0
    for t in sel: o.paste(t, (x, 0)); x += t.width + 10
    o.thumbnail((2000, 600)); o.save(S + 'oc_%s.png' % half)
