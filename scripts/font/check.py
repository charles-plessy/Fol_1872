"""Lines of the scan set again with the font: first sort of each word at its measured place, the rest by the font's own advances."""
import sys, collections, numpy as np; sys.path.insert(0, '/home/claude/font'); import pipe, compare
def info_for(R, G, dy0): return {k: dict(dx=R[k]['lsb'] - G[k]['box'][0], dy=dy0) for k in G if k in R and R[k]['src'] in ('text', 'derived') and k not in ('W',)}
def run(otf, pno, li0, li1, out, cls='A'):
    R = pipe.load('R1.pkl'); inf = R.pop('_info'); G = pipe.load('G2_A.pkl'); info = info_for(R, G, inf['dy0']); res = pipe.load('align2_A.pkl'); by = collections.defaultdict(list)
    for g in res:
        if g['ok'] and g['key'] in info: by[(g['pno'], g['li'])].append(g)
    off = pipe.load('baseline2_A.pkl')['off']; S = compare.Setter(otf); scan, sharp, blur = compare.region(pno, li0, li1, by, S, info, None, off); size = compare.panel(scan, sharp, blur, out)
    d = np.abs(np.clip(scan, 0, 1) - blur); return size, float(d.mean() / np.clip(scan, 0, 1).mean())
if __name__ == '__main__':
    print(run(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]))
