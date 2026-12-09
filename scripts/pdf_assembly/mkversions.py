"""mkversions.py LANG VARIANT: one of the PDF versions of the typeset text, before the pages of notes are added.
LANG: en (English, /home/claude/en/tex/fol_en.tex) or fr (French re-typeset, /home/claude/repro/repro.tex).
VARIANT: vector (vector figures, no plates), vector_plates (vector figures, vector plates), raster_plates (figures as images cut
from the scans, plates as the cleaned 600-dpi images). The vector figures and plates are the PDF files made by en/vec/mkvec.py.
Plates: one per page after the text, each at the size of its scan; English pages 662.5 x 825.8 bp (the scan page centred),
French pages 657.6 x 822 bp (the size of the scan). Output: /home/claude/versions/Fol_1872_<LANG>_<VARIANT>.pdf (without notes)."""
import sys, json, subprocess, re
lang, var = sys.argv[1:3]; V = '/home/claude/en/vec/'; O = '/home/claude/versions/'; K = 72 / 600
ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
OUT = {'p06_f0': 'Fol_1872_fig1', 'p06_f1': 'Fol_1872_fig2', 'p06_f2': 'Fol_1872_fig3', 'p08_f0': 'Fol_1872_fig4', 'p10_f0': 'Fol_1872_fig5',
       'p15_f0': 'Fol_1872_fig6', 'p47_f0': 'Fol_1872_fig10', 'p23_f0': 'Fol_1872_fig7', 'p23_f1': 'Fol_1872_fig8', 'p24_f0': 'Fol_1872_fig9',
       'p01_f0': 'Fol_1872_ornament_title', 'p55_f0': 'Fol_1872_ornament_end', 'p53_f0': 'Fol_1872_swelled_rule',
       'p48_f1': 'Fol_1872_brace_family', 'p48_f0': 'Fol_1872_brace_tribe1', 'p48_f2': 'Fol_1872_brace_tribe2'}
if lang == 'en': T = '/home/claude/en/tex/'; src = 'fol_en.tex'; PW, PH = 662.5, 825.8; IMG = T + 'img/'
else: T = '/home/claude/repro/'; src = 'repro.tex'; PW, PH = 657.6, 822.0; IMG = T + 'img/'
tex = open(T + src).read()
SUBJ_OLD = 'inset figures from the scans; plates not included'
assert SUBJ_OLD in tex
if var.startswith('vector'):
    for k, n in OUT.items(): tex = tex.replace('img/%s.png' % k, V + n + '.pdf')
    assert 'img/' not in tex
    subj = 'figures as vector drawings traced from the scans, reference letters drawn in GFS Didot Italic'
else:
    tex = tex.replace('{img/', '{' + IMG); subj = 'inset figures from the scans'
if var.endswith('plates'):
    subj += '; plates ' + ('as vector drawings traced from the 600-dpi scans' if var.startswith('vector') else 'as cleaned images of the 600-dpi scans')
    pages = []
    for i in range(1, 12):
        if var.startswith('vector'):
            J = json.load(open('/home/claude/plate/out_pl%dE/Fol_1872_pl%d_parts.json' % (i, i))); f = V + 'Fol_1872_pl%d.pdf' % i
        else:
            J = json.load(open('/home/claude/plate/out_pl%ds/Fol_1872_pl%d_parts.json' % (i, i))); f = '/home/claude/plate/out_pl%ds/Fol_1872_pl%d_whole_clean.jpg' % (i, i)
        FX0, FY0, FX1, FY1 = J['frame_box_tif']; tw, th = 5480 * K, 6850 * K
        x = (PW - tw) / 2 + FX0 * K; ytop = (PH - th) / 2 + FY0 * K; w = (FX1 - FX0) * K; h = (FY1 - FY0) * K
        g = r'\includegraphics[width=%.2fbp,height=%.2fbp]{%s}' % (w, h, f)
        if lang == 'en':
            pages.append(r'\clearpage\thispagestyle{empty}\def\thepage{Pl.\,%s}\pdfbookmark[0]{Plate %s}{plate%d}'
                         r'\AddToShipoutPictureFG*{\put(%.2fbp,%.2fbp){%s}}\null' % (ROM[i - 1], ROM[i - 1], i, x, PH - ytop - h, g))
        else:
            pages.append(r'\clearpage\pdfpagewidth=%.2fbp\pdfpageheight=%.2fbp\def\thepage{Pl.\,%s}\noindent\begin{picture}(0,0)\put(%.2f,%.2f){%s}\end{picture}%%'
                         % (PW, PH, ROM[i - 1], x, -(ytop + h), g))
    tex = tex.replace(r'\end{document}', '\n'.join(pages) + '\n\\end{document}')
    if lang == 'en': tex = tex.replace(r'\usepackage[setpagesize=false', r'\usepackage{eso-pic}' + '\n' + r'\usepackage[setpagesize=false', 1)
else: subj += '; plates not included'
tex = tex.replace(SUBJ_OLD, subj)
name = 'Fol_1872_%s_%s' % (lang.upper(), var); open(T + name + '.tex', 'w').write(tex)
cmd = ['xelatex'] + (['-fmt=' + T + 'fmt/xelatex'] if lang == 'en' else []) + ['-interaction=nonstopmode', '-halt-on-error', name + '.tex']
for run in range(2 if lang == 'en' else 1):
    r = subprocess.run(cmd, cwd=T, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-3000:]); raise SystemExit('xelatex failed')
subprocess.run(['cp', T + name + '.pdf', O + name + '.pdf'], check=True)
info = subprocess.run(['pdfinfo', O + name + '.pdf'], capture_output=True, text=True).stdout
print(name, re.search(r'Pages:\s+(\d+)', info).group(1), 'pages', re.search(r'File size:\s+(\d+)', info).group(1), 'bytes;', open(T + name + '.log', errors='replace').read().count('Missing character'), 'missing characters')
