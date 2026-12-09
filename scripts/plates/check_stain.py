"""check_stain.py sheet.png 'title|n|dirA|dirB|tif|x,y,w,h' ...: TIFF / B before / B after / C after on details (TIFF px) of several plates."""
import sys, json, re, subprocess
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
T = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/cs.'; Z = 400
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
def svgcrop(f, x, y, w, h):
    s = open(f).read(); s = re.sub(r'width="[^"]*" height="[^"]*" viewBox="[^"]*"', 'viewBox="%d %d %d %d"' % (x, y, w, h), s, 1)
    open(T + 'svg', 'w').write(s); subprocess.run(['rsvg-convert', '-w', str(Z), '-h', str(Z), '-b', 'white', '-o', T + 'png', T + 'svg'], check=True)
    return Image.open(T + 'png').convert('RGB')
rows = []
for a in sys.argv[2:]:
    nm, n, A, B, tif, box = a.split('|'); x, y, w, h = map(int, box.split(',')); PL = 'Fol_1872_pl' + n
    FX0, FY0 = json.load(open(B + PL + '_parts.json'))['frame_box_tif'][:2]
    t = [Image.open(tif).crop((x, y, x + w, y + h)).convert('RGB').resize((Z, Z), Image.LANCZOS)]
    t += [svgcrop(D + PL + '_whole.svg', (x - FX0) * 2, (y - FY0) * 2, w * 2, h * 2) for D in (A, B)]
    t += [Image.open(B + PL + '_whole_clean.jpg').crop((x - FX0, y - FY0, x - FX0 + w, y - FY0 + h)).convert('RGB').resize((Z, Z), Image.LANCZOS)]
    rows.append((nm, t))
o = Image.new('RGB', (4 * (Z + 10) + 10, 40 + len(rows) * (Z + 40)), 'white'); dr = ImageDraw.Draw(o)
for i, s in enumerate(['TIFF scan', 'B before', 'B with stain test', 'C with stain test']): dr.text((10 + i * (Z + 10), 10), s, fill='black', font=F)
yy = 40
for nm, t in rows:
    dr.text((10, yy), nm, fill='black', font=F); yy += 28
    for i, im in enumerate(t): o.paste(im, (10 + i * (Z + 10), yy))
    yy += Z + 12
o.save(sys.argv[1])
