"""Checks of the Word documents written by mkdocx.py: the clean file against the corrected text (text and formats of every paragraph),
the tracked file against the original (insertions removed) and against the clean file (deletions removed)."""
import json, zipfile, subprocess, sys
from lxml import etree
D = '/home/claude/en/work/'
subprocess.run([sys.executable, D + 'parse_docx.py', D + 'Fol_1872_EN.docx', D + 'out_clean.json'], check=True, capture_output=True)
fin = json.load(open(D + 'en_final.json')); out = json.load(open(D + 'out_clean.json'))
FL = ('i', 'b', 'sc', 'sup', 'sub', 'u')
def sig(p): return [(c, tuple(bool(r.get(k)) for k in FL)) if 'fn' not in r else ('FN', ()) for r in p['runs'] for c in (r['t'] if 'fn' not in r else ['x'])]
def txt(p): return ''.join(r['t'] for r in p['runs']).strip()
exp = [(k, p) for k, p in zip(fin['order'], fin['paras']) if not p.get('deleted') and k != 'E86']
got = out['paras']; notes_n = len(got) - len(exp); gi = 0; bad = 0
for k, p in exp:
    if k == 'E56': gi += notes_n
    g = got[gi]; gi += 1
    if sig(p) != sig(g): bad += 1; print('DIFF', k)
print('clean file: %d paragraphs = %d of the corrected text + %d of notes; paragraphs that differ from the corrected text: %d' % (len(got), len(exp), notes_n, bad))
F = dict(zip(fin['order'], fin['paras'])); ok = 0
for fid, ps in out['footnotes'].items():
    if fid == '1': continue                                        # a continuation notice of the file, no note
    src = fin['footnotes'][str(int(fid) - 1)]                      # ids 2-9 of the file are the notes 1-8 of the corrected text
    t = ' / '.join(txt(p) for p in ps if txt(p))
    e = ' / '.join(txt(p) for p in src if txt(p))
    if fid == '4': e += ' / ' + txt(F['E86'])
    ok += (t == e)
    if t != e: print('footnote', fid, 'differs')
print('footnotes equal to the corrected text: %d of %d' % (ok, len(out['footnotes']) - 1))
def stream(path, drop):
    z = zipfile.ZipFile(path); res = []
    for part in ('word/document.xml', 'word/footnotes.xml'):
        root = etree.fromstring(z.read(part)); s = []
        for el in root.iter():
            if etree.QName(el).localname in ('t', 'delText') and drop not in [etree.QName(a).localname for a in el.iterancestors()]: s.append(el.text or '')
        res.append(''.join(s))
    return res
orig = stream('/home/claude/en/src/Fol_1872_EN.docx', 'none'); clean = stream(D + 'Fol_1872_EN.docx', 'none')
t_rej = stream(D + 'Fol_1872_EN_tracked.docx', 'ins'); t_acc = stream(D + 'Fol_1872_EN_tracked.docx', 'del')
print('tracked file with the insertions removed equals the original:', t_rej == orig)
print('tracked file with the deletions removed equals the clean file:', t_acc == clean)
x = zipfile.ZipFile(D + 'Fol_1872_EN_tracked.docx').read('word/document.xml').decode() + zipfile.ZipFile(D + 'Fol_1872_EN_tracked.docx').read('word/footnotes.xml').decode()
print('tracked changes: %d insertions, %d deletions, %d changes of format' % (x.count('<w:ins '), x.count('<w:del '), x.count('<w:rPrChange ')))
