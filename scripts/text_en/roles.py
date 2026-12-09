"""Typographic role of every English paragraph, taken from its French counterpart in the print: type size, page, alignment."""
import json, pickle, collections, sys
sys.path.insert(0, '/home/claude/repro')
M = pickle.load(open('/home/claude/en/work/frmap.pkl', 'rb')); lay = pickle.load(open('/home/claude/repro/layout.pkl', 'rb')); WS = pickle.load(open('/home/claude/repro/wordstyle.pkl', 'rb'))
SIZES = {12: 53.29, 10: 44.37, 9.5: 42.28, 8: 36.2}
LINE = {(pno, l['li']): (P, l) for pno, P in lay.items() for l in P['lines']}
def size_class(l, P):
    s = l.get('nominal') or l.get('size'); s = s / P['scale'] if s else None
    if s is None: return None
    best = min(SIZES, key=lambda k: abs(SIZES[k] - s)); return best if abs(SIZES[best] - s) / SIZES[best] < 0.06 else round(s / 53.29 * 12, 1)
def info(keys):
    """Summary of the print lines that hold the given words."""
    lines = collections.OrderedDict()
    for pno, li, wi in keys: lines.setdefault((pno, li), []).append(wi)
    sz = collections.Counter(); roles = collections.Counter(); pages = []; forms = collections.Counter()
    for (pno, li), wis in lines.items():
        if (pno, li) not in LINE: roles['?'] += len(wis); continue
        P, l = LINE[(pno, li)]; sz[size_class(l, P)] += len(wis); roles[l.get('role')] += len(wis)
        if P['printed'] not in pages: pages.append(P['printed'])
        for wi in wis:
            f = WS[(pno, li, wi)].get('form')
            if f: forms[f] += 1
    return dict(size=sz.most_common(1)[0][0] if sz else None, sizes=dict(sz), roles=dict(roles), pages=pages, forms=dict(forms), nlines=len(lines), lines=list(lines))
if __name__ == '__main__':
    en = json.load(open('/home/claude/en/work/en_final.json')); pairs = json.load(open('/home/claude/en/work/pairs.json')); E = dict(zip(en['order'], en['paras']))
    for ep, fp in pairs:
        keys = [k for f in fp for k in M['para'].get(f, [])]; inf = info(keys)
        t = ' '.join(''.join(r['t'] for r in E['E%d' % e]['runs']) for e in ep)
        print('E%s F%s p%s size=%s %s roles=%s forms=%s n=%d | %s' % (ep, fp, inf['pages'], inf['size'], inf['sizes'] if len(inf['sizes']) > 1 else '', inf['roles'], inf['forms'], inf['nlines'], t[:60]))
    for k, v in M['fn'].items():
        inf = info(v); print('fn', k, inf['pages'], inf['size'], inf['sizes'], inf['roles'], inf['nlines'])
