"""Character formatting of the French text (text/fr/Fol_1872_FR.md; until 9 December 2026 the Word document Fol_1872_FR.docx)
(italic, small capitals, bold, superscript) carried over to the words of the text layer.
The two token sequences are matched in order; footnotes stand elsewhere in the Word document and are matched in a second round."""
import sys, re, json, zipfile, difflib, collections, unicodedata, pickle
import xml.etree.ElementTree as ET
MD = '/home/claude/fol_1872/text/fr/Fol_1872_FR.md'; LAYER = '/home/claude/fig/v3_b7.json'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def on(rpr, tag):
    if rpr is None: return False
    e = rpr.find(W + tag); return e is not None and e.get(W + 'val') not in ('0', 'false')
def para_chars(p):
    """Characters of a paragraph with their formatting flags (i, s, b, u = italic, small capitals, bold, superscript)."""
    out = []
    for r in p.iter(W + 'r'):
        rpr = r.find(W + 'rPr'); fl = ''.join(c for c, t in (('i', 'i'), ('s', 'smallCaps'), ('b', 'b')) if on(rpr, t))
        va = rpr.find(W + 'vertAlign') if rpr is not None else None
        if va is not None and va.get(W + 'val') == 'superscript': fl += 'u'
        for el in r:
            if el.tag == W + 't': out += [(c, fl) for c in (el.text or '')]
            elif el.tag in (W + 'tab', W + 'br', W + 'cr'): out.append((' ', ''))
            elif el.tag == W + 'noBreakHyphen': out.append(('‑', fl))
    return out
def tokens_of(chars):
    """Split at spaces, and at no-break spaces unless one side has no letter or figure (a mark set off by a thin space stays with its word)."""
    toks = []; cur = []
    for c, fl in chars:
        if c in ' \t\n\r':
            if cur: toks.append(cur); cur = []
        else: cur.append((c, fl))
    if cur: toks.append(cur)
    out = []
    for tk in toks:
        parts = [[]]
        for c, fl in tk:
            if c == '\xa0': parts.append([])
            else: parts[-1].append((c, fl))
        merged = []
        for p in parts:
            kp = key(''.join(c for c, f in p))
            if merged and (not kp or not key(''.join(c for c, f in merged[-1]))): merged[-1] = merged[-1] + [('\xa0', '')] + p
            else: merged.append(p)
        out += [m for m in merged if m]
    return out
def key(t):
    t = unicodedata.normalize('NFKD', t).lower(); return ''.join(c for c in t if c.isalnum())
def md_stream():
    """The same token stream as docx_stream, from the Markdown text: body paragraphs, then the footnotes."""
    sys.path.insert(0, '/home/claude/fol_1872/scripts/text'); import mdtext
    d = mdtext.read_md(MD); S = []
    def chars(p):
        out = []
        for r in p['runs']:
            if 'fn' in r: continue
            fl = ''.join(c for c, k in (('i', 'i'), ('s', 'sc'), ('b', 'b')) if r.get(k)) + ('u' if r.get('sup') else '')
            out += [(c, fl) for c in r['t']]
        return out
    for pi, p in enumerate(d['paras']):
        for tk in tokens_of(chars(p)): S.append(dict(text=''.join(c for c, f in tk), fl=[f for c, f in tk], para=pi, kind='body'))
    for n in sorted(d['footnotes'], key=int):
        for p in d['footnotes'][n]:
            for tk in tokens_of(chars(p)): S.append(dict(text=''.join(c for c, f in tk), fl=[f for c, f in tk], para=-1, kind='fn'))
    return S
def docx_stream():
    """Token stream of the Word document (used until 9 December 2026; DOCX must then be set)."""
    z = zipfile.ZipFile(DOCX); body = ET.fromstring(z.read('word/document.xml')).find(W + 'body'); S = []
    for pi, p in enumerate(body.iter(W + 'p')):
        for tk in tokens_of(para_chars(p)):
            # split at no-break spaces as the layer does for everything but trailing punctuation
            S.append(dict(text=''.join(c for c, f in tk), fl=[f for c, f in tk], para=pi, kind='body'))
    for fn in ET.fromstring(z.read('word/footnotes.xml')).iter(W + 'footnote'):
        if int(fn.get(W + 'id')) > 0:
            for p in fn.iter(W + 'p'):
                for tk in tokens_of(para_chars(p)): S.append(dict(text=''.join(c for c, f in tk), fl=[f for c, f in tk], para=-1, kind='fn'))
    return S
def layer_stream():
    L = json.load(open(LAYER)); out = []
    for P in L:
        for li, l in enumerate(P['lines']):
            if l.get('role') in ('figletter',): continue
            for wi, w in enumerate(l['words']): out.append(dict(pno=P['pno'], li=li, wi=wi, text=w['text'], W=w.get('W') or w['text'], role=l.get('role')))
    return out
def spread(flags_tok, tok_text, word_text, frac0, frac1):
    """Flags for the characters of a layer word that covers the part [frac0, frac1) of a docx token (by letters)."""
    n = len(word_text); m = len(flags_tok)
    if m == 0: return [''] * n
    if frac0 == 0 and frac1 == 1 and n == m: return list(flags_tok)
    # align by sequence matching of the characters
    a = tok_text; sm = difflib.SequenceMatcher(None, word_text, a, autojunk=False); out = [None] * n
    for i, j, k in sm.get_matching_blocks():
        for d in range(k): out[i + d] = flags_tok[j + d]
    # fill gaps with the nearest known flag
    last = None
    for i in range(n):
        if out[i] is None: out[i] = last
        else: last = out[i]
    nxt = None
    for i in range(n - 1, -1, -1):
        if out[i] is None: out[i] = nxt if nxt is not None else ''
        else: nxt = out[i]
    return out
def run():
    D = md_stream(); Lw = layer_stream(); print('text tokens', len(D), 'layer words', len(Lw))
    # layer words that are the halves of one hyphenated word carry the same W: one entry per W occurrence
    ent = []; i = 0
    while i < len(Lw):
        w = Lw[i]; nxt = Lw[i + 1] if i + 1 < len(Lw) else None
        last_in_line = nxt is None or (nxt['pno'], nxt['li']) != (w['pno'], w['li'])
        if nxt is not None and last_in_line and w['text'].endswith(('-', '\u2010')) and nxt['role'] == w['role']:
            if w['W'] == nxt['W'] and w['W'] != w['text']: ent.append(dict(W=w['W'], idx=[i, i + 1])); i += 2; continue
            if w['W'] == w['text'] and nxt['W'] == nxt['text']: ent.append(dict(W=w['text'][:-1] + nxt['text'], idx=[i, i + 1], alt=(w['text'], nxt['text']))); i += 2; continue
        ent.append(dict(W=w['W'], idx=[i])); i += 1
    A = [key(e['W']) or e['W'] for e in ent]
    # docx tokens: the layer splits at no-break spaces except before trailing marks; join the same way for the keys
    B = [key(d['text']) or d['text'] for d in D]
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False); match = {}
    for i, j, k in sm.get_matching_blocks():
        if k >= 4:
            for d in range(k): match[i + d] = j + d
    used = set(match.values()); print('matched in order (blocks of 4 or more)', len(match), 'of', len(A))
    def runs_of(un):
        runs = []; cur = []
        for i in un:
            if cur and i == cur[-1] + 1: cur.append(i)
            else:
                if cur: runs.append(cur)
                cur = [i]
        if cur: runs.append(cur)
        return runs
    # moved passages (footnotes, legends, text beside figures): long runs against all unused docx tokens
    for kmin in (6, 4):
        free = [j for j in range(len(B)) if j not in used]; Bf = [B[j] for j in free]
        for r in runs_of([i for i in range(len(A)) if i not in match]):
            if len(r) < kmin: continue
            sm2 = difflib.SequenceMatcher(None, [A[i] for i in r], Bf, autojunk=False)
            for i, j, k in sm2.get_matching_blocks():
                if k >= kmin and all(free[j + d] == free[j] + d for d in range(k)):
                    for d in range(k):
                        if free[j + d] not in used: match[r[i + d]] = free[j + d]; used.add(free[j + d])
    print('after moved passages', len(match))
    # short gaps: between two matched neighbours, against the docx tokens between their partners
    order = sorted(match)
    for r in runs_of([i for i in range(len(A)) if i not in match]):
        lo = match.get(r[0] - 1); hi = match.get(r[-1] + 1)
        if lo is None or hi is None or not (0 < hi - lo - 1 <= len(r) + 6): continue
        cand = [j for j in range(lo + 1, hi) if j not in used]; sm3 = difflib.SequenceMatcher(None, [A[i] for i in r], [B[j] for j in cand], autojunk=False)
        for i, j, k in sm3.get_matching_blocks():
            for d in range(k): match[r[i + d]] = cand[j + d]; used.add(cand[j + d])
        # one-to-one leftovers of equal count (spelling differences): pair them in order
        left = [i for i in r if i not in match]; candl = [j for j in cand if j not in used]
        if left and len(left) == len(candl):
            for i, j in zip(left, candl): match[i] = j; used.add(j)
    print('after short gaps', len(match), 'of', len(A))
    out = {}; cnt = collections.Counter()
    for ei, e in enumerate(ent):
        j = match.get(ei); n = len(e['idx'])
        for part, li_ in enumerate(e['idx']):
            w = Lw[li_]
            if j is None: fl = [''] * len(w['text']); cnt['unmatched words'] += 1
            else: fl = spread(D[j]['fl'], D[j]['text'], w['text'], part / n, (part + 1) / n)
            out[(w['pno'], w['li'], w['wi'])] = fl
            for f in set(''.join(fl)): cnt[f] += 1
    print(dict(cnt)); pickle.dump(out, open('/home/claude/repro/styles.pkl', 'wb')); return out, Lw, D, match, ent
if __name__ == '__main__':
    out, Lw, D, match, ent = run()
    un = [Lw[e['idx'][0]] for i, e in enumerate(ent) if i not in match]; print('unmatched by role', collections.Counter(w['role'] for w in un)); print('examples', [(w['pno'], w['text']) for w in un[:40]])
    it = [(w['pno'], w['text'], ''.join(f or '-' for f in out[(w['pno'], w['li'], w['wi'])])) for w in Lw if any('i' in f for f in out[(w['pno'], w['li'], w['wi'])])]; print('italic words', len(it), it[:30])
