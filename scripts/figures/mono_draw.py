"""The HF monogram drawn as with an ink pen.
Strokes of the form, in units of the height of the long stem (upright; mono_canon.py places it on each figure by an affine map):
  H: two stems and the crossbar, with a serif at the top and the foot of each stem (4 serifs);
  F: the long stem, a foot centred on it, the top bar crossing its top and the hook.
Each straight stroke is filled as a pen line: its width is W x (THIN + (THICK - THIN) x |sin a|), a = angle of the stroke on the page
(a pen with a horizontal edge: stems full, bars and serifs thin), swelled by SWELL in the middle of the stroke and narrowed by TAPER
at its free ends. Joints and ends are round. All outlines run the same way round, so that with fill-rule nonzero overlaps stay filled."""
import numpy as np
THIN, THICK, SWELL, TAPER = 0.62, 1.12, 0.12, 0.25
SER = 0.055; FOOT = 0.12
H_, V_ = (1, 0), (0, 1)
def strokes(e):
    # (p, q, end at p, end at q): an end is 'free' (tapered, round), 'round' (a joint, round) or the direction of the stroke it ends on
    # (the end is then cut along that stroke, so that nothing sticks out of the joint)
    return [((0.08, 0.09), (0.08, 0.80), H_, H_), ((0.52, 0.16), (0.52, 0.82), H_, H_), ((0.08, 0.46), (0.52, 0.46), V_, V_),
            ((0.08 - SER, 0.09), (0.08 + SER, 0.09), 'free', 'free'), ((0.08 - SER, 0.80), (0.08 + SER, 0.80), 'free', 'free'),
            ((0.52 - SER, 0.16), (0.52 + SER, 0.16), 'free', 'free'), ((0.52 - SER, 0.82), (0.52 + SER, 0.82), 'free', 'free'),
            ((0.30, 0.0), (0.30, 1.0), H_, H_), ((0.30 - FOOT, 1.0), (0.30 + FOOT, 1.0), 'free', 'free'),
            ((0.10, 0.0), (0.78 + e, 0.0), 'free', 'round'), ((0.78 + e, 0.0), (0.69 + e, 0.21), 'round', 'free')]
CANON_PTS = lambda e: [((0.08, 0.09), 'A', 1), ((0.08, 0.80), 'A', 0), ((0.30, 1.0), 'B', 0), ((0.30, 0.0), 'B', 1), ((0.52, 0.16), 'C', 1), ((0.52, 0.82), 'C', 0),
                       ((0.08, 0.46), 'X', 0), ((0.52, 0.46), 'X', 1), ((0.78 + e, 0.0), 'T', 1), ((0.69 + e, 0.21), 'K', 1)]
def affine(entry):
    e = entry.get('topbar_extra', 0.0); L = entry['lines']
    P = np.array([p for p, k, i in CANON_PTS(e)], float); Q = np.array([L[k][i] for p, k, i in CANON_PTS(e)], float)
    M, *_ = np.linalg.lstsq(np.hstack([P, np.ones((len(P), 1))]), Q, rcond=None); return M, e
def outlines(entry, scale=1.0):
    """Polygons (lists of points, figure-box pixels x scale) and the plain segments (for erasing the traced ink)."""
    M, e = affine(entry); W = entry['width']; T = lambda p: (np.array([p[0], p[1], 1.0]) @ M)
    polys = []; segs = []
    Mv = M[:2]                                    # linear part, for directions
    for p, q, ep, eq in strokes(e):
        P, Q = T(p), T(q); d = Q - P; L = np.hypot(*d); u = d / L; nrm = np.array([-u[1], u[0]])
        a = np.arctan2(abs(d[1]), abs(d[0])); w0 = W * (THIN + (THICK - THIN) * np.sin(a))
        fp, fq = ep == 'free', eq == 'free'
        t = np.linspace(0, 1, 13)
        w = w0 * (1 + SWELL * np.sin(np.pi * t)) * (1 - TAPER * ((1 - t) ** 6 * fp + t ** 6 * fq))
        c = P[None] + t[:, None] * d[None]
        left = c + nrm * w[:, None] / 2; right = c - nrm * w[:, None] / 2
        for i, end in ((0, ep), (-1, eq)):
            if isinstance(end, tuple):                 # cut along the stroke it ends on
                v = np.array(end, float) @ Mv; v = v / np.hypot(*v); cr = u[0] * v[1] - u[1] * v[0]
                if abs(cr) > 1e-6:
                    for side, sg in ((left, 1), (right, -1)):
                        o = sg * nrm * w[i] / 2; s_ = -(o[0] * v[1] - o[1] * v[0]) / cr; side[i] = c[i] + o + s_ * u
        polys.append(np.vstack([left, right[::-1]]))
        for C_, r, end in ((P, w[0] / 2, ep), (Q, w[-1] / 2, eq)):
            if not isinstance(end, tuple):             # round ends and joints
                ang = np.linspace(0, 2 * np.pi, 17)[:-1]; polys.append(C_ + r * np.c_[np.cos(ang), np.sin(ang)])
        segs.append((P, Q, w.max()))
    polys = [p * scale for p in polys]
    # same orientation for all outlines (counter-clockwise in page coordinates)
    out = []
    for p in polys:
        area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        out.append(p if area > 0 else p[::-1])
    return out, segs
def path_d(polys, fmt):
    return ''.join('M' + 'L'.join('%s %s' % (fmt(x), fmt(y)) for x, y in p) + 'Z' for p in polys)
