"""stain_review.py out.png (name ending _dense.png: only dots in dense areas) n1 n2 ...: for each plate, the 12 largest dots marked as stain (rule of plate3.py), in crops of the scan."""
import sys, json, numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
S = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/'
def rule(d):
    mR, mB, cnt = d['mR'], d['mB'], d['cnt']; ex = mB - (1.08 * mR + 0.03); r = mB / np.maximum(mR, 1e-3); sm = np.maximum(d['w'], d['h']) <= 160
    st = (cnt >= 4) & ((sm & (((r >= 2.2) & (ex > 0.025)) | ((r >= 1.9) & (ex > 0.065)) | (ex > 0.08))) | ((r >= 2.4) & (ex > 0.08)))
    st &= (d['dn'] < 0.1) | (ex - d['nx'] > 0.15) | ((r >= 2.8) & (ex - d['nx'] > 0.05))
    if DENSE: st &= d['dn'] >= 0.1
    st[0] = False; return st
DENSE = sys.argv[1].endswith('_dense.png')
K = 12; pls = [int(a) for a in sys.argv[2:]]; o = Image.new('RGB', (K * 130, len(pls) * 130), 'white')
for row, n in enumerate(pls):
    src = '/mnt/user-data/uploads/20220907-0057.tif' if n == 1 else json.load(open('pl%d.json' % n))['src']
    d = np.load(S + 'st%d.npz' % n); st = rule(d); idx = np.where(st)[0]; idx = idx[np.argsort(-(d['cnt'][idx] * d['mean'][idx]))][:K]
    tif = Image.open(src)
    for i, j in enumerate(idx):
        x, y = int(d['cx'][j]), int(d['cy'][j]); t = tif.crop((x - 50, y - 50, x + 50, y + 50)).convert('RGB').resize((125, 125))
        ImageDraw.Draw(t).text((2, 2), '%d' % n, fill='blue'); o.paste(t, (i * 130, row * 130))
o.save(sys.argv[1])
