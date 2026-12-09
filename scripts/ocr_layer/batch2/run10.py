import sys, time
sys.path.insert(0, '/home/claude/batch')
import batch, re
sys.path.insert(0, '/home/claude/fig'); import table
import json
CUR = [0]; TAB = {50, 51, 52, 53}; CROPS = json.load(open('/home/claude/batch2/psm6/crops.json'))
batch.WD = '/home/claude/batch2'
batch.PAGES = list(range(2, 56))                      # printed pp. 446-499
batch.SIGNATURE.update({17: ['Tome', 'XXI,', '2me', 'Partie.', '59'], 25: ['Tome', 'XXI,', '2me', 'Partie.', '60'], 33: ['Tome', 'XXI,', '2me', 'Partie.', '61'], 41: ['Tome', 'XXI,', '2me', 'Partie.', '62'], 49: ['Tome', 'XXI,', '2me', 'Partie.', '63']})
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
    if path.endswith('p35.hocr'):      # p. 479: "mars 70." read with a hyphen
        for l in lines:
            for w in l['words']:
                if w['text'] == '70-' and 2550 < w['box'][1] < 2580: w['text'] = '70.'
    if path.endswith('p36.hocr'):      # p. 480: "(Pl." after a measurement
        for l in lines:
            for w in l['words']:
                if w['text'] == '(PI.' and 1500 < w['box'][1] < 1550: w['text'] = '(Pl.'
    if path.endswith('p37.hocr'):      # p. 481: short last line of a paragraph, misread
        for l in lines:
            for w in l['words']:
                if 950 < w['box'][1] < 1010 and w['box'][0] < 800: w['text'] = {'(PI.': '(Pl.', 'VII,': 'VIII,'}.get(w['text'], w['text'])
    if path.endswith('p47.hocr'):      # p. 491: Fig. 10 (number, letters, legend read by Tesseract as noise); added by hand later
        out = []
        for l in lines:
            l['words'] = [w for w in l['words'] if not (w['box'][2] < 2170 and 1230 < w['box'][1] < 3250)]
            if l['words']: out.append(l)
        lines = out
    if path.endswith('p48.hocr'):      # p. 492: synoptic key in three columns; added by hand later
        out = []
        for l in lines:
            l['words'] = [w for w in l['words'] if not (1425 < w['box'][1] < 2120)]
            if l['words']: out.append(l)
        lines = out
    m = re.search(r'p(\d\d)\.hocr$', path); CUR[0] = int(m.group(1)) if m else 0
    if CUR[0] in TAB:                  # pp. 494-497: references and plate explanations printed in columns: OCR of the text area in single-block mode, one line per printed row
        bx = CROPS[str(CUR[0])]; lines = _orig(f'/home/claude/batch2/psm6/c{CUR[0]}.hocr')
        for l in lines:
            l['bbox'] = [l['bbox'][0] + bx[0], l['bbox'][1] + bx[1], l['bbox'][2] + bx[0], l['bbox'][3] + bx[1]]
            for w in l['words']: w['box'] = [w['box'][0] + bx[0], w['box'][1] + bx[1], w['box'][2] + bx[0], w['box'][3] + bx[1]]
            l['words'] = [w for w in l['words'] if not re.fullmatch(r"[-_|.,;:'‘’`~!«»°]+", w['text'])]      # specks read as punctuation
        if CUR[0] == 52:               # p. 496: heading misread
            for l in lines:
                for w in l['words']:
                    if 1395 < w['box'][1] < 1410: w['text'] = {'PLancHEe': 'PLANCHE', 'VIL': 'VII.'}.get(w['text'], w['text'])
        lines = table.rows([l for l in lines if l['words']], 1)
    if CUR[0] == 54:                   # p. 498: the list of letters (rows with dot leaders) is built later from the ink; here only the running head and the sentence above the list
        lines = [l for l in lines if l['bbox'][1] < 1560]
    if CUR[0] == 55:                   # p. 499: only the running head
        lines = [l for l in lines if l['bbox'][1] < 590]
    return lines
batch.parse_hocr = parse_hocr
_ps = batch.presplit
def presplit(lines, sc):               # no cut at wide gaps on the tabular pages
    if CUR[0] not in TAB: return _ps(lines, sc)
    for k, l in enumerate(lines): l['xr'], l['yr'], l['li'] = l['bbox'][0], l['bbox'][3] + l['off'], k
    return lines
batch.presplit = presplit
_bs = batch.build_stream
def build_stream():                    # error of the Word document (p. 482): "dé‐ ployer" is one word
    S, SUBS = _bs()
    ks = [k for k in range(len(SUBS) - 1) if SUBS[k]['text'] == 'dé\u2010' and SUBS[k + 1]['text'] == 'ployer']
    assert len(ks) == 1, ks
    SUBS[ks[0]].update(text='déployer', orig='déployer', norm=batch.norm('déployer')); del SUBS[ks[0] + 1]
    return S, SUBS
batch.build_stream = build_stream
t0 = time.time(); batch.main(); print('seconds', round(time.time() - t0))
