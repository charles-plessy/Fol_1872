"""Align the paragraphs of the English and the French Word documents (lengths and shared tokens such as numbers and Latin names)."""
import json, re, math, sys
D = '/home/claude/en/work/'
def load(n):
    d = json.load(open(D + n + '.json')); P = d['paras']; out = []
    for i, p in enumerate(P):
        t = ''.join(r['t'] for r in p['runs']).strip()
        if t: out.append((i, t))
    return d, out
def toks(t):
    return set(re.findall(r'\d+|[A-Z][a-zé]{4,}|[α-ω]', t))
def cost(a, b):
    la, lb = len(a), len(b)
    if la == 0 or lb == 0: return 3.0 + 0.004 * (la + lb)
    r = math.log((lb + 20) / ((la + 20) * 1.14))          # French is about 14 % longer in characters
    ta, tb = toks(a), toks(b); j = len(ta & tb) / max(1, len(ta | tb))
    return min(6.0, 6.0 * r * r) + (1.0 - j) * 1.5
def align(E, F):
    n, m = len(E), len(F); INF = 1e18; best = [[INF] * (m + 1) for _ in range(n + 1)]; back = [[None] * (m + 1) for _ in range(n + 1)]; best[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            c = best[i][j]
            if c >= INF: continue
            for di, dj in ((1, 1), (1, 0), (0, 1), (2, 1), (1, 2)):
                if i + di > n or j + dj > m: continue
                a = ' '.join(t for _, t in E[i:i + di]); b = ' '.join(t for _, t in F[j:j + dj])
                v = c + cost(a, b) + (0.8 if (di, dj) != (1, 1) else 0)
                if v < best[i + di][j + dj]: best[i + di][j + dj] = v; back[i + di][j + dj] = (di, dj)
    out = []; i, j = n, m
    while i or j:
        di, dj = back[i][j]; out.append((list(range(i - di, i)), list(range(j - dj, j)))); i -= di; j -= dj
    return out[::-1]
if __name__ == '__main__':
    de, E = load('en'); df, F = load('fr'); A = align(E, F); json.dump(A, open(D + 'align.json', 'w'))
    import collections
    print(collections.Counter((len(a), len(b)) for a, b in A))
    for a, b in A:
        if (len(a), len(b)) != (1, 1):
            print('EN', [(E[i][0], E[i][1][:70]) for i in a], '| FR', [(F[j][0], F[j][1][:70]) for j in b])
