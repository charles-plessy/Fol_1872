"""Check material for the plates: a PDF with, for each plate, an overview with the numbered boxes and a sheet of enlarged labels; a text list."""
import sys, json, io
sys.path.insert(0, '/home/claude/plates'); import plates, review
from PIL import Image, ImageDraw, ImageFont
FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
ROM = plates.ROMAN
def unsure_map(k, layer):
    rd = json.load(open(f'/home/claude/plates/read_{k:02d}.json')); out = {}
    for key, note in rd.get('unsure', {}).items():
        for l in layer['lines']:
            if l['role'] != 'platelabel': continue
            w = l['words'][0]
            if key.startswith('c') and l['src'] == key: out[l['num']] = note
            if key.startswith('x:') and l['src'] == 'x':
                cx, cy = [int(v) for v in key[2:].split(',')]
                if abs((w['x0'] + w['x1']) / 2 - cx) <= 6 and abs(l['base'] - l['asc'] / 2 - cy) <= 6: out[l['num']] = note
    assert len(out) == len(rd.get('unsure', {})), (k, out, rd.get('unsure'))
    return out
def overview(k, layer, uns, width=2300):
    im, ink = review.page(k); z = width / im.width; v = im.resize((width, round(im.height * z)), Image.LANCZOS); d = ImageDraw.Draw(v)
    for l in layer['lines']:
        ws = l['words']; x0, x1 = ws[0]['x0'], ws[-1]['x1']; y1 = l['base'] + l['desc']; y0 = l['base'] - l['asc']
        if l['role'] == 'platelabel':
            col = (230, 120, 0) if l['num'] in uns else (215, 0, 0)
            d.rectangle([x0 * z - 2, y0 * z - 2, x1 * z + 2, y1 * z + 2], outline=col, width=1)
            d.text((x1 * z + 4, y0 * z - 9), l['num'].split('.')[1], fill=(0, 60, 200), font=FB)
        else:
            for w in ws: d.rectangle([w['x0'] * z - 2, y0 * z - 2, w['x1'] * z + 2, y1 * z + 2], outline=(0, 140, 0), width=1)
    return v
def sheet(k, layer, uns, cols=10, t=150):
    im, ink = review.page(k); ls = [l for l in layer['lines'] if l['role'] == 'platelabel']; rows = (len(ls) + cols - 1) // cols
    sh = Image.new('RGB', (cols * (t + 4), 40 + rows * (t + 24)), 'white'); d = ImageDraw.Draw(sh)
    d.text((4, 6), f'Plate {ROM[k]}: number in the file, reading (orange: uncertain)', fill=(0, 0, 0), font=FT)
    for q, l in enumerate(ls):
        w = l['words'][0]; x0, x1, y1 = w['x0'], w['x1'], l['base']; y0 = y1 - l['asc']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hh = 75
        cr = im.crop((int(cx - hh), int(cy - hh), int(cx + hh), int(cy + hh))).resize((t, t), Image.LANCZOS); dd = ImageDraw.Draw(cr); zz = t / (2 * hh)
        col = (230, 120, 0) if l['num'] in uns else (215, 0, 0)
        dd.rectangle([(x0 - cx + hh) * zz - 1, (y0 - cy + hh) * zz - 1, (x1 - cx + hh) * zz + 1, (y1 - cy + hh) * zz + 1], outline=col, width=1 if l['num'] not in uns else 2)
        X, Y = (q % cols) * (t + 4), 40 + (q // cols) * (t + 24); sh.paste(cr, (X, Y + 22)); d.text((X + 3, Y + 2), f"{l['num']}   {w['text']}", fill=(200, 90, 0) if l['num'] in uns else (0, 0, 150), font=FS)
    return sh
def main(ks, out_pdf, out_txt):
    pages, txt = [], []
    txt += ['Texts of the plates (PDF pages 57, 59, ... 77), as transcribed in the text layer.',
            'Number = plate.rank in the file (per plate: in bands of 250 pixels from top to bottom, and from left to right within a band);',
            'the same numbers are in Fol_1872_plates_check.pdf (for each plate: an overview, then the enlarged labels).',
            'A figure number is transcribed with its full stop where one is engraved.',
            'To correct a reading, give the number and the text, for instance:  IV.57 = β      To remove a label:  IV.57 = (none)', '']
    for k in ks:
        layer = json.load(open(f'/home/claude/plates/layer_{k:02d}.json')); uns = unsure_map(k, layer)
        pl = [l for l in layer['lines'] if l['role'] == 'plate']
        txt.append(f'Plate {ROM[k]} (PDF page {layer["pno"]})')
        for name, l in zip(('plate number', 'left signature', 'right signature', 'caption'), [pl[0], pl[1], pl[2], pl[3]]): txt.append(f"    {name + ':':17s} {' '.join(w['text'] for w in l['words'])}")
        for l in layer['lines']:
            if l['role'] == 'platelabel': txt.append(f"    {l['num']:9s} {l['words'][0]['text']:5s}" + (f"   uncertain: {uns[l['num']]}" if l['num'] in uns else ''))
        txt.append('')
        for im in (overview(k, layer, uns), sheet(k, layer, uns)):
            b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=82); pages.append(Image.open(io.BytesIO(b.getvalue())))
        del review._c[k]
    pages[0].save(out_pdf, 'PDF', save_all=True, append_images=pages[1:], resolution=150)
    open(out_txt, 'w', encoding='utf-8').write('\n'.join(txt) + '\n'); print(out_pdf, len(pages), 'pages;', out_txt, len(txt), 'lines')
if __name__ == '__main__':
    main(range(1, 12), '/home/claude/plates/Fol_1872_plates_check.pdf', '/home/claude/plates/Fol_1872_plate_letters.txt')
