"""Specimen of the font (LuaLaTeX): the scan next to the same lines set in the font, running text, the glyphs by source."""
import sys, subprocess, collections; sys.path.insert(0, '/home/claude/font'); import pipe
R = pipe.load('R1.pkl'); R.pop('_info'); OUT = '/home/claude/font/spec/'
def esc(s): return ''.join({'&': r'\&', '%': r'\%', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}', '\\': r'\textbackslash{}', '-': r'{-}', '‘': r'{‘}', '’': r'{’}', '“': r'{“}', '”': r'{”}', ',': r'{,}', '?': r'{?}', '!': r'{!}'}.get(c, c) for c in s)
def cell(k):
    r = R[k]; n = r['n']
    if k.endswith('.sc'): g = r'{\addfontfeature{Letters=UppercaseSmallCaps}' + esc(k[:-3]) + '}'
    elif k in ('ff', 'fi', 'fl', 'ffi'): g = esc(k)
    else: g = r'{\addfontfeature{Ligatures=NoCommon}' + esc(k) + '}'
    lab = (str(n) if n else '') if r['src'] != 'text+heads' else f"{r['parts'][0]}+{r['parts'][1]}"
    return r'\gl{' + g + '}{' + lab + '}'
def group(title, keys, note=''):
    keys = [k for k in keys if k in R]
    if not keys: return ''
    return r'\grp{' + title + '}{' + note + '}\n' + r'\noindent ' + '\n'.join(cell(k) for k in keys) + r'\par' + '\n'
txt = lambda k: R[k]['src'] == 'text'
low = [k for k in 'abcdefghijklmnopqrstuvwxyz' if k in R and txt(k)]; acc = [k for k in 'àâçèéêîïôùœ' if k in R and txt(k)]; lig = [k for k in ('ff', 'fi', 'fl', 'ffi') if k in R]
caps_t = [k for k in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if k in R and txt(k)]; caps_p = [k for k in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if k in R and R[k]['src'] == 'pooled']
punct = [k for k in '.,;:?’()-—' if k in R and R[k]['src'] in ('text', 'pooled')]; dig = list('0123456789'); sc_real = [k for k in R if k.endswith('.sc') and R[k]['src'] == 'heads+names']; sc_der = [k for k in R if k.endswith('.sc') and R[k]['src'] == 'derived']
der = [k for k in R if R[k]['src'] == 'derived' and not k.endswith('.sc')]
french = [("un Tunicier pendant quelques heures, on s’aperçoit que la sécrétion", 0, True), ("de l’endostyle est intermittente ; il faut à l’animal plus de temps pour", 0, True), ("digérer le contenu de son estomac qu’il ne lui en faut pour le remplir.", 0, False),
          ("Le troisième genre d’Appendiculaires diffère entièrement des deux", 1, True), ("premiers sous ce rapport. L’endostyle et les arcs vibratiles lui font dé-", 0, True), ("faut et l’eau se tamise à travers des rangées d’appendices ciliés. Le ré-", 0, True), ("sultat physiologique est le même. Je donnerai dans un autre chapitre", 0, True)]
def line(t, ind, just):
    body = esc(t).replace(' ', r'\hfil\penalty0\hskip 0.333em plus 1fil ' if False else ' ')
    if just: return r'\hbox to \meas{' + (r'\hskip 1em ' if ind else '') + body.replace(' ', r'\hskip 0.25em plus 1fill\relax ') + r'}'
    return r'\hbox to \meas{' + body + r'\hfil}'
tex = r'''\documentclass[a4paper,10pt]{article}
\usepackage[a4paper,margin=18mm,top=16mm,bottom=16mm]{geometry}
\usepackage{fontspec,graphicx,xcolor}
\newfontfamily\fol[Path=''' + OUT + r''',Extension=.otf,Ligatures={Common}]{Fol1872-Regular}
\setmainfont{DejaVu Sans}[Scale=0.8]
\newdimen\meas \meas=129.9mm
\newcommand\orig{\fol\fontsize{12.84pt}{15.79pt}\selectfont}
\newcommand\gl[2]{\leavevmode\hbox to 9.6mm{\hss\vbox{\hbox to 9.4mm{\hss\fol\fontsize{19pt}{20pt}\selectfont #1\hss}\vskip 0.8mm\hbox to 9.4mm{\hss\tiny\color{black!60}#2\hss}\vskip 1.3mm}\hss}\allowbreak}
\newcommand\grp[2]{\par\smallskip\noindent{\bfseries #1}\quad{\footnotesize #2}\par\vskip 1mm}
\pagestyle{empty}\parindent=0pt\frenchspacing
\begin{document}
{\Large\bfseries Fol 1872 Regular --- version 1.0}\par\smallskip
A typeface traced from the scans of H. Fol, \emph{Études sur les Appendiculaires du détroit de Messine} (pp. 445--499). Every outline is the contour of an average of
the printed instances of one sort, located on the pages with the help of the text layer. Labels and notes on this sheet are set in DejaVu Sans; everything else is set in the font.
\bigskip

{\bfseries 1. The print and the font at the size of the print}\quad{\footnotesize page 454, lines 17--23; scan at 600 dpi, shown at 100 \%}\par\medskip
\includegraphics[width=132.7mm,trim=0 0 0 6.5mm,clip]{''' + OUT + r'''scan_p454.png}\par\medskip
{\footnotesize The same lines set in the font at 12 Didot points (12.84 pt) on 15.79 pt, word spaces stretched to the measure of the print (129.9 mm):}\par\smallskip
\hskip 1.2mm\vbox{\orig\baselineskip=15.79pt ''' + '\n'.join(line(*l) + r'\par' for l in french) + r'''}
\bigskip

{\bfseries 2. Running text}\quad{\footnotesize 12.84 pt on 15.79 pt, measure 130 mm, justified by the typesetting program; small capitals by the feature \texttt{smcp}}\par\medskip
\hskip 1.2mm\parbox{130mm}{\orig\parindent=1em\hyphenpenalty=200
The Appendicularians are small pelagic Tunicates which keep for life the tail that the larvae of the Ascidians lose. They were seen first by {\addfontfeature{Letters=SmallCaps}Chamisso} and described
by {\addfontfeature{Letters=SmallCaps}Mertens}, {\addfontfeature{Letters=SmallCaps}Quoy} and {\addfontfeature{Letters=SmallCaps}Gaimard}; later {\addfontfeature{Letters=SmallCaps}Huxley}, {\addfontfeature{Letters=SmallCaps}Leuckart},
{\addfontfeature{Letters=SmallCaps}Vogt}, {\addfontfeature{Letters=SmallCaps}Gegenbaur} and {\addfontfeature{Letters=SmallCaps}Kowalewsky} examined their structure. What follows was written at Messina in the winter of 1869–1870.

When the animal is kept for a few hours, one finds that the endostyle works with pauses: it takes more time to digest the contents of the stomach than to fill it. How quickly a new “house” is built, and why
it is thrown off, I could not yet decide. Have they a heart? Yes; but in the smallest kinds it beats so weakly that it was long overlooked (Pl. III, fig. 6; Pl. X, fig. 1–4).

Je donnerai dans un autre chapitre la description de l’œuf\,; déjà l’on aperçoit que les différences entre ces genres sont très-grandes. Zwei Jahre später fand er sie bei Quimper wieder.
}
\newpage
{\bfseries 3. The glyphs by source}\quad{\footnotesize under each glyph: the number of printed instances that were averaged}\par
''' + group('Lower case, from the main text', low + lig) + group('Accented letters and œ, from the main text', acc) + group('Capitals, from the main text', caps_t) \
  + group('Capitals, pooled from all four text sizes', caps_p, 'instances of the smaller sizes enlarged to the main size; checked by eye') \
  + group('Figures', dig, 'main text + page numbers of the running heads') + group('Punctuation, from the main text', punct, 'the long dash: six instances of the main size, placed from the word boxes of the text layer') \
  + group('Small capitals', sc_real, 'running heads and author names') + group('Small capitals made from capitals', sc_der, 'reduced copies (0.704 high, 0.74 wide); no or too few instances') \
  + group('Other derived glyphs', der, 'W, w: two V, two v at the offset of the real letter · Y: enlarged small capital · accents and quotation marks: combined from existing glyphs') + r'''
\end{document}
'''
open(OUT + 'specimen.tex', 'w').write(tex)
r = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error', 'specimen.tex'], cwd=OUT, capture_output=True, text=True); print(r.stdout[-900:] if r.returncode else 'ok'); 
