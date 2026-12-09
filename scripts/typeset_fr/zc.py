"""Crops of given lines from the scan and from the new setting, stacked: python3 zc.py out.png pno:li[:wi0-wi1] ..."""
import sys, pickle, subprocess, glob, os
sys.path.insert(0, '/home/claude/font'); import ink, lay
from PIL import Image
L = lay.layers(); LO = pickle.load(open('layout.pkl', 'rb')); _pg = {}
def page(pno, dpi=300):
    if (pno, dpi) not in _pg:
        subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(pno), '-l', str(pno), '-gray', '-png', 'repro.pdf', 'tmp_z'], check=True)
        f = sorted(glob.glob('tmp_z*.png'))[-1]; im = Image.open(f).convert('L'); im.load(); os.remove(f); _pg[(pno, dpi)] = im
    return _pg[(pno, dpi)]
def crops(pno, li, a=None, b=None, pad=25, up=50, dn=22):
    l = L[pno - 1]['lines'][li]; ws = l['words'][a:(b + 1 if b is not None else None)]; y = l['base']; s = ink.scale(pno); im = Image.open(ink.IMG % pno).convert('L')
    c1 = im.crop((int(ws[0]['x0'] - pad * s), int(y - up * s), int(ws[-1]['x1'] + pad * s), int(y + dn * s)))
    if s == 2: c1 = c1.resize((c1.width // 2, c1.height // 2), Image.LANCZOS)
    P = LO[pno]; ll = [x for x in P['lines'] if x['li'] == li][0]; k = P['pt'] / 0.24; keys = {(pno, li, i) for i in range(len(l['words']))[a:(b + 1 if b is not None else None)]}
    wl = [w for sg in ll['segs'] for w in sg['words'] if w['key'] in keys]; yy = ll['y'] * k; pm = page(pno)
    c2 = pm.crop((int(min(w['a'] for w in wl) * k - pad), int(yy - up), int(max(w['b'] for w in wl) * k + pad), int(yy + dn)))
    return c1, c2
if __name__ == '__main__':
    rows = []
    for spec in sys.argv[2:]:
        p = spec.split(':'); pno, li = int(p[0]), int(p[1]); a, b = (int(x) for x in p[2].split('-')) if len(p) > 2 else (None, None); rows.append(crops(pno, li, a, b))
    side = '--stack' not in sys.argv
    W = max(a.width + b.width + 20 for a, b in rows); H = sum(max(a.height, b.height) + 6 for a, b in rows); out = Image.new('L', (W, H), 255); y = 0
    for a, b in rows: out.paste(a, (0, y)); out.paste(b, (a.width + 20, y)); y += max(a.height, b.height) + 6
    out.save(sys.argv[1]); print(out.size)
