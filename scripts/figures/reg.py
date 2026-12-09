"""Find the boxes of the grey figure images of the re-typeset in the 600-dpi scans; adds them to boxes.json.
Usage: reg.py scan.tif name [name ...]"""
import cv2, numpy as np, json, sys, os
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
big = np.array(Image.open(sys.argv[1]).convert('L'))
res = json.load(open('/home/claude/svg/boxes.json')) if os.path.exists('/home/claude/svg/boxes.json') else {}
for name in sys.argv[2:]:
    old = cv2.imread('/home/claude/repro/img/%s.png' % name, 0)
    dpi = Image.open('/home/claude/repro/img/%s.png' % name).info.get('dpi', (600, 600))[0]
    if dpi < 450: old = cv2.resize(old, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)   # images of 300 dpi brought to the 600 dpi of the scans
    best = None
    for s in np.arange(0.94, 1.07, 0.005):
        t = cv2.resize(old, None, fx=s / 2, fy=s / 2, interpolation=cv2.INTER_AREA)
        b = cv2.resize(big, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        r = cv2.matchTemplate(b, t, cv2.TM_CCOEFF_NORMED); _, v, _, loc = cv2.minMaxLoc(r)
        if best is None or v > best[0]: best = (v, s, loc[0] * 2, loc[1] * 2)
    v, s, x, y = best; res[name] = dict(scan=sys.argv[1], score=round(float(v), 3), scale=round(float(s), 3), x=int(x), y=int(y), w=int(round(old.shape[1] * s)), h=int(round(old.shape[0] * s)))
    print(name, res[name])
json.dump(res, open('/home/claude/svg/boxes.json', 'w'), indent=1)
