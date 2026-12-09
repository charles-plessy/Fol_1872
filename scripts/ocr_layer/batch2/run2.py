import sys, time
sys.path.insert(0, '/home/claude/batch')
import batch
batch.WD = '/home/claude/batch2'
batch.PAGES = list(range(2, 22))                      # printed pp. 446-465
batch.SIGNATURE.update({17: ['Tome', 'XXI,', '2me', 'Partie.', '59']})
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
    return lines
batch.parse_hocr = parse_hocr
t0 = time.time(); batch.main(); print('seconds', round(time.time() - t0))
