"""svg2pdf.py in.svg out.pdf: a PDF of one page from the SVGs of this project (filled paths only: <path fill= fill-rule= d=>,
paths inside <g fill=>), written directly: coordinates in SVG units (integers where the SVG has integers) under one scaling
matrix, content stream compressed with Flate. Gives smaller files than a general converter for the plates' many small dots."""
import sys, re, zlib
import pikepdf
TOK = re.compile(r'[MmLlHhVvCcSsQqTtZz]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')
def num(v): return ('%d' % v) if v == int(v) else ('%.2f' % v).rstrip('0').rstrip('.')
def ops(d, H):
    t = TOK.findall(d); i = 0; cmd = None; x = y = sx = sy = 0.0; out = []; lastc = None
    P = lambda a, b: '%s %s' % (num(a), num(H - b))
    while i < len(t):
        if t[i].isalpha(): cmd = t[i]; i += 1
        if cmd in 'Zz': out.append('h'); x, y = sx, sy; cmd = None; continue
        rel = cmd.islower(); c = cmd.upper(); v = lambda k: float(t[i + k])
        if c == 'M':
            x, y = (x + v(0), y + v(1)) if rel else (v(0), v(1)); sx, sy = x, y; out.append(P(x, y) + ' m'); i += 2; cmd = 'l' if rel else 'L'
        elif c == 'L': x, y = (x + v(0), y + v(1)) if rel else (v(0), v(1)); out.append(P(x, y) + ' l'); i += 2
        elif c == 'H': x = x + v(0) if rel else v(0); out.append(P(x, y) + ' l'); i += 1
        elif c == 'V': y = y + v(0) if rel else v(0); out.append(P(x, y) + ' l'); i += 1
        elif c == 'C':
            a = [v(k) + ((x if k % 2 == 0 else y) if rel else 0) for k in range(6)]
            out.append('%s %s %s c' % (P(a[0], a[1]), P(a[2], a[3]), P(a[4], a[5]))); x, y = a[4], a[5]; i += 6
        elif c == 'Q':
            a = [v(k) + ((x if k % 2 == 0 else y) if rel else 0) for k in range(4)]
            c1 = (x + 2 / 3 * (a[0] - x), y + 2 / 3 * (a[1] - y)); c2 = (a[2] + 2 / 3 * (a[0] - a[2]), a[3] + 2 / 3 * (a[1] - a[3]))
            out.append('%s %s %s c' % (P(*c1), P(*c2), P(a[2], a[3]))); x, y = a[2], a[3]; i += 4
        else: raise ValueError('path command %s' % cmd)
    return ' '.join(out)
def grey(h):
    r, g, b = int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)
    return ('%s g' % num(round(r / 255, 3))) if r == g == b else ('%s %s %s rg' % tuple(num(round(c / 255, 3)) for c in (r, g, b)))
s = open(sys.argv[1]).read()
m = re.search(r'width="([\d.]+)pt" height="([\d.]+)pt" viewBox="0 0 ([\d.]+) ([\d.]+)"', s)
Wpt, Hpt, W, H = map(float, m.groups()); k = Wpt / W
body = [num(k) + ' 0 0 ' + num(k) + ' 0 0 cm']
s = re.sub(r'<defs>.*?</defs>', '', s, flags=re.S); s = re.sub(r'<title>.*?</title>', '', s); s = re.sub(r'<use [^>]*/>', '', s)
gfill = None
for tag in re.finditer(r'<g fill="(#[0-9a-fA-F]{6})"[^>]*>|</g>|<path ([^>]*?)/?>', s):
    if tag.group(0).startswith('<g'): gfill = tag.group(1); continue
    if tag.group(0) == '</g>': gfill = None; continue
    a = dict(re.findall(r'([\w:-]+)="([^"]*)"', tag.group(2)))
    if 'd' not in a or not a['d']: continue
    f = a.get('fill', gfill) or '#000000'; ev = a.get('fill-rule') == 'evenodd'
    body.append(grey(f)); body.append(ops(a['d'], H) + (' f*' if ev else ' f'))
pdf = pikepdf.new(); content = '\n'.join(body).encode()
page = pikepdf.Dictionary(Type=pikepdf.Name.Page, MediaBox=[0, 0, Wpt, Hpt], Resources=pikepdf.Dictionary(),
                          Contents=pdf.make_stream(content))
pdf.pages.append(pikepdf.Page(page))
pdf.save(sys.argv[2], compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)
print(sys.argv[2], len(content), 'bytes of content')
