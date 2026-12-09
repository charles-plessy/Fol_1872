"""view.py out.png kind n [k | id,id,...]: TIFF / SVG before / SVG with drawn letters for k letters (default all) of a plate or figure."""
import sys, json, re, subprocess
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
out, kind, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); ARG = sys.argv[4] if len(sys.argv) > 4 else '999'; K = 999 if '.' in ARG else int(ARG); IDS = ARG.split(',') if '.' in ARG else None
T = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/lv.'
if kind == 'plate':
    PL = 'Fol_1872_pl%d' % n; A = '/home/claude/plate/out_pl%ds/%s_whole.svg' % (n, PL); B = '/home/claude/plate/out_pl%dL/%s_whole.svg' % (n, PL)
    ox, oy = json.load(open('/home/claude/plate/out_pl%ds/%s_parts.json' % (n, PL)))['frame_box_tif'][:2]
else:
    PL = 'Fol_1872_fig%d' % n; A = '/home/claude/svg/%s.svg' % PL; B = '/home/claude/svg/lettered/%s.svg' % PL
    b = json.load(open('/home/claude/svg/boxes.json'))[{1: 'p06_f0', 2: 'p06_f1', 3: 'p06_f2', 4: 'p08_f0', 5: 'p10_f0', 7: 'p23_f0', 10: 'p47_f0'}[n]]; ox, oy = b['x'], b['y']
R = json.load(open('/home/claude/letters/report_%s.json' % PL))['labels']; L = [l for l in json.load(open('/home/claude/letters/labels.json')) if l['id'] in R and (IDS is None or l['id'] in IDS)][:K]
tif = Image.open('/mnt/user-data/uploads/20220907-%04d.tif' % L[0]['page']); SA, SB = open(A).read(), open(B).read()
def crop(s, x, y, w, h, z):
    s = re.sub(r'width="[^"]*" height="[^"]*" viewBox="[^"]*"', 'viewBox="%d %d %d %d"' % (x, y, w, h), s, count=1); open(T + 'svg', 'w').write(s)
    subprocess.run(['rsvg-convert', '-w', str(z), '-h', str(z), '-b', 'white', '-o', T + 'png', T + 'svg'], check=True); return Image.open(T + 'png').convert('RGB')
Z = 130; C = 6; F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
rows = (len(L) + C - 1) // C; o = Image.new('RGB', (C * (3 * Z + 14), rows * (Z + 18)), 'white'); d = ImageDraw.Draw(o)
for i, l in enumerate(L):
    x0, y0, x1, y1 = R[l['id']]['ink']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h = 90
    ims = [tif.crop((int(cx - h / 2), int(cy - h / 2), int(cx + h / 2), int(cy + h / 2))).convert('RGB').resize((Z, Z))]
    ims += [crop(s, 2 * (cx - h / 2 - ox), 2 * (cy - h / 2 - oy), 2 * h, 2 * h, Z) for s in (SA, SB)]
    r, c = divmod(i, C); X = c * (3 * Z + 14); Y = r * (Z + 18)
    for j, im in enumerate(ims): o.paste(im, (X + j * Z, Y + 16))
    d.text((X + 2, Y + 1), '%s %s  rm %s' % (l['id'], l['text'], sum(R[l['id']]['removed'].values())), fill=(0, 0, 160), font=F)
o.save(out)
