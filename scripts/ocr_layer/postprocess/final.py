import sys, json, copy, shutil
sys.path.insert(0, '/home/claude/batch'); sys.path.insert(0, '/home/claude/fig')
import batch, seltest, pilot
from labels import BOX
from PIL import Image, ImageDraw, ImageFont
LABS = {int(k): v for k, v in json.load(open('/home/claude/fig/letters.json')).items()}
for pr in LABS:
    for lb in LABS[pr]:
        if lb['id'] in BOX: lb['box'] = list(BOX[lb['id']])
json.dump(LABS, open('/home/claude/fig/letters.json', 'w'), ensure_ascii=False, indent=0)
PNO = {450: 6, 452: 8, 454: 10}; RGB = {pr: Image.open(f'/home/claude/batch/p{n:02d}.jpg').convert('RGB') for pr, n in PNO.items()}
tiles = [(pr, lb) for pr in LABS for lb in LABS[pr]]
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
sh = Image.new('RGB', (9 * 154, -(-len(tiles) // 9) * 174), 'white'); d = ImageDraw.Draw(sh)
for k, (pr, lb) in enumerate(tiles):
    x0, y0, x1, y1 = lb['box']; cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    im = RGB[pr].crop((cx - 75, cy - 75, cx + 75, cy + 75)).copy(); dd = ImageDraw.Draw(im)
    dd.rectangle((x0 - cx + 75 - 3, y0 - cy + 75 - 3, x1 - cx + 75 + 3, y1 - cy + 75 + 3), outline=(255, 0, 0))
    sh.paste(im, ((k % 9) * 154, (k // 9) * 174 + 22)); d.text(((k % 9) * 154 + 2, (k // 9) * 174 + 2), f"p.{pr} Fig.{lb['fig']}  {lb['text']}", fill=(0, 0, 160), font=F)
sh.save('/home/claude/fig/letters_check.png')
for name, small in (('A', False), ('B', True)):
    layers = []
    for L0 in pilot.BASE:
        L = copy.deepcopy(L0)
        if L['printed'] != 445: L, info = pilot.rebuild(L, LABS.get(L['printed'], []), small)
        pilot.fix_gaps(L); layers.append(L)
    out = f'/home/claude/fig/pilot_{name}.pdf'
    batch.write_pdf(layers, out)
    json.dump(layers, open(f'/home/claude/fig/pilot_{name}.json', 'w'), ensure_ascii=False)
    seltest.report(out, layers, f'VARIANT {name}', verbose=False)
    pilot.diag(out, layers)
    batch.verify(copy.deepcopy(layers), out)
    if name == 'A':
        L = next(x for x in layers if x['printed'] == 447)
        for l in L['lines']:
            if any('«' in w['text'] or '»' in w['text'] for w in l['words']):
                gaps, s = pilot.line_size(l)
                print('  p.447 line with guillemets, font %.1f px:' % s, ' '.join(f"[{w['text']}]" + (f'{g / s:.2f}' if g is not None else '') for w, g in zip(l['words'], gaps + [None])))
        unsure = {'450.10': 'faint, touches the drawing', '452.6': 'i or e', '452.0': 'script M followed by a dot', '452.7': 'σ or o'}
        out_ = ['Letters engraved in the inset figures of pp. 450, 452 and 454, as transcribed in the pilot text layer.',
                'Order = order in the file (per figure: figure number, letters from top to bottom and left to right, legend).',
                'x, y = top left corner of the letter on the page image, in pixels at 600 dpi.', '']
        n = 0
        for L in layers:
            for l in L['lines']:
                if l.get('role') == 'fignum': out_.append(f"p. {L['printed']}, {l['words'][0]['text']}")
                if l.get('role') == 'figletter':
                    w = l['words'][0]; n += 1
                    out_.append(f"    {w['text']:3s} x {round(w['x0']):5d}  y {round(l['base'] - l['asc']):5d}" + (f"    uncertain reading: {unsure[w['id']]}" if w['id'] in unsure else ''))
        out_ += ['', f'{n} letters. Not transcribed: the monogram of the draughtsman (HF) in Figs 2, 3, 4 and 5; the arrow in Fig. 5.',
                 'Readings were constrained by the list of letters at the end of the Word document and by the letters cited in the text',
                 '(E endostyle, B bouche, N nerf principal, M muscles, l lignes vibratiles, α arcs vibratiles, τ cellules tactiles, œ œsophage, i intestin, a anus).']
        open('/mnt/user-data/outputs/Fol_1872_figure_letters_pilot.txt', 'w').write('\n'.join(out_) + '\n')
for v in 'AB': shutil.copy(f'/home/claude/fig/pilot_{v}.pdf', f'/mnt/user-data/outputs/Fol_1872_p445-455_pilot_{v}.pdf')
shutil.copy('/home/claude/fig/letters_check.png', '/mnt/user-data/outputs/Fol_1872_figure_letters_pilot.png')
