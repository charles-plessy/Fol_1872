"""Word-level differences between the original English document (en.json) and the corrected one (en_final.json)."""
import json, re, difflib, collections
D = '/home/claude/en/work/'
NB = ' '
def txt(p): return ''.join(r['t'] for r in p['runs'])
def load():
    a = json.load(open(D + 'en.json')); b = json.load(open(D + 'en_final.json'))
    A = {'E%d' % i: p for i, p in enumerate(a['paras'])}; B = dict(zip(b['order'], b['paras']))
    FA = {k: v for k, v in a['footnotes'].items()}; FB = {k: v for k, v in b['footnotes'].items()}
    return A, B, FA, FB, b['order']
def toks(t): return re.findall(r'\s+|[^\s]+', t)
def changes(old, new):
    """[(old phrase, new phrase, left context, right context)] at word level; neighbouring changes separated by one word are merged."""
    a = [w for w in toks(old)]; b = [w for w in toks(new)]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False); ops = [o for o in sm.get_opcodes()]
    # merge changes separated by a short equal stretch (whitespace + at most one word)
    merged = []
    for tag, i1, i2, j1, j2 in ops:
        if tag == 'equal':
            eqw = [w for w in a[i1:i2] if not w.isspace()]
            if merged and merged[-1][0] != 'equal' and len(eqw) <= 1 and (i2 < len(a)): merged.append(['hold', i1, i2, j1, j2])
            else: merged.append(['equal', i1, i2, j1, j2])
        else:
            if merged and merged[-1][0] == 'hold' and len(merged) >= 2 and merged[-2][0] == 'chg':
                h = merged.pop(); merged[-1][2] = i2; merged[-1][4] = j2
            elif merged and merged[-1][0] == 'chg': merged[-1][2] = i2; merged[-1][4] = j2
            else:
                if merged and merged[-1][0] == 'hold': merged[-1][0] = 'equal'
                merged.append(['chg', i1, i2, j1, j2])
    out = []
    for tag, i1, i2, j1, j2 in merged:
        if tag != 'chg': continue
        o = ''.join(a[i1:i2]); n = ''.join(b[j1:j2])
        # widen to whole words with a little context
        left = ''.join(a[max(0, i1 - 6):i1]); right = ''.join(a[i2:i2 + 6])
        out.append((o, n, left, right))
    return out
if __name__ == '__main__':
    A, B, FA, FB, order = load(); c = collections.Counter(); nchg = 0; npar = 0; total = 0
    for k in order:
        i = int(re.sub(r'\D', '', k))
        if i < 58: continue
        new = txt(B[k]); old = txt(A[k]) if k in A else ''
        if not new.strip() and not old.strip(): continue
        total += 1
        if B[k].get('deleted'): npar += 1; continue
        ch = changes(old.strip(), new.strip())
        if ch: npar += 1
        for o, n, l, r in ch:
            nchg += 1
            if len(o) < 40 and len(n) < 40: c[(o.strip(), n.strip())] += 1
    print(total, 'paragraphs with text;', npar, 'changed;', nchg, 'changes')
    for (o, n), v in c.most_common(70): print('%3d  %r -> %r' % (v, o, n))
