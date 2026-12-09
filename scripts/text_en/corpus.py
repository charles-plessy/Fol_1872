import json, re
def load(path='/home/claude/en/work/en_edited.json', start=58):
    d = json.load(open(path)); out = []
    for k, p in zip(d['order'], d['paras']):
        if p.get('deleted'): continue
        if int(k[1:].rstrip('b')) < start: continue
        out.append((k, ''.join(r['t'] for r in p['runs'])))
    for k, v in d['footnotes'].items(): out.append(('fn' + k, ''.join(r['t'] for p in v for r in p['runs'])))
    return out
def kwic(pat, T=None, w=45, flags=0):
    T = T or load(); n = 0
    for k, t in T:
        for m in re.finditer(pat, t, flags):
            n += 1; print('%-6s %s[%s]%s' % (k, t[max(0, m.start() - w):m.start()].replace('\n', '⏎'), m.group(0), t[m.end():m.end() + w].replace('\n', '⏎')))
    print('--', n, 'hits for', pat); print()
