"""Comparison sheet TIFF / B (grey dots) / C (cleaned image) on details given in TIFF pixels. Usage: check_gen.py outdir name tif sheet.png 'title:x,y,w,h' ..."""
import sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
D, PL, TIF, OUTP = sys.argv[1:5]; S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
info = json.load(open(D + PL + '_parts.json')); FX0, FY0, FX1, FY1 = info['frame_box_tif']
subprocess.run(['rsvg-convert', '-w', str((FX1 - FX0) * 2), '-b', 'white', '-o', S + 'w3.png', D + PL + '_whole.svg'])
tif = Image.open(TIF); svg = Image.open(S + 'w3.png').convert('L'); cl = Image.open(D + PL + '_whole_clean.jpg')
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26)
rows = []
for a in sys.argv[5:]:
    nm, xs = a.split(':'); x, y, w, h = map(int, xs.split(','))
    t = [tif.crop((x, y, x + w, y + h)).convert('RGB'), svg.crop(((x - FX0) * 2, (y - FY0) * 2, (x - FX0 + w) * 2, (y - FY0 + h) * 2)).resize((w, h), Image.LANCZOS).convert('RGB'), cl.crop((x - FX0, y - FY0, x - FX0 + w, y - FY0 + h)).convert('RGB')]
    s = 700 / w; rows.append((nm, [i.resize((700, int(h * s)), Image.LANCZOS) for i in t]))
heads = ['TIFF scan', 'B  grey dots (vector)', 'C  cleaned image (raster)']
H = sum(r[1][0].height + 50 for r in rows) + 50
o = Image.new('RGB', (3 * 710 + 10, H), 'white'); dr = ImageDraw.Draw(o)
for i, t in enumerate(heads): dr.text((10 + i * 710, 10), t, fill='black', font=F)
y = 50
for nm, ts in rows:
    dr.text((10, y), nm, fill='black', font=F); y += 40
    for i, t in enumerate(ts): o.paste(t, (10 + i * 710, y))
    y += ts[0].height + 10
o.save(OUTP)
