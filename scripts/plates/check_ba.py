"""Sheet TIFF / B before / B after on details given in TIFF pixels. Usage: check_ba.py dirA dirB name tif sheet.png 'title:x,y,w,h' ..."""
import sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
A, B, PL, TIF, OUTP = sys.argv[1:6]; S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
FX0, FY0, FX1, FY1 = json.load(open(A + PL + '_parts.json'))['frame_box_tif']
ims = []
for i, D in enumerate((A, B)):
    subprocess.run(['rsvg-convert', '-w', str((FX1 - FX0) * 2), '-b', 'white', '-o', S + 'ba%d.png' % i, D + PL + '_whole.svg']); ims.append(Image.open(S + 'ba%d.png' % i).convert('L'))
tif = Image.open(TIF); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26); rows = []
for a in sys.argv[6:]:
    nm, xs = a.split(':'); x, y, w, h = map(int, xs.split(','))
    t = [tif.crop((x, y, x + w, y + h)).convert('RGB')] + [s.crop(((x - FX0) * 2, (y - FY0) * 2, (x - FX0 + w) * 2, (y - FY0 + h) * 2)).resize((w, h), Image.LANCZOS).convert('RGB') for s in ims]
    k = 460 / w; rows.append((nm, [i.resize((460, int(h * k)), Image.LANCZOS) for i in t]))
H = sum(r[1][0].height + 50 for r in rows) + 50
o = Image.new('RGB', (3 * 470 + 10, H), 'white'); dr = ImageDraw.Draw(o)
for i, t in enumerate(['TIFF scan', 'B before', 'B with stain test']): dr.text((10 + i * 470, 10), t, fill='black', font=F)
y = 50
for nm, ts in rows:
    dr.text((10, y), nm, fill='black', font=F); y += 40
    for i, t in enumerate(ts): o.paste(t, (10 + i * 470, y))
    y += ts[0].height + 10
o.save(OUTP)
