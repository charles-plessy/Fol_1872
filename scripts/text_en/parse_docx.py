"""Parse a .docx into paragraphs of styled runs: python3 parse_docx.py file.docx out.json"""
import sys, json, zipfile, re
from xml.etree import ElementTree as ET
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def on(rpr, tag):
    if rpr is None: return False
    e = rpr.find(W + tag)
    return e is not None and e.get(W + 'val') not in ('0', 'false', 'none')
def runs_of(p):
    out = []
    for r in p.iter(W + 'r'):
        rpr = r.find(W + 'rPr'); va = rpr.find(W + 'vertAlign') if rpr is not None else None
        fl = dict(i=on(rpr, 'i'), b=on(rpr, 'b'), sc=on(rpr, 'smallCaps'), sup=(va is not None and va.get(W + 'val') == 'superscript'), sub=(va is not None and va.get(W + 'val') == 'subscript'), u=on(rpr, 'u'))
        for ch in r:
            if ch.tag == W + 't': out.append(dict(t=ch.text or '', **fl))
            elif ch.tag == W + 'tab': out.append(dict(t='\t', **fl))
            elif ch.tag == W + 'br': out.append(dict(t='\n', **fl))
            elif ch.tag == W + 'noBreakHyphen': out.append(dict(t='‑', **fl))
            elif ch.tag == W + 'softHyphen': out.append(dict(t='­', **fl))
            elif ch.tag == W + 'footnoteReference': out.append(dict(t='', fn=ch.get(W + 'id'), **fl))
    # merge neighbours with equal flags
    m = []
    for r in out:
        if m and 'fn' not in r and 'fn' not in m[-1] and all(m[-1][k] == r[k] for k in ('i', 'b', 'sc', 'sup', 'sub', 'u')): m[-1]['t'] += r['t']
        else: m.append(dict(r))
    return m
def paras(root):
    out = []
    for p in root.iter(W + 'p'):
        ppr = p.find(W + 'pPr'); st = None; jc = None; ind = None
        if ppr is not None:
            e = ppr.find(W + 'pStyle'); st = e.get(W + 'val') if e is not None else None
            e = ppr.find(W + 'jc'); jc = e.get(W + 'val') if e is not None else None
            e = ppr.find(W + 'ind'); ind = {k.replace(W, ''): v for k, v in e.attrib.items()} if e is not None else None
        out.append(dict(style=st, jc=jc, ind=ind, runs=runs_of(p)))
    return out
def parse(path):
    z = zipfile.ZipFile(path); doc = ET.fromstring(z.read('word/document.xml')); res = dict(paras=paras(doc.find(W + 'body')), footnotes={})
    if 'word/footnotes.xml' in z.namelist():
        for f in ET.fromstring(z.read('word/footnotes.xml')).iter(W + 'footnote'):
            if f.get(W + 'type') in ('separator', 'continuationSeparator'): continue
            res['footnotes'][f.get(W + 'id')] = paras(f)
    return res
if __name__ == '__main__':
    r = parse(sys.argv[1]); json.dump(r, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
    print(len(r['paras']), 'paragraphs,', len(r['footnotes']), 'footnotes')
