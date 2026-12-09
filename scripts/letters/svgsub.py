"""Sub-paths of SVG path data (M ... z) with their points in absolute coordinates; enough for the path data written by plate3.py
and trace.py (commands M, l, c, h, v, z; relative except M)."""
import re
TOK = re.compile(r'[MmLlCcHhVvZz]|-?\d+(?:\.\d+)?')
def subpaths(d):
    """list of (text of the sub-path, list of absolute points)."""
    out = []; starts = [m.start() for m in re.finditer('M', d)] + [len(d)]
    for a, b in zip(starts, starts[1:]):
        s = d[a:b]; t = TOK.findall(s); i = 0; cmd = None; cur = [0.0, 0.0]; pts = []
        while i < len(t):
            if t[i].isalpha(): cmd = t[i]; i += 1; continue
            if cmd == 'M': cur = [float(t[i]), float(t[i + 1])]; pts.append(tuple(cur)); i += 2; cmd = 'l'
            elif cmd == 'l': cur = [cur[0] + float(t[i]), cur[1] + float(t[i + 1])]; pts.append(tuple(cur)); i += 2
            elif cmd == 'c':
                v = [float(x) for x in t[i:i + 6]]; pts += [(cur[0] + v[0], cur[1] + v[1]), (cur[0] + v[2], cur[1] + v[3])]
                cur = [cur[0] + v[4], cur[1] + v[5]]; pts.append(tuple(cur)); i += 6
            elif cmd == 'h': cur[0] += float(t[i]); pts.append(tuple(cur)); i += 1
            elif cmd == 'v': cur[1] += float(t[i]); pts.append(tuple(cur)); i += 1
            else: raise ValueError('command %s' % cmd)
        out.append((s, pts))
    return out
