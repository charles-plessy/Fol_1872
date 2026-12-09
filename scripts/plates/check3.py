"""Comparison sheet: TIFF / B (grey dots) / C (cleaned image) on details of plate I. Usage: check3.py outdir sheet.png"""
import sys, numpy as np, json, subprocess
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
D = sys.argv[1]; S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
K = 5506 / 1500; M = np.load('/home/claude/plate/jpg2tif.npy')
info = json.load(open(D + 'Fol_1872_pl1_parts.json')); FX0, FY0 = info['frame_box_tif'][:2]
subprocess.run(['rsvg-convert', '-w', str((info['frame_box_tif'][2] - FX0) * 2), '-b', 'white', '-o', S + 'w3.png', D + 'Fol_1872_pl1_whole.svg'])
tif = Image.open('/mnt/user-data/uploads/20220907-0057.tif'); svg = Image.open(S + 'w3.png').convert('L'); cl = Image.open(D + 'Fol_1872_pl1_whole_clean.jpg')
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26)
rows = []
for nm, (vx, vy, vw, vh) in (('Fig. 3, head', (620, 640, 280, 230)), ('Fig. 4, granules', (1000, 1250, 260, 220)), ('Fig. 2, stained paper', (1120, 700, 150, 120)), ('Fig. 1, upper part', (240, 220, 250, 200))):
    p = np.array([vx * K, vy * K]) @ M[:, :2].T + M[:, 2]; x, y = int(p[0]), int(p[1]); w, h = int(vw * K), int(vh * K)
    t = [tif.crop((x, y, x + w, y + h)), svg.crop(((x - FX0) * 2, (y - FY0) * 2, (x - FX0 + w) * 2, (y - FY0 + h) * 2)).resize((w, h), Image.LANCZOS).convert('RGB'), cl.crop((x - FX0, y - FY0, x - FX0 + w, y - FY0 + h)).convert('RGB')]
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
o.save(sys.argv[2])
