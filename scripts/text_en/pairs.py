"""Pair the body paragraphs of the English and the French documents (one to one, with the known exceptions) and write them side by side."""
import json
D = '/home/claude/en/work/'
de = json.load(open(D + 'en.json')); df = json.load(open(D + 'fr.json'))
def text(d, i):
    out = ''
    for r in d['paras'][i]['runs']: out += ('[fn%s]' % r['fn']) if 'fn' in r else r['t']
    return out
E = [i for i in range(58, len(de['paras'])) if text(de, i).strip()]; F = [i for i in range(96, len(df['paras'])) if text(df, i).strip()]
EXC = {123: ([123, 124], [161, 162]), 126: ([126], [164, 165]), 146: ([146], [185]), 147: ([147], [186]), 148: ([148], []), 149: ([149], [])}
def pairs():
    out = []; i = j = 0
    while i < len(E) or j < len(F):
        e = E[i] if i < len(E) else None
        if e in EXC:
            a, b = EXC[e]; out.append((a, b)); i += len(a); j += len(b)
        else: out.append(([e] if e is not None else [], [F[j]] if j < len(F) else [])); i += 1; j += 1
    return out
if __name__ == '__main__':
    P = pairs(); json.dump(P, open(D + 'pairs.json', 'w'))
    chunks = []; cur = ''; n = 0
    for k, (a, b) in enumerate(P):
        s = f"#{k} " + ' '.join(f'E{x}' for x in a) + ' / ' + ' '.join(f'F{x}' for x in b) + '\n' + ''.join(f'F: {text(df, x)}\n' for x in b) + ''.join(f'E: {text(de, x)}\n' for x in a)
        if len(cur) + len(s) > 21000 and cur: chunks.append(cur); cur = ''
        cur += s
    chunks.append(cur)
    for c, s in enumerate(chunks): open(D + f'chunk_{c:02d}.txt', 'w').write(s)
    print(len(P), 'pairs,', len(chunks), 'chunks', [len(c) for c in chunks])
    # sanity: last pairs
    for a, b in P[-3:]: print([text(de, x)[:40] for x in a], [text(df, x)[:40] for x in b])
    bad = [(a, b) for a, b in P if len(a) != 1 or len(b) != 1]; print(bad)
