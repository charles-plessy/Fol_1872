"""Small capitals in the text (names of authors, headings): find the words set in small capitals by the height of their letters,
cut them into sorts and label these as small capitals."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import pipe, ink, segment, templates, proto0
def candidates(cls, roles=pipe.ROLES):
    """Words with an initial capital and at least two more letters, all cut into single ink groups."""
    f = pipe.factor(cls); out = []
    for P, li, l in pipe.lines_of(cls, roles):
        Dk = ink.dark(P['pno']); s = ink.scale(P['pno'])
        for wi, w in enumerate(l['words']):
            t = w['text']; core = t.strip(pipe.STRIP)
            if len(core) < 3 or not core[0].isupper() or not all(c.isalpha() and c.islower() for c in core[1:]): continue
            r = segment.cut_word(Dk, l, w, s, pipe.XHS[cls], thrs=pipe.THR)
            if r is None: continue
            sorts, smp = r
            if any(len(k) > 1 for k in sorts): continue                           # a ligature was assumed: not small capitals
            m = 2 // s; let = [(k, q) for k, q in zip(sorts, smp) if k.isalpha()]; low = let[1:]
            h = np.array([(q['iy1'] - q['iy0']) * m / f for k, q in low]); bot = np.array([(q['iy1'] - q['base']) * m / f for k, q in low]); h0 = (let[0][1]['iy1'] - let[0][1]['iy0']) * m / f
            out.append(dict(pno=P['pno'], li=li, wi=wi, text=t, core=core, h=h, bot=bot, h0=h0, sorts=sorts, smp=smp, s=s))
    return out
def is_sc(c):
    """All letters after the first have the height of small capitals and stand on the line."""
    h = c['h']; tall = sum(1 for ch in c['core'][1:] if ch in 'bdfhklt'); deep = sum(1 for ch in c['core'][1:] if ch in 'gjpqy')
    if not (np.all(h > 51.5) and np.all(h < 62) and np.all(np.abs(c['bot']) < 4.5)): return False
    return (tall + deep) >= 1 or np.median(h) >= 54.5
def relabel(cands):
    S = collections.defaultdict(list)
    for c in cands:
        first = True
        for k, q in zip(c['sorts'], c['smp']):
            q = dict(q, pno=c['pno'], li=c['li'], wi=c['wi'], s=c['s'], word=c['text'])
            if k.isalpha() and not first: q['sort'] = k.upper() + '.sc'
            if k.isalpha(): first = False
            S[q['sort']].append(q)
    return dict(S)
if __name__ == '__main__':
    cls = sys.argv[1] if len(sys.argv) > 1 else 'A'; C = candidates(cls); sc = [c for c in C if is_sc(c)]
    print(cls, 'candidates', len(C), 'small capitals', len(sc)); cnt = collections.Counter(c['core'] for c in sc); print(cnt.most_common(80))
    S = relabel(sc); print({k: len(v) for k, v in sorted(S.items())}); pipe.save(S, f'boot_sc_{cls}.pkl')
    # a look at the borderline: words with one tall/deep letter where the test fails by little
    near = [c for c in C if not is_sc(c) and np.all(c['h'] > 49) and np.all(c['h'] < 64) and len(c['core']) >= 4][:30]; print('near misses:', [(c['core'], [round(float(x)) for x in c['h']]) for c in near])
