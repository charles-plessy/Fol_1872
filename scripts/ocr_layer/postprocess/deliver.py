"""Check sheets, check PDF and figure-letter sheet for a batch. Usage: deliver.py <build name> <first printed page> <last printed page>"""
import sys, json, re, html, subprocess, shutil, os
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch
from PIL import Image, ImageDraw, ImageFont
batch.WD = '/home/claude/batch2'
name, p0, p1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
layers = json.load(open(f'/home/claude/fig/v3_{name}.json')); out = f'/home/claude/fig/v3_{name}.pdf'
OUT = '/mnt/user-data/outputs'; pages = {}
def page(pno):
    if pno not in pages: pages[pno] = batch.Page(pno)
    return pages[pno]
sheets = []
for n, L in enumerate(layers, 1):
    if not p0 <= L['printed'] <= p1: continue
    bb = subprocess.run(['pdftotext', '-bbox', '-f', str(n), '-l', str(n), out, '-'], capture_output=True, text=True).stdout
    L['poppler'] = [(float(a) / L['PTx'], float(b) / L['PTy'], float(c_) / L['PTx'], float(d) / L['PTy'], html.unescape(t))
                    for a, b, c_, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', bb)]
    sh = batch.check_sheet(L, page(L['pno'])); sh.save(f'/home/claude/batch2/final_check_{L["printed"]}.png'); sheets.append(sh.convert('RGB'))
chk = f'/home/claude/batch2/Fol_1872_p{p0}-{p1}_check.pdf'
sheets[0].save(chk, save_all=True, append_images=sheets[1:], resolution=150, quality=80)
print('check PDF:', chk, len(sheets), 'pages')
# figure letters of all inset figures: figure.rank in the file
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
old = {}
for f in sorted(os.listdir(OUT)):
    if re.match(r'Fol_1872_figure_letters_p\d+-\d+\.txt$', f):
        for ln in open(f'{OUT}/{f}', encoding='utf-8'):
            m = re.match(r'\s+(\d+\.\d+)\s+(\S+)\s*(.*)$', ln)
            if m: old[m.group(1)] = (m.group(2), m.group(3).strip())
tiles, txt, lastp = [], [], None
for L in layers:
    rank = {}
    for l in L['lines']:
        if l.get('role') != 'figletter': continue
        fig = l['fig']; rank[fig] = rank.get(fig, 0) + 1; key = f'{fig}.{rank[fig]}'; w = l['words'][0]
        if rank[fig] == 1: txt.append(f"p. {L['printed']}, Fig. {fig}.")
        note = old.get(key, ('', ''))[1] if old.get(key, ('', ''))[0] == w['text'] else ''
        if key in old and old[key][0] != w['text']: print('   reading changed since the previous list:', key, old[key][0], '->', w['text'])
        txt.append(f"    {key:5s} {w['text']:3s}" + (f"    {note}" if note else ''))
        pg = page(L['pno']); sc = pg.sc; asc0 = l['asc'] - l['desc']; x0, x1, y1 = w['x0'], w['x1'], l['base']; y0 = y1 - asc0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h = 45 * sc
        cr = pg.rgb.crop((int(cx - h), int(cy - h), int(cx + h), int(cy + h))).resize((150, 150), Image.LANCZOS); d = ImageDraw.Draw(cr); z = 150 / (2 * h)
        d.rectangle([(x0 - cx + h) * z, (y0 - cy + h) * z, (x1 - cx + h) * z, (y1 - cy + h) * z], outline=(220, 0, 0), width=1)
        tiles.append((f"{key}   {w['text']}", cr))
cols = 9; rows = (len(tiles) + cols - 1) // cols
sh = Image.new('RGB', (cols * 154, rows * 174), 'white'); d = ImageDraw.Draw(sh)
for k, (lab, cr) in enumerate(tiles):
    X, Y = (k % cols) * 154, (k // cols) * 174; sh.paste(cr, (X, Y + 22)); d.text((X + 3, Y + 2), lab, fill=(0, 0, 150), font=F)
figpages = sorted({L['printed'] for L in layers for l in L['lines'] if l.get('role') == 'figletter'})
base = f'Fol_1872_figure_letters_p{figpages[0]}-{figpages[-1]}'
sh.save(f'/home/claude/batch2/{base}.png')
head = ['Letters engraved in the inset figures, as transcribed in the text layer. Number = figure.rank in the file',
        f'(per figure: from top to bottom and left to right); the same numbers are on the image {base}.png.',
        'To correct a reading, give the number and the letter, for instance:  4.7 = e', '']
open(f'/home/claude/batch2/{base}.txt', 'w', encoding='utf-8').write('\n'.join(head + txt) + '\n')
print('letters:', len(tiles), base)
