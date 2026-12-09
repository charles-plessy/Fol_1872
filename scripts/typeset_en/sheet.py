"""Contact sheet of pages of a PDF: python3 sheet.py file.pdf out.png first last [dpi] [columns]"""
import sys, subprocess, glob, os
from PIL import Image
pdf, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 40; cols = int(sys.argv[6]) if len(sys.argv) > 6 else 6
tmp = '/tmp/claude-0/-home-claude/e1153ede-6e64-5397-b16a-03569b19680b/scratchpad/v/sh'
for f in glob.glob(tmp + '-*.png'): os.remove(f)
subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(a), '-l', str(b), '-gray', '-png', pdf, tmp], check=True)
fs = sorted(glob.glob(tmp + '-*.png')); ims = [Image.open(f) for f in fs]
# crop the outer white: keep the text block region
crop = [im.crop((int(im.width * 0.10), int(im.height * 0.13), int(im.width * 0.90), int(im.height * 0.82))) for im in ims]
w, h = crop[0].size; rows = (len(crop) + cols - 1) // cols
s = Image.new('L', (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), 160)
for k, im in enumerate(crop): s.paste(im, ((k % cols) * (w + 6), (k // cols) * (h + 6)))
s.save(out); print(s.size, len(crop), 'pages')
