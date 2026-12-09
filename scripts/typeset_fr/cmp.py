"""Compare typeset pages with the scans: side by side, and overlaid (scan in red, new setting in blue-green; agreement comes out dark)."""
import sys, subprocess, numpy as np
sys.path.insert(0, '/home/claude/font'); import ink
from PIL import Image
D = '/home/claude/repro/'
def render(pdf, page, dpi):
    subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(page), '-l', str(page), '-gray', '-png', pdf, D + 'tmp_pg'], check=True)
    import glob; f = sorted(glob.glob(D + 'tmp_pg*.png'))[-1]; im = Image.open(f).convert('L'); im.load(); 
    for g in glob.glob(D + 'tmp_pg*.png'): 
        import os; os.remove(g)
    return im
def pair(pdf, page, pno, dpi=100, mode='side'):
    new = render(pdf, page, dpi); scan = Image.open(ink.IMG % pno).convert('L').resize(new.size, Image.LANCZOS)
    if mode == 'side':
        out = Image.new('L', (new.width * 2 + 10, new.height), 128); out.paste(scan, (0, 0)); out.paste(new, (new.width + 10, 0)); return out
    a = np.asarray(scan, np.float32); a = np.clip((a - a.min()) / (np.percentile(a, 70) - a.min() + 1e-6), 0, 1) * 255; b = np.asarray(new, np.float32)
    return Image.fromarray(np.dstack([b, a, a]).astype(np.uint8))             # scan ink -> red missing? : scan dark removes green/blue -> red; new dark removes red -> cyan
if __name__ == '__main__':
    pdf = sys.argv[1]; page = int(sys.argv[2]); pno = int(sys.argv[3]); mode = sys.argv[4]; dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 100
    im = pair(pdf, page, pno, dpi, mode); crop = [int(v) for v in sys.argv[7:11]] if len(sys.argv) > 10 else None
    if crop: im = im.crop(crop)
    im.save(sys.argv[6]); print(im.size)
