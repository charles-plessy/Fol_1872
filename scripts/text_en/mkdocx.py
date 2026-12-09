"""Write the corrected English Word document from the user's file and the corrected text (en_final.json).
Two outputs: a clean file, and a file in which every change is a tracked change (insertions, deletions, changes of format).
The runs of unchanged text keep their own properties (style, language); new text takes the properties of the text it replaces or follows."""
import json, re, copy, difflib, zipfile, os, sys, shutil
from lxml import etree
D = '/home/claude/en/'
WNS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; XML = 'http://www.w3.org/XML/1998/namespace'
def W(t): return '{%s}%s' % (WNS, t)
AUTHOR = 'Claude'; DATE = '2026-12-02T00:00:00Z'
RPR_ORDER = ['rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline', 'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish',
             'webHidden', 'color', 'spacing', 'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em', 'lang',
             'eastAsianLayout', 'specVanish', 'oMath']
FLAGS = ('i', 'b', 'sc', 'sup', 'sub', 'u')
class Ids:
    n = 9000
    @classmethod
    def next(cls): cls.n += 1; return str(cls.n)
def rpr_flags(rpr):
    """(i, b, sc, sup, sub, u) of a run-properties element."""
    def on(tag):
        if rpr is None: return False
        e = rpr.find(W(tag)); return e is not None and e.get(W('val')) not in ('0', 'false', 'none')
    va = rpr.find(W('vertAlign')) if rpr is not None else None; v = va.get(W('val')) if va is not None else None
    return (on('i'), on('b'), on('smallCaps'), v == 'superscript', v == 'subscript', on('u'))
def rpr_set(rpr, flags):
    """A copy of run properties with the six formats set as given."""
    new = etree.Element(W('rPr')); kids = {} if rpr is None else {etree.QName(c).localname: copy.deepcopy(c) for c in rpr}
    for t in ('i', 'iCs', 'b', 'bCs', 'smallCaps', 'vertAlign', 'u', 'rPrChange'): kids.pop(t, None)
    i, b, sc, sup, sub, u = flags
    if not sc: kids.pop('kern', None) if (rpr is not None and rpr.find(W('smallCaps')) is not None) else None
    if i: kids['i'] = etree.Element(W('i')); kids['iCs'] = etree.Element(W('iCs'))
    if b: kids['b'] = etree.Element(W('b')); kids['bCs'] = etree.Element(W('bCs'))
    if sc:
        kids['smallCaps'] = etree.Element(W('smallCaps'))
        if 'kern' not in kids: k = etree.Element(W('kern')); k.set(W('val'), '28'); kids['kern'] = k           # as the other small capitals of the document
    if sup or sub: v = etree.Element(W('vertAlign')); v.set(W('val'), 'superscript' if sup else 'subscript'); kids['vertAlign'] = v
    if u: e = etree.Element(W('u')); e.set(W('val'), 'single'); kids['u'] = e
    for t in RPR_ORDER:
        if t in kids: new.append(kids[t])
    return new
def ser(e): return b'' if e is None else etree.tostring(e)
def para_items(p):
    """Characters of a paragraph in order: (char, rPr element or None, footnote run or None)."""
    out = []
    for r in p.iter(W('r')):
        rpr = r.find(W('rPr'))
        for ch in r:
            t = etree.QName(ch).localname
            if t == 't': out += [(c, rpr, None) for c in (ch.text or '')]
            elif t == 'tab': out.append(('\t', rpr, None))
            elif t == 'br': out.append(('\n', rpr, None))
            elif t == 'noBreakHyphen': out.append(('‑', rpr, None))
            elif t == 'softHyphen': out.append(('­', rpr, None))
            elif t == 'footnoteReference': out.append((chr(0xE000 + int(ch.get(W('id')))), rpr, r))
    return out
def final_items(par, fnmap):
    """Characters of a corrected paragraph: (char, flags, footnote id or None)."""
    out = []
    for r in par['runs']:
        fl = tuple(bool(r.get(k)) for k in FLAGS)
        if 'fn' in r: fid = fnmap.get(r['fn'], r['fn']); out.append((chr(0xE000 + int(fid)), fl, fid))
        else: out += [(c, fl, None) for c in r['t']]
    return out
def make_run(text, rpr, kind, old_rpr=None):
    """kind: 'eq' plain, 'ins', 'del', 'fmt' (format changed: old_rpr given)."""
    r = etree.Element(W('r'))
    if rpr is not None and (len(rpr) or kind == 'fmt'):
        rp = copy.deepcopy(rpr)
        if kind == 'fmt' and TRACK:
            ch = etree.SubElement(rp, W('rPrChange')); ch.set(W('id'), Ids.next()); ch.set(W('author'), AUTHOR); ch.set(W('date'), DATE)
            o = etree.SubElement(ch, W('rPr'))
            if old_rpr is not None:
                for c in old_rpr:
                    if etree.QName(c).localname != 'rPrChange': o.append(copy.deepcopy(c))
        r.append(rp)
    parts = re.split(r'(\t|\n)', text)
    for part in parts:
        if part == '\t': etree.SubElement(r, W('tab'))
        elif part == '\n': etree.SubElement(r, W('br'))
        elif part:
            t = etree.SubElement(r, W('delText' if kind == 'del' else 't')); t.text = part; t.set('{%s}space' % XML, 'preserve')
    return r
def wrap(kind, runs):
    if kind in ('eq', 'fmt') or not TRACK: return runs
    e = etree.Element(W('ins' if kind == 'ins' else 'del')); e.set(W('id'), Ids.next()); e.set(W('author'), AUTHOR); e.set(W('date'), DATE)
    for r in runs: e.append(r)
    return [e]
def fn_run(fid, base_rpr):
    r = etree.Element(W('r')); rp = etree.SubElement(r, W('rPr')); s = etree.SubElement(rp, W('rStyle')); s.set(W('val'), 'FootnoteReference')
    if base_rpr is not None and base_rpr.find(W('lang')) is not None: rp.append(copy.deepcopy(base_rpr.find(W('lang'))))
    f = etree.SubElement(r, W('footnoteReference')); f.set(W('id'), str(fid)); return r
def tokens(t):
    """Words, runs of spaces, and single other characters, as (start, end)."""
    return [(m.start(), m.end()) for m in re.finditer(r"[^\W_]+(?:[’'][^\W_]+)*|[ \u00a0]+|.", t, re.S)]
def pieces(orig, final):
    """Aligned pieces [(kind, text, rPr, old rPr, footnote run or id)] for the corrected paragraph; kinds: eq, fmt, ins, del.
    The comparison is made on whole words, so that a replaced word appears as one deletion and one insertion."""
    a = ''.join(c for c, _, _ in orig); b = ''.join(c for c, _, _ in final)
    ta = tokens(a); tb = tokens(b)
    sm = difflib.SequenceMatcher(None, [a[x:y] for x, y in ta], [b[x:y] for x, y in tb], autojunk=False); out = []
    def base_for(i1, i2):
        if i1 < i2: return orig[i1][1]
        if i1 > 0: return orig[i1 - 1][1]
        return orig[0][1] if orig else None
    for tag, t1, t2, u1, u2 in sm.get_opcodes():
        i1 = ta[t1][0] if t1 < len(ta) else len(a); i2 = ta[t2 - 1][1] if t2 > t1 else i1
        j1 = tb[u1][0] if u1 < len(tb) else len(b); j2 = tb[u2 - 1][1] if u2 > u1 else j1
        if tag == 'equal':
            for d in range(i2 - i1):
                c, rpr, fr = orig[i1 + d]; fl = final[j1 + d][1]
                if fr is not None: out.append(('eq', c, rpr, None, fr)); continue
                if rpr_flags(rpr) == fl: out.append(('eq', c, rpr, None, None))
                else: out.append(('fmt', c, rpr_set(rpr, fl), rpr, None))
            continue
        if tag in ('delete', 'replace'):
            for d in range(i1, i2): c, rpr, fr = orig[d]; out.append(('del', c, rpr, None, fr))
        if tag in ('insert', 'replace'):
            base = base_for(i1, i2)
            for d in range(j1, j2):
                c, fl, fid = final[d]
                if fid is not None: out.append(('ins', c, base, None, int(fid)))
                else: out.append(('ins', c, rpr_set(base, fl), None, None))
    return out
def build_runs(pcs):
    """Group pieces into runs (and tracked-change wrappers)."""
    out = []; i = 0
    while i < len(pcs):
        kind, c, rpr, old, fr = pcs[i]
        if kind == 'del' and not TRACK: i += 1; continue
        if fr is not None:
            if kind == 'eq': out.append(copy.deepcopy(fr))
            elif kind == 'del': out += wrap('del', [copy.deepcopy(fr)])
            else: out += wrap('ins', [fn_run(fr, rpr)])
            i += 1; continue
        j = i; key = (kind, ser(rpr), ser(old))
        while j < len(pcs) and pcs[j][4] is None and (pcs[j][0], ser(pcs[j][2]), ser(pcs[j][3])) == key: j += 1
        text = ''.join(p[1] for p in pcs[i:j])
        k2 = 'eq' if (kind == 'fmt' and not TRACK) else kind
        out += wrap(kind, [make_run(text, rpr, k2, old)])
        i = j
    return out
def set_runs(p, runs):
    for ch in list(p):
        if etree.QName(ch).localname != 'pPr': p.remove(ch)
    for r in runs: p.append(r)
def mark_para(p, kind):
    """Track the paragraph mark as inserted or deleted."""
    if not TRACK: return
    ppr = p.find(W('pPr'))
    if ppr is None: ppr = etree.Element(W('pPr')); p.insert(0, ppr)
    rp = ppr.find(W('rPr'))
    if rp is None: rp = etree.SubElement(ppr, W('rPr'))
    e = etree.Element(W(kind)); e.set(W('id'), Ids.next()); e.set(W('author'), AUTHOR); e.set(W('date'), DATE); rp.insert(0, e)
def new_para(model, text_runs, inserted=True):
    """A new paragraph with the paragraph properties of a model paragraph; text_runs = [(text, flags)]."""
    p = etree.Element(W('p')); mp = model.find(W('pPr'))
    if mp is not None: p.append(copy.deepcopy(mp))
    base = None
    for r in model.iter(W('r')):
        base = r.find(W('rPr')); break
    if base is None and mp is not None: base = mp.find(W('rPr'))
    runs = [make_run(t, rpr_set(base, fl), 'ins' if inserted else 'eq') for t, fl in text_runs if t]
    for r in (wrap('ins', runs) if inserted else runs): p.append(r)
    if inserted: mark_para(p, 'ins')
    return p
def process(track, out_path, notes):
    global TRACK
    TRACK = track; Ids.n = 9000
    src = D + 'unp/'; tmp = D + 'work/docx_tmp_' + ('t' if track else 'c') + '/'
    shutil.rmtree(tmp, ignore_errors=True); shutil.copytree(src, tmp); shutil.rmtree(tmp + '[trash]', ignore_errors=True)   # a leftover file that no part refers to
    fin = json.load(open(D + 'work/en_final.json')); F = dict(zip(fin['order'], fin['paras']))
    doc = etree.parse(tmp + 'word/document.xml'); body = doc.getroot().find(W('body')); paras = [p for p in body if etree.QName(p).localname == 'p']
    fnt = etree.parse(tmp + 'word/footnotes.xml'); froot = fnt.getroot()
    NEWFN = '9'; fnmap = {'1': NEWFN}                                     # the footnote of "epidermis" is new; id 1 of the file is a continuation notice
    stats = dict(changed=0)
    # ---- body
    for i, p in enumerate(paras):
        key = 'E%d' % i
        if key not in F: continue
        f = F[key]; orig = para_items(p)
        if i < 58 and key != 'E55': continue                             # the preface is not touched, except the note on ectothélium (December 2026)
        if f.get('deleted') or key == 'E86':
            if TRACK:
                set_runs(p, build_runs([('del', c, rpr, None, fr) for c, rpr, fr in orig])); mark_para(p, 'del')
            else: body.remove(p)
            stats['changed'] += 1; continue
        final = final_items(f, fnmap)
        if key + 'b' in F:                                               # a paragraph divided in two
            f2 = final_items(F[key + 'b'], fnmap); pcs = pieces(orig, final + f2)
            n1 = 0; cut = len(pcs)
            for k, pc in enumerate(pcs):                                 # position in the pieces where the text of the first paragraph ends
                if n1 == len(final): cut = k; break
                if pc[0] != 'del': n1 += 1
            p2 = copy.deepcopy(p); set_runs(p, build_runs(pcs[:cut])); set_runs(p2, build_runs(pcs[cut:])); p.addnext(p2); mark_para(p, 'ins')
            stats['changed'] += 1; continue
        if ''.join(c for c, _, _ in orig) == ''.join(c for c, _, _ in final) and all(rpr_flags(o[1]) == fl[1] for o, fl in zip(orig, final) if o[2] is None): continue
        set_runs(p, build_runs(pieces(orig, final))); stats['changed'] += 1
    # ---- notes on the corrections, after the user's notes (before the two empty paragraphs that precede the text)
    anchor = paras[55]; model_head = paras[41]; model_item = paras[43]; model_blank = paras[42]
    cur = anchor
    for kind, text in notes:
        if kind == 'blank': q = new_para(model_blank, [], inserted=TRACK)
        elif kind == 'head': q = new_para(model_head, [(text, (False,) * 6)], inserted=TRACK)
        else: q = new_para(model_item, text if isinstance(text, list) else [(text, (False,) * 6)], inserted=TRACK)
        cur.addnext(q); cur = q
    # ---- footnotes
    for fn in froot:
        fid = fn.get(W('id'))
        if fn.get(W('type')) is not None or fid not in fin['footnotes']: continue
        fps = [p for p in fn if etree.QName(p).localname == 'p']; fpar = fin['footnotes'][fid]
        for k, p in enumerate(fps):
            if k >= len(fpar): break
            orig = para_items(p); final = final_items(fpar[k], fnmap)
            if fid == '3' and k == 1:                                    # second paragraph of footnote 3: the paragraph that stood in the body (E86)
                final = final_items(F['E86'], fnmap)
            if ''.join(c for c, _, _ in orig) == ''.join(c for c, _, _ in final) and all(rpr_flags(o[1]) == fl[1] for o, fl in zip(orig, final)): continue
            ref = [r for r in p.iter(W('r')) if r.find(W('footnoteRef')) is not None]
            base = None
            if not orig:                                                 # empty paragraph: properties of the first paragraph of the note
                for r in fps[0].iter(W('r')):
                    if r.find(W('t')) is not None: base = r.find(W('rPr')); break
                pcs = [('ins', c, rpr_set(base, fl), None, None) for c, fl, _ in final]
            else: pcs = pieces(orig, final)
            set_runs(p, [copy.deepcopy(r) for r in ref] + build_runs(pcs)); stats['changed'] += 1
    # new footnote (the note on the word "epidermis", p. 446 of the print)
    model = [fn for fn in froot if fn.get(W('id')) == '2'][0]; nf = copy.deepcopy(model); nf.set(W('id'), NEWFN)
    p = [x for x in nf if etree.QName(x).localname == 'p'][0]
    for extra in [x for x in nf if etree.QName(x).localname == 'p'][1:]: nf.remove(extra)
    ref = [copy.deepcopy(r) for r in p.iter(W('r')) if r.find(W('footnoteRef')) is not None]; base = None
    for r in p.iter(W('r')):
        if r.find(W('t')) is not None: base = r.find(W('rPr'))
    final = final_items(fin['footnotes']['1'][0], fnmap)
    set_runs(p, ref + build_runs([('ins', c, rpr_set(base, fl), None, None) for c, fl, _ in final]))
    for a in list(p.attrib):
        if 'paraId' in a or 'textId' in a: del p.attrib[a]
    model.addprevious(nf)                                            # in the order of the calls: LibreOffice pairs notes and calls by position, not by id
    # the notes are numbered again in the order of their calls (ids 2 to 9): LibreOffice pairs calls and notes by the order of the ids
    remap = {NEWFN: '2'}; remap.update({str(k): str(k + 1) for k in range(2, 9)})
    for e in doc.getroot().iter(W('footnoteReference')): e.set(W('id'), remap[e.get(W('id'))])
    for e in froot:
        if e.get(W('type')) is None: e.set(W('id'), remap[e.get(W('id'))])
    # paragraph ids must stay unique: copies made above get no id
    seen = set()
    for root in (doc.getroot(), froot):
        for p in root.iter(W('p')):
            for a in list(p.attrib):
                if a.endswith('}paraId'):
                    if p.get(a) in seen:
                        del p.attrib[a]
                        for a2 in list(p.attrib):
                            if a2.endswith('}textId'): del p.attrib[a2]
                    else: seen.add(p.get(a))
    doc.write(tmp + 'word/document.xml', xml_declaration=True, encoding='UTF-8', standalone=True)
    fnt.write(tmp + 'word/footnotes.xml', xml_declaration=True, encoding='UTF-8', standalone=True)
    if os.path.exists(out_path): os.remove(out_path)
    z = zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED)
    names = []
    for dp, dn, fn_ in os.walk(tmp):
        for f in fn_: names.append(os.path.relpath(os.path.join(dp, f), tmp))
    names.sort(key=lambda n: (n != '[Content_Types].xml', n))
    for n in names: z.write(tmp + n, n)
    z.close(); return stats
if __name__ == '__main__':
    exec(open(D + 'work/notes_en.py').read())
    for track, name in ((False, 'Fol_1872_EN.docx'), (True, 'Fol_1872_EN_tracked.docx')):
        st = process(track, D + 'work/' + name, NOTES); print(name, st)
