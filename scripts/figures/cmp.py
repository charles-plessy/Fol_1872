import json, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
big = Image.open('/mnt/user-data/uploads/20220907-0006.tif').convert('L')
b = json.load(open('/home/claude/svg/boxes.json'))['p06_f0']
sc = big.crop((b['x'], b['y'], b['x'] + b['w'], b['y'] + b['h'])).resize((2070, 3284), Image.LANCZOS)
tags = sys.argv[1:]
for box, nm in (((1000, 1800, 1700, 2900), 'A'), ((150, 100, 850, 1200), 'B')):
    tiles = [sc.crop(box)] + [Image.open('/home/claude/svg/fig1_%s.png' % d).convert('L').crop(box) for d in tags]
    w, h = tiles[0].size; o = Image.new('L', (w * len(tiles) + 20, h), 255)
    for i, t in enumerate(tiles): o.paste(t, (i * (w + 10), 0))
    o.save(S + 'cmp%s.png' % nm)
