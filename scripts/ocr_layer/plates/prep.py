"""Preparation for the plates (PDF pages 57, 59, ..., 77): overview images, ink, connected components of letter size, sparse-text OCR of the margins."""
import sys, json, subprocess, os
import numpy as np
sys.path.insert(0, '/home/claude/fig'); import table
from PIL import Image
from scipy import ndimage
out = {}
for k, pno in enumerate(range(57, 79, 2), 1):
    jpg = f'/home/claude/batch/p{pno:02d}.jpg'; im = Image.open(jpg).convert('RGB'); W, H = im.size
    im.resize((1500, round(1500 * H / W)), Image.LANCZOS).save(f'/home/claude/plates/pl{k:02d}_overview.png')
    ink, sc = table.page_ink(jpg)
    lab, n = ndimage.label(ink, structure=np.ones((3, 3))); objs = ndimage.find_objects(lab); area = ndimage.sum(ink, lab, index=np.arange(1, n + 1))
    comps = []
    for i, sl in enumerate(objs):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if 12 <= max(h, w) <= 140 and min(h, w) >= 6 and area[i] >= 40:
            comps.append([int(sl[1].start), int(sl[0].start), int(sl[1].stop), int(sl[0].stop), int(area[i])])
    out[k] = dict(pno=pno, size=[W, H], sc=sc, ncomp=int(n), cands=len(comps))
    json.dump(comps, open(f'/home/claude/plates/pl{k:02d}_comps.json', 'w'))
    np.save(f'/home/claude/plates/pl{k:02d}_ink.npy', ink)
    subprocess.run(['tesseract', jpg, f'/home/claude/plates/pl{k:02d}_sparse', '-l', 'fra', '--psm', '11', '--dpi', '600', 'hocr'], capture_output=True)
    print(k, out[k], flush=True)
json.dump(out, open('/home/claude/plates/prep.json', 'w'))
