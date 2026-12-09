import json
from show import fmt
d = json.load(open('en_final.json')); out = []
for k, p in zip(d['order'], d['paras']):
    if p.get('deleted'): continue
    i = int(k[1:].rstrip('b'))
    if i < 58 or i > 449: continue
    t = fmt(p).replace(' ', '~')
    if t.strip(): out.append(k + ' ' + t)
for k, v in d['footnotes'].items():
    for p in v:
        if fmt(p).strip(): out.append('fn' + k + ' ' + fmt(p).replace(' ', '~'))
open('final_view.txt', 'w').write('\n'.join(out) + '\n')
