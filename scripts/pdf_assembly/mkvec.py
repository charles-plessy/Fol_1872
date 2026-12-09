"""mkvec.py: the English edition with the vector figures (the SVGs of the figures, with drawn reference letters, of the ornaments,
the rule and the braces) and the eleven plates at the end (grey-dot SVGs with drawn letters), one plate per page, at the size and
place of the 600-dpi scan centred on the page. Input: fol_en.tex as written by entex.py (same text and page make-up as
Fol_1872_EN_typeset.pdf). Output: fol_en_vec.tex / .pdf in /home/claude/en/tex."""
import re, json, subprocess, os
T = '/home/claude/en/tex/'; V = '/home/claude/en/vec/'
OUT = {'p06_f0': 'Fol_1872_fig1', 'p06_f1': 'Fol_1872_fig2', 'p06_f2': 'Fol_1872_fig3', 'p08_f0': 'Fol_1872_fig4', 'p10_f0': 'Fol_1872_fig5',
       'p15_f0': 'Fol_1872_fig6', 'p47_f0': 'Fol_1872_fig10', 'p23_f0': 'Fol_1872_fig7', 'p23_f1': 'Fol_1872_fig8', 'p24_f0': 'Fol_1872_fig9',
       'p01_f0': 'Fol_1872_ornament_title', 'p55_f0': 'Fol_1872_ornament_end', 'p53_f0': 'Fol_1872_swelled_rule',
       'p48_f1': 'Fol_1872_brace_family', 'p48_f0': 'Fol_1872_brace_tribe1', 'p48_f2': 'Fol_1872_brace_tribe2'}
ROM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
def svgfile(n):
    l = '/home/claude/svg/lettered/%s.svg' % n
    return l if os.path.exists(l) else '/home/claude/svg/%s.svg' % n
for k, n in OUT.items():
    subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', V + n + '.pdf', svgfile(n)], check=True)
tex = open(T + 'fol_en.tex').read()
for k, n in OUT.items(): tex = tex.replace('img/%s.png' % k, V + n + '.pdf')
assert 'img/' not in tex
tex = tex.replace('inset figures from the scans; plates not included', 'figures and plates as vector drawings traced from the 600-dpi scans, reference letters drawn in GFS Didot Italic')
# plates
PW, PH = 662.5, 825.8; K = 72 / 600
pages = []
for i in range(1, 12):
    J = json.load(open('/home/claude/plate/out_pl%dE/Fol_1872_pl%d_parts.json' % (i, i)))
    FX0, FY0, FX1, FY1 = J['frame_box_tif']; f = V + 'Fol_1872_pl%d.pdf' % i
    subprocess.run(['python3', V + 'svg2pdf.py', '/home/claude/plate/out_pl%dL/Fol_1872_pl%d_whole.svg' % (i, i), f], check=True, capture_output=True)
    tw, th = 5480 * K, 6850 * K          # the TIFF page, centred on the page
    x = (PW - tw) / 2 + FX0 * K; ytop = (PH - th) / 2 + FY0 * K; w = (FX1 - FX0) * K; h = (FY1 - FY0) * K
    pages.append(r'\clearpage\thispagestyle{empty}\def\thepage{Pl.\,%s}\pdfbookmark[0]{Plate %s}{plate%d}'
                 r'\AddToShipoutPictureFG*{\put(%.2fbp,%.2fbp){\includegraphics[width=%.2fbp,height=%.2fbp]{%s}}}\null' % (ROM[i - 1], ROM[i - 1], i, x, PH - ytop - h, w, h, f))
tex = tex.replace(r'\end{document}', '\n'.join(pages) + '\n\\end{document}')
tex = tex.replace(r'\usepackage[setpagesize=false', r'\usepackage{eso-pic}' + '\n' + r'\usepackage[setpagesize=false', 1)
open(T + 'fol_en_vec.tex', 'w').write(tex)
for run in range(2):
    r = subprocess.run(['xelatex', '-fmt=' + T + 'fmt/xelatex', '-interaction=nonstopmode', '-halt-on-error', 'fol_en_vec.tex'], cwd=T, capture_output=True, text=True)
    if r.returncode: print(r.stdout[-3000:]); raise SystemExit('xelatex failed')
print(open(T + 'fol_en_vec.log').read().count('Overfull'), 'overfull;', subprocess.run(['pdfinfo', T + 'fol_en_vec.pdf'], capture_output=True, text=True).stdout)
