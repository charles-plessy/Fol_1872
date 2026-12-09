"""Checks on the pilot PDF: extracted text vs Word text, engine word boxes vs ink, search, check sheet."""
import json, re, subprocess, html, sys, difflib
import numpy as np, pymupdf
from PIL import Image, ImageDraw, ImageFont
PT, OFF = 0.24, 0.72          # points per pixel; CropBox offset in points
SOFT, NBSP = '­', ' '
pdf = sys.argv[1]
layer = json.load(open('layer_p1.json'))
show = lambda t: t.replace(SOFT, '¬').replace(NBSP, '~')

def poppler_words():
    out = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    return [(float(a) / PT, float(b) / PT, float(c) / PT, float(d) / PT, html.unescape(t))
            for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', out)]

def mupdf_words():
    pg = pymupdf.open(pdf)[0]
    return [((w[0] + OFF) / PT, (w[1] + OFF) / PT, (w[2] + OFF) / PT, (w[3] + OFF) / PT, w[4]) for w in pg.get_text('words')]

def compare(name, eng):
    dev = []
    for l in layer:
        for w in l['words']:
            base = l['baseline_px'] + l['slope'] * (w['x0'] - l['bx0'])
            top, bot = base - l['asc'], base + l['desc']
            hit = [e for e in eng if w['x0'] - 2 <= (e[0] + e[2]) / 2 <= w['x1'] + 2 and top - 30 <= (e[1] + e[3]) / 2 <= bot + 30]
            if not hit:
                print('  no engine word for', show(w['text'])); continue
            dev.append([min(e[0] for e in hit) - w['x0'], max(e[2] for e in hit) - w['x1'], min(e[1] for e in hit) - top, max(e[3] for e in hit) - bot])
    d = np.array(dev) * PT
    print(f'{name}: {len(dev)} words; deviation engine box - ink box, pt (median / max abs): '
          f'left {np.median(d[:,0]):+.2f}/{np.abs(d[:,0]).max():.2f}  right {np.median(d[:,1]):+.2f}/{np.abs(d[:,1]).max():.2f}  '
          f'top {np.median(d[:,2]):+.2f}/{np.abs(d[:,2]).max():.2f}  bottom {np.median(d[:,3]):+.2f}/{np.abs(d[:,3]).max():.2f}')

pw, mw = poppler_words(), mupdf_words()
compare('Poppler', pw); compare('MuPDF  ', mw)

# text: extraction vs Word text
ref = open('ref_p1.txt').read().split(' ')
got = subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True).stdout.replace('\f', '')
got = re.sub(r'[ \n]+', ' ', got.replace(SOFT + '\n', '').replace('-\n', '')).strip().split(' ')
refn = [t for r in ref for t in r.split(NBSP)]
sm = difflib.SequenceMatcher(None, got, refn, autojunk=False)
print('extracted words:', len(got), '| Word-text words (no-break spaces split):', len(refn))
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != 'equal':
        print(f'   {tag}: layer [{" ".join(got[i1:i2])}]  Word [{" ".join(refn[j1:j2])}]')

# search (MuPDF engine)
qs = ['représentant', 'd’approfondir', "d'approfondir", "l'hiver", 'résolus', 'peut‐être', 'peut-être', 'variabilité ;', 'sur les', 'Hermann Fol', 'Kowalewsky', 'dans ce groupe', 'Tome XXI', 'très‐peu']
for label, path in (('pilot', pdf), ('original', '/mnt/user-data/uploads/Fol_1872_FR_OCR.pdf')):
    pg = pymupdf.open(path)[0]
    print(f'MuPDF search hits, {label}:', {q: len(pg.search_for(q)) for q in qs})
print('MuPDF text, lines with soft hyphen or title:', [show(l) for l in pymupdf.open(pdf)[0].get_text().split('\n')[:9]])

# check sheet: each printed line with the engine boxes (Poppler) and the layer text beneath
img = Image.open('p1-000.jpg').convert('RGB')
X0, X1 = 430, 2330
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', 28)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
head = Image.new('RGB', (X1 - X0, 40), 'white')
ImageDraw.Draw(head).text((8, 6), 'p. 445: scan lines with the word boxes reported by Poppler; below each line the layer text.  ¬ = soft hyphen U+00AD,  ~ = no-break space U+00A0', font=fs, fill=(0, 0, 0))
rows = [head]
for l in layer:
    xs = [w['x0'] for w in l['words']] + [w['x1'] for w in l['words']]
    b = [l['baseline_px'] + l['slope'] * (x - l['bx0']) for x in (min(xs), max(xs))]
    top, bot = int(min(b) - l['asc']) - 16, int(max(b) + l['desc']) + 16
    strip = img.crop((X0, top, X1, bot)); d = ImageDraw.Draw(strip)
    k = 0
    for e in pw:
        if top < (e[1] + e[3]) / 2 < bot:
            d.rectangle([e[0] - X0, e[1] - top, e[2] - X0, e[3] - top], outline=(0, 90, 200) if k % 2 == 0 else (210, 80, 0), width=2); k += 1
    row = Image.new('RGB', (X1 - X0, 46), 'white'); d2 = ImageDraw.Draw(row)
    for j, w in enumerate(l['words']):
        d2.text((w['x0'] - X0, 5), show(w['text']), font=f, fill=(0, 70, 170) if j % 2 == 0 else (170, 60, 0))
    rows += [strip, row]
Hs = [r.height for r in rows]
sheet = Image.new('RGB', (X1 - X0, sum(Hs)), 'white'); y = 0; cuts = [0]
for r in rows:
    sheet.paste(r, (0, y)); y += r.height
    if y - cuts[-1] > 980 and r.height == 46: cuts.append(y)
sheet.save('check_p445.png'); cuts.append(sheet.height)
for i in range(len(cuts) - 1):
    sheet.crop((0, cuts[i], sheet.width, cuts[i + 1])).save(f'check_tile{i}.png')
print('check sheet', sheet.size, 'tiles', [(cuts[i], cuts[i + 1]) for i in range(len(cuts) - 1)])
