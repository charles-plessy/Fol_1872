"""Link the paragraphs of the French Word document to the lines and words of the print (text layer + layout of the French re-typeset).
Output frmap.pkl: {'para': {index: [(pno, li, wi), ...]}, 'fn': {id: [...]}} and a summary per paragraph (pages, sizes, roles)."""
import sys, pickle, types, zipfile, collections
import xml.etree.ElementTree as ET
sys.path.insert(0, '/home/claude/repro'); sys.path.insert(0, '/home/claude/font')
import styles
real_dump = pickle.dump
styles.pickle = types.SimpleNamespace(dump=lambda *a, **k: None, load=pickle.load)        # do not rewrite the files of the French pipeline
out, Lw, D, match, ent = styles.run()
W = styles.W
# footnote ids of the tokens of kind 'fn', in the order of docx_stream()
z = zipfile.ZipFile(styles.DOCX); ids = []
for fn in ET.fromstring(z.read('word/footnotes.xml')).iter(W + 'footnote'):
    if int(fn.get(W + 'id')) > 0:
        for p in fn.iter(W + 'p'):
            for tk in styles.tokens_of(styles.para_chars(p)): ids.append(fn.get(W + 'id'))
fnt = [i for i, d in enumerate(D) if d['kind'] == 'fn']; assert len(fnt) == len(ids), (len(fnt), len(ids))
fid = dict(zip(fnt, ids))
M = dict(para=collections.defaultdict(list), fn=collections.defaultdict(list)); tok = {}
for ei, e in enumerate(ent):
    j = match.get(ei)
    if j is None: continue
    for li_ in e['idx']:
        w = Lw[li_]; key = (w['pno'], w['li'], w['wi']); tok[key] = j
        if D[j]['kind'] == 'fn': M['fn'][fid[j]].append(key)
        else: M['para'][D[j]['para']].append(key)
M = dict(para=dict(M['para']), fn=dict(M['fn']), tok=tok, dtext=[d['text'] for d in D], dpara=[(d['kind'], d['para'] if d['kind'] != 'fn' else fid[i]) for i, d in enumerate(D)])
real_dump(M, open('/home/claude/en/work/frmap.pkl', 'wb'))
print(len(M['para']), 'paragraphs and', len(M['fn']), 'footnotes linked;', sum(len(v) for v in M['para'].values()) + sum(len(v) for v in M['fn'].values()), 'words')
