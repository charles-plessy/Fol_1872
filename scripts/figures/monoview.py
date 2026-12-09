"""Sheet: scan crop over the SVG rendering for each monogram region. Usage: monoview.py out.png [svgdir]"""
import json, subprocess, sys
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
b = json.load(open('/home/claude/svg/boxes.json'))
MONO = json.load(open('/home/claude/svg/monograms.json'))
D = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/svg/'
tiles = []
for n, (nm, x0, y0, x1, y1) in MONO.items():
    v = b[nm]; sp = v.get('scan', '/mnt/user-data/uploads/20220907-0006.tif'); m = 15
    a = Image.open(sp).convert('L').crop((v['x'] + x0 - m, v['y'] + y0 - m, v['x'] + x1 + m, v['y'] + y1 + m))
    subprocess.run(['rsvg-convert', '-w', str(v['w'] * 2), '-b', 'white', '-o', S + 'sv.png', D + 'Fol_1872_fig%s.svg' % n])
    s = Image.open(S + 'sv.png').convert('L').crop((2 * (x0 - m), 2 * (y0 - m), 2 * (x1 + m), 2 * (y1 + m))).resize(a.size, Image.LANCZOS)
    k = 260 / max(a.size); a = a.resize((int(a.width * k), int(a.height * k)), Image.LANCZOS); s = s.resize(a.size, Image.LANCZOS)
    tiles.append((n, a, s))
o = Image.new('L', (len(tiles) * 270, 560), 255); d = ImageDraw.Draw(o)
for i, (n, a, s) in enumerate(tiles):
    d.text((i * 270 + 4, 2), 'fig %s' % n, fill=0); o.paste(a, (i * 270, 18)); o.paste(s, (i * 270, 290))
o.save(S + sys.argv[1])
