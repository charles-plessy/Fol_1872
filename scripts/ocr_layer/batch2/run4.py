import sys, time
sys.path.insert(0, '/home/claude/batch')
import batch
batch.WD = '/home/claude/batch2'
batch.PAGES = list(range(2, 42))                      # printed pp. 446-485
batch.SIGNATURE.update({17: ['Tome', 'XXI,', '2me', 'Partie.', '59'], 25: ['Tome', 'XXI,', '2me', 'Partie.', '60'], 33: ['Tome', 'XXI,', '2me', 'Partie.', '61'], 41: ['Tome', 'XXI,', '2me', 'Partie.', '62']})
_orig = batch.parse_hocr
def parse_hocr(path):
    lines = _orig(path)
    if path.endswith('p15.hocr'):      # p. 459: number and legend of Fig. 6, read by Tesseract together with the lines beside them; added by hand later
        out = []
        for l in lines:
            l['words'] = [w for w in l['words'] if not (w['box'][0] < 1790 and w['box'][2] < 1800 and 2800 < w['box'][1] < 3700)]
            if l['words']: out.append(l)
        lines = out
    if path.endswith('p17.hocr'):      # p. 461: short last line of a paragraph, misread
        for l in lines:
            for w in l['words']:
                if 1410 < w['box'][1] < 1435 and w['box'][0] < 700:
                    w['text'] = {'PI.': 'Pl.', 'IE,': 'III,'}.get(w['text'], w['text'])
    if path.endswith('p23.hocr'):      # p. 467: "(Pl. I," read as one token
        for l in lines:
            for w in l['words']:
                if w['text'] == '(PI.I,': w['text'] = '(Pl.I,'
    if path.endswith('p24.hocr'):      # p. 468: legend of Fig. 9 and specks of the drawing, read together with the lines beside them; legend added by hand later
        out = []
        for l in lines:
            l['words'] = [w for w in l['words'] if not (w['box'][0] >= 2045 and 940 < w['box'][1] < 1420)]
            if l['words']: out.append(l)
        lines = out
    if path.endswith('p25.hocr'):      # p. 469: sub-heading "(Pl. I, et Pl. II, fig. 1-7.)" unreadable for Tesseract; added by hand later
        out = []
        for l in lines:
            l['words'] = [w for w in l['words'] if not (960 < w['box'][0] < 1480 and 1095 < w['box'][1] < 1155)]
            if l['words']: out.append(l)
        lines = out
    if path.endswith('p29.hocr'):      # p. 473: sub-heading "(Pl. III, fig. 5-8.)" misread
        for l in lines:
            for w in l['words']:
                if 800 < w['box'][1] < 860: w['text'] = {'(PL': '(Pl.', 'UE,': 'III,'}.get(w['text'], w['text'])
    return lines
batch.parse_hocr = parse_hocr
t0 = time.time(); batch.main(); print('seconds', round(time.time() - t0))
