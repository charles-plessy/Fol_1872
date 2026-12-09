"""collect.py: the reference letters OCRed in the French version (text layer of Fol_1872_FR_OCR.pdf), with their boxes in TIFF pixels.
Figures: lines of role 'figletter' (batch2/layers_v3.json); box from the letter files where they exist (fig/letters.json,
batch2/letters_467.json, letters_491.json), otherwise from the line (x0..x1, base-asc+desc..base).
Plates: lines of role 'platelabel' (plates/layer_NN.json); box = the ink component the label was read from (plates/plNN_labels.json),
otherwise from the line. Labels made only of figures and a full stop (figure numbers) are left out. Result: labels.json."""
import json, re, numpy as np
T = {int(k): np.array(v) for k, v in json.load(open('/home/claude/letters/page_to_tif.json')).items()}
def tif(p, b):
    M = T[p]; c = np.array([[b[0], b[1]], [b[2], b[1]], [b[0], b[3]], [b[2], b[3]]], float) @ M[:, :2].T + M[:, 2]
    return [round(float(c[:, 0].min()), 1), round(float(c[:, 1].min()), 1), round(float(c[:, 0].max()), 1), round(float(c[:, 1].max()), 1)]
isnum = lambda s: re.fullmatch(r'[0-9.\s]+', s) is not None
exact = {}
for f in ('/home/claude/fig/letters.json',):
    for pg, v in json.load(open(f)).items():
        for lb in v: exact[lb['id']] = lb['box']
for f in ('/home/claude/batch2/letters_467.json', '/home/claude/batch2/letters_491.json'):
    for lb in json.load(open(f)): exact[lb['id']] = lb['box']
out = []
for P in json.load(open('/home/claude/batch2/layers_v3.json')):
    for l in P['lines']:
        if l.get('role') != 'figletter': continue
        w = l['words'][0]; t = ' '.join(x['text'] for x in l['words'])
        if isnum(t): continue
        b = exact.get(w['id']) or [w['x0'], l['base'] - l['asc'] + l['desc'], l['words'][-1]['x1'], l['base']]
        out.append(dict(kind='fig', fig=l['fig'], page=P['pno'], id=w['id'], text=t, box_page=b, box=tif(P['pno'], b), exact=w['id'] in exact))
for k in range(1, 12):
    L = json.load(open('/home/claude/plates/layer_%02d.json' % k)); C = {c['id']: c for c in json.load(open('/home/claude/plates/pl%02d_labels.json' % k))['labels']}
    for l in L['lines']:
        if l.get('role') != 'platelabel': continue
        w = l['words'][0]; t = ' '.join(x['text'] for x in l['words']); src = l.get('src') or ''
        if isnum(t): continue
        ids = [int(s) for s in re.findall(r'c(\d+)', src)]
        if ids:
            bs = [C[i]['box'] for i in ids]; b = [min(x[0] for x in bs), min(x[1] for x in bs), max(x[2] for x in bs), max(x[3] for x in bs)]
        else: b = [w['x0'], l['base'] - l['asc'], l['words'][-1]['x1'], l['base'] + l['desc']]
        out.append(dict(kind='plate', plate=k, page=L['pno'], id=l.get('num'), src=src, text=t, box_page=b, box=tif(L['pno'], b), exact=bool(ids)))
json.dump(out, open('/home/claude/letters/labels.json', 'w'), ensure_ascii=False, indent=0)
import collections
print(len(out), collections.Counter(o['kind'] for o in out), 'without component box', sum(not o['exact'] for o in out))
print(collections.Counter(o['text'] for o in out).most_common())
