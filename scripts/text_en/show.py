import json, sys
def fmt(p, lim=None):
    s = ''
    for r in p['runs']:
        if 'fn' in r: s += '[^%s]' % r['fn']; continue
        t = r['t']
        tag = ''.join(f for k, f in (('i', 'i'), ('b', 'b'), ('sc', 'S'), ('sup', '^'), ('sub', '_'), ('u', 'u')) if r.get(k))
        s += ('{%s:%s}' % (tag, t)) if tag else t
    return s if lim is None else s[:lim]
if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); keys = d.get('order') or ['E%d' % i for i in range(len(d['paras']))]
    want = sys.argv[2:]
    for k, p in zip(keys, d['paras']):
        if want and k not in want: continue
        print(k, '|', p['style'], p['jc'], p['ind'], '|', fmt(p), '(DEL)' if p.get('deleted') else '')
    if not want or any(w.startswith('fn') for w in want):
        for k, v in d['footnotes'].items():
            if want and 'fn' + k not in want: continue
            for p in v: print('fn' + k, '|', fmt(p))
