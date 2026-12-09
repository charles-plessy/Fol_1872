"""Small capitals in the text: names of authors (known from the Word document) and words written in capitals in the text layer.
A word counts as set in small capitals of the main size when all its letters after the first have the same height, near 56 px (600 dpi)."""
import sys, pickle, collections, numpy as np, cv2
sys.path.insert(0, '/home/claude/font'); import pipe, ink, segment
NAMES = set(pipe.VOC['smallcaps'])
def harvest(roles=pipe.ROLES + (None,)):
    out = []; st = collections.Counter()
    for cls in 'ABCD':
        for P, li, l in pipe.lines_of(cls, roles):
            Dk = ink.dark(P['pno']); s = ink.scale(P['pno']); m = 2 // s
            for wi, w in enumerate(l['words']):
                t = w['text']; core = t.strip(pipe.STRIP)
                isname = core in NAMES; iscaps = len(core) >= 3 and core.isalpha() and core.isupper()
                if not (isname or iscaps): continue
                st['words'] += 1; r = segment.cut_word(Dk, l, w, s, pipe.XHS['A'], thrs=pipe.THR)
                if r is None: st['not cut'] += 1; continue
                sorts, smp = r
                if any(len(k) > 1 for k in sorts): st['ligature'] += 1; continue
                let = [(k, q) for k, q in zip(sorts, smp) if k.isalpha()]
                if len(let) < 3: continue
                h = np.array([(q['iy1'] - q['iy0']) * m for k, q in let]); bot = np.array([(q['iy1'] - q['base']) * m for k, q in let])
                acc = np.array([k in 'ÉÈÊÀÂÜÖÄÅéèêàâüöäå' for k, q in let]); rest = h[1:][~acc[1:]]
                if len(rest) < 2: continue
                med = float(np.median(rest)); uni = bool(np.all(np.abs(rest - med) <= 3.5)); st['uniform' if uni else 'mixed heights'] += 1
                if not uni: continue
                for i, (k, q) in enumerate(let):
                    full = i == 0 and h[0] > med + 8
                    out.append(dict(sort=k.upper() + ('' if full else '.sc'), ix0=q['ix0'], ix1=q['ix1'], iy0=q['iy0'], iy1=q['iy1'], base=q['base'], pno=P['pno'], li=li, wi=wi, s=s, k=i, word=t, cls=cls, h=float(h[i]), med=med, name=isname))
    return out, st
if __name__ == '__main__':
    out, st = harvest(); print(dict(st)); pipe.save(out, 'names.pkl')
    hist = collections.Counter(round(q['med'] / 2) * 2 for q in out if q['k'] == 1); print('median letter height of the words (px at 600 dpi): ', sorted(hist.items()))
    A = [q for q in out if 53 <= q['med'] <= 60.5]; print('instances in words of the main size:', len(A)); c = collections.Counter(q['sort'] for q in A); print(' '.join(f'{k}:{n}' for k, n in sorted(c.items())))
    print('words:', collections.Counter(q['word'].strip(pipe.STRIP) for q in A if q['k'] == 1).most_common(60))
