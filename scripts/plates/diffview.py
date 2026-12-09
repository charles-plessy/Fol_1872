"""diffview.py old.svg new.svg out.png [width] [crop x,y,w,h in SVG units]: dots only in old red, only in new green, in both grey."""
import sys, subprocess, numpy as np, re
from PIL import Image
a, b, out = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 1400
def ras(f):
    s = open(f).read()
    if len(sys.argv) > 5:
        x, y, w, h = sys.argv[5].split(','); s = re.sub(r'width="[^"]*" height="[^"]*" viewBox="[^"]*"', 'viewBox="%s %s %s %s"' % (x, y, w, h), s, 1)
    open('/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/d.svg', 'w').write(s)
    subprocess.run(['rsvg-convert', '-w', str(W), '-b', 'white', '-o', '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/d.png', '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/d.svg'], check=True)
    return np.array(Image.open('/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/d.png').convert('L')) < 235
A, B = ras(a), ras(b)
o = np.full(A.shape + (3,), 255, np.uint8); o[A & B] = (150, 150, 150); o[A & ~B] = (230, 0, 0); o[B & ~A] = (0, 170, 0)
Image.fromarray(o).save(out); print('old only', int((A & ~B).sum()), 'new only', int((B & ~A).sum()), 'both', int((A & B).sum()))
