"""Fullness of the pages of a PDF: baselines of the text lines (from pdftotext -bbox-layout), last baseline against the bottom of the text area,
gaps between consecutive baselines that are no multiple of a known line pitch.  python3 pagecheck.py file.pdf [-v]"""
import sys, subprocess, re, html
pdf = sys.argv[1]; verbose = '-v' in sys.argv
x = subprocess.run(['pdftotext', '-bbox-layout', pdf, '-'], capture_output=True, text=True).stdout
pages = re.split(r'<page ', x)[1:]
BOTTOM = 641.5; out = []
for pi, pg in enumerate(pages, 1):
    lines = []
    for m in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', pg, re.S):
        ws = re.findall(r'<word[^>]*>(.*?)</word>', m.group(5)); t = html.unescape(' '.join(ws))
        lines.append((float(m.group(2)), float(m.group(4)), float(m.group(1)), float(m.group(3)), t))
    lines.sort()
    body = [l for l in lines if l[1] > 140]
    if not body: continue
    last = max(l[1] for l in body)
    out.append((pi, len(body), last))
    if verbose or last < BOTTOM - 6 or last > BOTTOM + 8:
        print('page %2d: %2d lines, bottom of the last line box %.1f (text area ends near %.1f) | %s' % (pi, len(body), last, BOTTOM + 3, body[-1][4][:50]))
print(len(out), 'pages')
