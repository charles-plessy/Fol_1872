"""List of the differences between the original English document and the corrected one, paragraph by paragraph (plain text)."""
import json, re, sys, difflib
sys.path.insert(0, '/home/claude/en/work')
from diffs import load, txt, changes
import roles
A, B, FA, FB, order = load()
pairs = json.load(open('/home/claude/en/work/pairs.json')); FR_OF = {}
for ep, fp in pairs:
    for e in ep: FR_OF['E%d' % e] = fp
FR_OF['E126b'] = FR_OF.get('E126', [])
NB = ' '
def page_of(key):
    if key.startswith('fn'): ks = roles.M['fn'].get(key[2:], [])
    else: ks = [k for f in FR_OF.get(key, []) for k in roles.M['para'].get(f, [])]
    pg = roles.info(ks)['pages'] if ks else []
    return ('p. %d' % pg[0] if len(pg) == 1 else 'pp. %d–%d' % (pg[0], pg[-1])) if pg else ''
def vis(s): return s.replace(NB, '⍽').replace('\t', '→|')
def flags(p):
    out = []
    for r in p['runs']:
        if 'fn' in r: continue
        fl = ''.join(n for k, n in (('i', 'italic '), ('b', 'bold '), ('sc', 'small capitals '), ('sup', 'superscript '), ('sub', 'subscript '), ('u', 'underlined ')) if r.get(k)).strip() or 'plain'
        out += [(c, fl) for c in r['t']]
    return out
def format_changes(pa, pb):
    """[(text, old format, new format)] for words whose text is unchanged, or changed in letter case only (HANCOCK -> Hancock)."""
    fa, fb = flags(pa), flags(pb); a = ''.join(c for c, _ in fa); b = ''.join(c for c, _ in fb); out = []
    tok = lambda t: [(m.start(), m.end()) for m in re.finditer(r"[^\W_]+(?:[’'][^\W_]+)*|[ \u00a0]+|.", t, re.S)]
    ta, tb = tok(a), tok(b)
    sm = difflib.SequenceMatcher(None, [a[x:y].lower() for x, y in ta], [b[x:y].lower() for x, y in tb], autojunk=False)
    for tag, t1, t2, u1, u2 in sm.get_opcodes():
        if tag != 'equal': continue
        k = 0; n = t2 - t1
        while k < n:
            (x0, y0), (x1, y1) = ta[t1 + k], tb[u1 + k]
            f0 = fa[x0][1]; f1 = fb[x1][1]
            if f0 != f1 and a[x0:y0].strip():
                m = k                                                          # join the following words with the same change
                while m + 1 < n and ((fa[ta[t1 + m + 1][0]][1], fb[tb[u1 + m + 1][0]][1]) == (f0, f1) or not a[ta[t1 + m + 1][0]:ta[t1 + m + 1][1]].strip()): m += 1
                while m > k and not a[ta[t1 + m][0]:ta[t1 + m][1]].strip(): m -= 1
                told = a[x0:ta[t1 + m][1]]; tnew = b[x1:tb[u1 + m][1]]
                out.append((told if told == tnew else told + ' → ' + tnew, f0, f1)); k = m + 1
            else: k += 1
    return out
L = []; nch = 0; npar = 0; fmts = []
def entry(key, head, old, new, pa=None, pb=None):
    global nch, npar
    ch = changes(old.strip(), new.strip())
    fc = format_changes(pa, pb) if pa is not None and pb is not None else []
    if not ch and not fc: return
    if ch:
        npar += 1; pg = page_of(key); first = vis(old.strip())[:70]
        L.append(''); L.append('[%s] %s%s' % (pg or '—', first, '…' if len(old.strip()) > 70 else ''))
        for o, n, l, r in ch:
            nch += 1; L.append('    %s  →  %s' % (vis(o) if o.strip() or o else '∅', vis(n) if n.strip() or n else '∅'))
            L.append('        …%s[ ]%s…' % (vis(l)[-45:], vis(r)[:45]))
    for t, f0, f1 in fc: fmts.append((page_of(key), vis(t), f0, f1))
for k in order:
    i = int(re.sub(r'\D', '', k))
    if i < 58: continue
    pb = B[k]; pa = A.get(k)
    old = txt(pa) if pa else ''; new = txt(pb)
    if not old.strip() and not new.strip(): continue
    if pb.get('deleted'):
        L.append(''); L.append('[%s] %s…' % (page_of('E%d' % (i - 2)) or '—', vis(old.strip())[:70])); L.append('    paragraph removed: it repeats the paragraph that stands two paragraphs before it'); npar += 1; continue
    if k == 'E126':
        entry(k, '', old, new + ' ' + txt(B['E126b']), pa, None); L.append('    the paragraph is divided in two before “Among the Appendicularians already described”, as in the original'); continue
    if k == 'E126b': continue
    if k == 'E86':
        entry(k, '', old, new, pa, pb); L.append('    the paragraph is moved into the footnote on the cloaca of the Ascidians, of which it is the second paragraph (pp. 449–450 of the original)'); continue
    entry(k, '', old, new, pa, pb)
L.append(''); L.append('FOOTNOTES')
for fid in sorted(FB, key=int):
    o = ' '.join(txt(p).strip() for p in FA.get(fid, [])).strip(); n = ' '.join(txt(p).strip() for p in FB[fid]).strip()
    if fid == '1':
        L.append(''); L.append('[p. 446] new footnote, called after “or simple epidermis”; it was missing in the document and is translated from the French document:'); L.append('    ' + n); continue
    entry('fn' + fid, '', o, n, FA[fid][0], FB[fid][0])
head = ['Fol_1872_EN.docx: corrections of December 2026',
        '',
        '%d changes of text in 222 of the 387 paragraphs of the translated text and in 5 of the 7 footnotes, 1 footnote added; %d changes of format.' % (nch, len(fmts)),
        'The file Fol_1872_EN_tracked.docx shows the same changes as tracked changes.',
        '',
        'For each paragraph: the page of the original (the French print) in brackets and the first words of the paragraph as it stood;',
        'then, for each change, a line “old → new” and a line of context, in which [ ] marks the place of the change in the old text.',
        '∅ = nothing (text added or removed); ⍽ = no‐break space. Neighbouring changes are shown together.',
        'Global rules (British spelling, hyphens, “figs.”, small capitals of author names) are listed in the notes at the head of the Word document; their occurrences are included here.']
tail = ['', 'CHANGES OF FORMAT (same words)', '']
for pg, t, f0, f1 in fmts: tail.append('[%s] %s: %s → %s' % (pg or '—', t, f0, f1))
open('/home/claude/en/work/Fol_1872_EN_differences.txt', 'w').write('\n'.join(head + L + tail) + '\n')
print(nch, 'changes in', npar, 'paragraphs;', len(fmts), 'format changes;', len(head + L + tail), 'lines')
