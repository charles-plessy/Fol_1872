"""stainsheet.py stats.npz tif out.png [k]: the k largest dots marked as stain, each in a 120-px crop of the scan (default 20)."""
import sys, numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
d = np.load(sys.argv[1]); k = int(sys.argv[4]) if len(sys.argv) > 4 else 20
mR, mB, cnt, cx, cy, mean = [d[x] for x in ('mR', 'mB', 'cnt', 'cx', 'cy', 'mean')]
e = mB - (1.08 * mR + 0.03); st = (cnt >= 4) & (((mB > 1.9 * mR) & (e > 0.02)) | (e > 0.08)); st[0] = False
idx = np.where(st)[0]; idx = idx[np.argsort(-(cnt[idx] * mean[idx]))][:k]
tif = Image.open(sys.argv[2]); o = Image.new('RGB', (5 * 240, ((len(idx) + 4) // 5) * 240), 'white')
for i, j in enumerate(idx):
    x, y = int(cx[j]), int(cy[j]); t = tif.crop((x - 60, y - 60, x + 60, y + 60)).convert('RGB').resize((230, 230))
    ImageDraw.Draw(t).text((3, 3), '%d,%d d%.0f' % (x, y, mean[j]), fill='blue'); o.paste(t, ((i % 5) * 240, (i // 5) * 240))
o.save(sys.argv[3]); print(int(st.sum()), 'stain dots,', int(cnt[st].sum()), 'px at 1200 dpi')
