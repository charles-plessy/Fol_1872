"""Store the reading of a plate: candidates by number, letters located by hand (point -> box of the ink at that point, or a box)."""
import sys, json
sys.path.insert(0, '/home/claude/plates'); import review
def make(k, ids, pts=(), boxes=(), fix=None, unsure=None):
    extra = []
    for cx, cy, t in pts:
        b = review.snap_point(k, cx, cy)
        if b is None: b = review.snap_point(k, cx, cy, r=70)
        print('  point', (cx, cy), t, '->', b)
        if b is None: b = [cx - 20, cy - 22, cx + 20, cy + 22]; print('    no isolated ink; default box', b)
        extra.append([b, t])
    for b, t in boxes: extra.append([list(b), t])
    rd = dict(ids={str(i): t for i, t in ids.items()}, extra=extra, fix={str(i): b for i, b in (fix or {}).items()}, unsure=unsure or {})
    json.dump(rd, open(f'/home/claude/plates/read_{k:02d}.json', 'w'), ensure_ascii=False); return rd

def trim_dash(k, box, thin=7):
    """Remove from the left and right ends of a box the columns that only hold a leader dash (ink of small vertical extent)."""
    import numpy as np
    im, ink = review.page(k); x0, y0, x1, y1 = box; sub = ink[y0:y1, x0:x1]
    ext = [ (np.ptp(np.nonzero(sub[:, x])[0]) + 1) if sub[:, x].any() else 0 for x in range(sub.shape[1]) ]
    a, b = 0, len(ext)
    while b - a > 12 and ext[b - 1] <= thin: b -= 1
    while b - a > 12 and ext[a] <= thin: a += 1
    return [x0 + a, y0, x0 + b, y1]

def drop_dash(k, box, hmax=9):
    """Box of a letter without the leader dashes next to it: ink components that are flat (dash-like) and lie outside the
    horizontal extent of the other components are left out."""
    import numpy as np
    from scipy import ndimage
    im, ink = review.page(k); x0, y0, x1, y1 = box; sub = ink[y0:y1, x0:x1]; lab, n = ndimage.label(sub, structure=np.ones((3, 3)))
    comps = []
    for q, sl in enumerate(ndimage.find_objects(lab), 1):
        ys, xs = sl; comps.append([xs.start, ys.start, xs.stop, ys.stop, int((lab[sl] == q).sum())])
    big = [c for c in comps if not (c[3] - c[1] <= hmax and (c[2] - c[0]) >= 1.5 * (c[3] - c[1]))]
    if not big: return list(box)
    bx0, bx1 = min(c[0] for c in big), max(c[2] for c in big); keep = list(big)
    for c in comps:
        if c in big: continue
        if c[0] >= bx0 - 1 and c[2] <= bx1 + 1: keep.append(c)          # a flat piece inside the letter (bar, accent)
    return [x0 + min(c[0] for c in keep), y0 + min(c[1] for c in keep), x0 + max(c[2] for c in keep), y0 + max(c[3] for c in keep)]
