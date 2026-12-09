"""Which words of the print are set in small capitals: every capitalised or all-capital word that was not confirmed as ordinary lower case
is tried against the small-capital templates at several sizes."""
import sys, pickle, re, collections, numpy as np
sys.path.insert(0, '/home/claude/font'); import pipe, sc, ink, align
STRIP = pipe.STRIP
DISCR = set('ABDEFGHKLMNPQRTUY')                # letters whose small capital differs clearly from the lower-case letter
def roman_confirmed():
    ok = set()
    for c in 'ABCD':
        for g in pipe.load(f'align2_{c}.pkl'):
            if g['ok'] and g['hyp'] == 'text': ok.add((g['pno'], g['li'], g['wi']))
    return ok
def candidates(skip):
    for P in ink.layers():
        for li, l in enumerate(P['lines']):
            if l.get('role') in ('head', 'figletter', 'fignum'): continue
            for wi, w in enumerate(l['words']):
                if (P['pno'], li, wi) in skip: continue
                t = w['text']; core = t.strip(STRIP + '-‐')
                if len(core) < 3 or not core[0].isalpha() or not core[0].isupper(): continue
                rest = core[1:]
                if not all(c.isalpha() or c in '‐-' for c in rest): continue
                if not (rest.islower() or (core.isupper() and not set(core) <= set('IVXLCM'))): continue
                yield P, li, l, wi, w, core
def run(zooms=(1.0, 0.92, 0.86, 0.82, 0.78, 0.74)):
    skip = roman_confirmed(); slant = pickle.load(open('/home/claude/repro/slant.pkl', 'rb')); cands = [c for c in candidates(skip) if slant.get((c[0]['pno'], c[1], c[3]), (0,))[0] < 0.15]
    print('candidates', len(cands)); best = {}
    for z in zooms:
        T = sc.templates(z); Tp = align.prep(T)
        for k in T: Tp[k][2]['real'] = T[k].get('real', False)
        for P, li, l, wi, w, core in cands:
            if w['text'][0] != core[0]: 
                # leading bracket: start after it (approximate: skip such words unless they are known names)
                continue
            Dk = ink.dark(P['pno']); s = ink.scale(P['pno']); letters = [c for c in core if c.isalpha()]
            for f0 in ([letters[0], letters[0] + '.sc'] + ([letters[0] + '_d'] if letters[0] + '_d' in T else [])):
                if f0 not in T: continue
                keys = [f0] + [c.upper() + '.sc' for c in letters[1:]]; a = sc.place(Tp, Dk, l, w, s, keys, z)
                if a is None: continue
                got = [g for g in a if g is not None and not g.get('blind')]; real = [g['v'] for g in got[1:] if g['real'] and g['key'][0] in DISCR]
                if len(real) < 2: continue
                score = float(np.median(real)); end = got[-1]['x'] + Tp[got[-1]['key']][s]['inkw']; fit = abs(end - (w['x1'] - (len(w['text']) - len(w['text'].rstrip(STRIP))) * 6 * s * z)) 
                k = (P['pno'], li, wi)
                if k not in best or score > best[k]['score']: best[k] = dict(score=score, zoom=z, first_full=not f0.endswith('.sc'), text=w['text'], n=len(got), complete=len(got) >= len(keys) - 1)
    return best
if __name__ == '__main__':
    best = run(); acc = {k: v for k, v in best.items() if v['score'] >= 0.78 and v['complete']}
    pickle.dump(dict(all=best, accepted=acc), open('/home/claude/repro/smallcaps.pkl', 'wb'))
    print('small capitals:', len(acc), 'words; by zoom', sorted(collections.Counter(v['zoom'] for v in acc.values()).items()))
    print(collections.Counter(v['text'].strip(STRIP) for v in acc.values()).most_common(90))
    near = sorted([(round(v['score'], 2), v['zoom'], k[0], v['text']) for k, v in best.items() if 0.6 <= v['score'] < 0.78], reverse=True)[:40]; print('below the limit:', near)
