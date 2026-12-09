"""Compare candidate stand-in fonts with printed words: crop of the print above, candidates below at the x-height measured in the print."""
import sys, pickle, numpy as np
sys.path.insert(0, '/home/claude/font'); import ink, lay
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
L = lay.layers(); LM = '/usr/share/texmf/fonts/opentype/public/lm/'; ST = '/home/claude/repro/stand/'
def xh_of(path):
    f = TTFont(path); cm = f.getBestCmap(); gs = f.getGlyphSet(); p = BoundsPen(gs); gs[cm[ord('x')]].draw(p); return p.bounds[3] / f['head'].unitsPerEm
def word_band(pno, li, wis):
    """x-height band (rows where the ink profile is at least half its maximum) of some words of a line: (x-height px, x0, x1)."""
    l = L[pno - 1]['lines'][li]; ws = [l['words'][i] for i in wis]; Dk = ink.dark(pno); s = ink.scale(pno); x0 = int(ws[0]['x0']); x1 = int(ws[-1]['x1']); xs = np.arange(x0, x1)
    yb = ink.base_at(l, xs); rows = np.arange(-int(60 * s), int(25 * s)); prof = np.array([np.asarray(Dk[np.round(yb + r).astype(int), xs], np.float32).clip(0, 1).sum() for r in rows])
    lvl = 0.5 * prof.max(); on = np.nonzero(prof >= lvl)[0]; runs = np.split(on, np.nonzero(np.diff(on) > 1)[0] + 1); run = max(runs, key=len)
    return (rows[run[-1]] - rows[run[0]] + 1) / s, x0, x1, l
def strip(pno, li, wis, cands, text, pad=20):
    xh, x0, x1, l = word_band(pno, li, wis); s = ink.scale(pno); im = Image.open(ink.IMG % pno).convert('L'); y = l['base']
    c = im.crop((x0 - pad * s, int(y - 55 * s), x1 + pad * s, int(y + 25 * s)))
    if s == 2: c = c.resize((c.width // 2, c.height // 2), Image.LANCZOS)
    rows = [(c, f'print: x-height {xh:.1f} px, width {(x1 - x0) / s:.0f} px')]
    for name, path in cands:
        size = xh / xh_of(path); font = ImageFont.truetype(path, int(round(size))); wd = font.getlength(text)
        r = Image.new('L', (max(c.width, int(wd) + 2 * pad), 80), 255); d = ImageDraw.Draw(r); d.text((pad, 55), text, font=font, fill=0, anchor='ls'); rows.append((r, f'{name}: size {size:.1f} px, width {wd:.0f} px ({wd / ((x1 - x0) / s):.2f} of the print)'))
    return rows
def sheet(blocks, out):
    lab = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15); W = max(r.width for b in blocks for r, t in b) + 520; H = sum(r.height + 4 for b in blocks for r, t in b) + 20 * len(blocks)
    im = Image.new('L', (W, H), 255); d = ImageDraw.Draw(im); y = 0
    for b in blocks:
        for r, t in b: im.paste(r, (0, y)); d.text((W - 510, y + r.height // 2), t, font=lab, fill=0, anchor='lm'); y += r.height + 4
        d.line((0, y + 8, W, y + 8), fill=128); y += 20
    im.save(out); print(out, im.size)
IT = [('LM italic', LM + 'lmroman10-italic.otf'), ('Old Standard Italic', ST + 'OldStandard-Italic.ttf'), ('Libre Bodoni Italic', ST + 'LibreBodoni-Italic.ttf'), ('Playfair Italic', ST + 'PlayfairDisplay-Italic.ttf')]
BI = [('LM bold italic', LM + 'lmroman10-bolditalic.otf'), ('Libre Bodoni Bold Italic', ST + 'LibreBodoni-BoldItalic.ttf'), ('Playfair Black Italic', ST + 'PlayfairDisplay-BlackItalic.ttf')]
SL = [('LM bold', LM + 'lmroman10-bold.otf'), ('Besley 700', ST + 'Besley-700.ttf'), ('Besley 900', ST + 'Besley-900.ttf'), ('TG Bonum bold', '/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrebonum-bold.otf'), ('Old Standard Bold', ST + 'OldStandard-Bold.ttf')]
if __name__ == '__main__':
    def words(pno, li): return [w['text'] for w in L[pno - 1]['lines'][li]['words']]
    print(words(48, 14), words(8, 44), words(5, 3)[:5], words(37, 8), words(10, 25)[:4])
    sheet([strip(48, 14, [0, 1, 2], IT, 'Tribu des Endostylés,'), strip(8, 44, [5, 6, 7], IT, 'prenant sa nourriture.')], 'st_it.png')
    sheet([strip(5, 3, [3], BI, 'pharynx'), strip(10, 25, [1, 2], BI, 'canal intestinal,')], 'st_bi.png')
    sheet([strip(37, 8, [0, 1], SL, 'Genre KOWALEWSKAIA.')], 'st_sl.png')
