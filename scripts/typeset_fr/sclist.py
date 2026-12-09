import pickle, sys, collections
sys.path.insert(0, '/home/claude/font'); import ink
import lay
C = pickle.load(open('sccheck.pkl', 'rb')); W = pickle.load(open('wordstyle.pkl', 'rb')); L = lay.layers()
print('--- set as small capitals:'); cnt = collections.Counter()
for k, ws in sorted(W.items()):
    if ws['sc'] is None: continue
    pno, li, wi = k; l = L[pno - 1]['lines'][li]; t = l['words'][wi]['text']; v = C.get(k); u = v['v'] if v else None; cnt[(l.get('role'), u)] += 1
    if u not in ('sc', 'sc*') and l.get('role') != 'head': print(k, l.get('role'), repr(t), ws['sc'], u, v and [x and round(x) for x in v['m']])
print(dict(cnt))
print('--- not small capitals, profile says small capitals:')
for k, ws in sorted(W.items()):
    if ws['sc'] is not None: continue
    pno, li, wi = k; l = L[pno - 1]['lines'][li]; t = l['words'][wi]['text']; v = C.get(k)
    if v and v['v'] in ('sc', 'sc*'): print(k, l.get('role'), repr(t), v['v'], [x and round(x) for x in v['m']], 'italic' if ws['italic'] else '', 'bold' if ws['bold'] else '')
