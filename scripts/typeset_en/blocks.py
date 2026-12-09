# Fixed blocks of the English edition: preamble, title page, footnote with figures, key of the family. Executed inside entex.py.
import standins
FONTDIR = '/home/claude/repro/font/'; FOLFONT = '/home/claude/font_sel/';  STAND = '/home/claude/repro/stand/'; PORSON = '/usr/share/texlive/texmf-dist/fonts/opentype/public/gfsporson/'
def _fam(cmd, style):
    d = standins.STYLE[style]; opt = 'Path=%s,Extension=%s,Scale=%.4f' % (d['path'], d['ext'], standins.scale(style))
    if d['stretch'] != 1.0: opt += ',FakeStretch=%.3f' % d['stretch']
    return r'\newfontfamily%s[%s]{%s}' % (cmd, opt, d['file'])
SRC = inline('E58', chars(E['E58']), dict(names=False))                                    # reference of the memoir (first line of the translated text in the Word file)
PREAMBLE = r'''\documentclass[twoside]{article}
\usepackage{fontspec,graphicx}
\usepackage[paperwidth=662.5bp,paperheight=825.8bp,textwidth=368.5bp,inner=110bp,top=140bp,headheight=12bp,headsep=7.2bp,textheight=501.5bp,footskip=21.2bp]{geometry}
\usepackage{polyglossia}\setdefaultlanguage[variant=british]{english}
\usepackage{perpage}
\usepackage[setpagesize=false,hidelinks,pdfencoding=auto]{hyperref}
\hypersetup{pdftitle={Studies on the Appendicularians of the Strait of Messina},pdfauthor={Hermann Fol},pdfsubject={English translation of: Études sur les Appendiculaires du détroit de Messine. Mémoires de la Société de physique et d'histoire naturelle de Genève, 1872, tome XXI, 2me partie, pp. 445–499. Set with the font Fol 1872 Regular 1.0 in the manner of the original; inset figures from the scans; plates not included.},pdfcreator={XeLaTeX},pdfproducer={xdvipdfmx}}
\newfontfamily\fol[Path=''' + FOLFONT + r''',Extension=.otf,Ligatures={Common}]{Fol1872-Regular}
\newfontfamily\folsc[Path=''' + FOLFONT + r''',Extension=.otf,Letters=SmallCaps]{Fol1872-Regular}
\newfontfamily\folcc[Path=''' + FOLFONT + r''',Extension=.otf,Letters=UppercaseSmallCaps]{Fol1872-Regular}
''' + '\n'.join(_fam(c, s) for c, s in ((r'\fit', 'i'), (r'\fbi', 'B'), (r'\fbf', 'b'), (r'\frm', 'x'), (r'\fgr', 'g'))) + r'''
\XeTeXgenerateactualtext=0 % no ActualText: it breaks the drawing of text selections in Poppler (Evince); the font maps each glyph to one character instead
\input{macros.tex}
\MakePerPage{footnote}
\begin{document}
\fol\szXII\pagestyle{fol}
\hyphenation{Oiko-pleura Fri-til-laria Ko-wa-lew-skia Ap-pen-di-cu-laria Ap-pen-di-cu-la-rian Ap-pen-di-cu-la-rians co-pho-cerca fusi-for-mis ru-fes-cens me-ga-chile ha-plo-stoma ur-ti-cans Do-lio-lum Pyro-soma Phal-lu-sia Cla-ve-lina Ge-gen-baur Ko-wa-lew-sky Tuni-cate Tuni-cates As-ci-dian As-ci-dians endo-style endo-derm ecto-derm oeso-pha-gus} % after the language is set: exceptions belong to the current language
'''
# ---- title page: the display lines of the print, in capitals of Fol 1872 at the heights of the print and with its proportions (wide and
# condensed faces are imitated by horizontal scaling, as in the French re-typeset). Baselines in bp below the top of the text area.
def _w(t, size): return standins.run_width(t, 'r') * size
_f0 = 100.86 / _w('ÉTUDES', 16.372)                                              # wide face of the first line
_f1 = (11.36 + 11.48) / (_w('SUR', 6.270) + _w('LES', 6.270))
_f2 = (151.44 + 23.13 + 69.41 + 22.19 + 69.10) / sum(_w(x, 22.293) for x in ('APPENDICULAIRES', 'DU', 'DÉTROIT', 'DE', 'MESSINE'))
_f3 = 11.78 / _w('PAR', 5.225)
_f4 = (14.76 + 69.06 + 26.71) / (_w('M.', 12.888) + _w('HERMANN', 12.888) + _w('FOL', 12.888))
_t2 = ['APPENDICULARIANS', 'OF', 'THE', 'STRAIT', 'OF', 'MESSINA']
_s2 = 22.293; _g2 = 8.24
_k = 368.2 / (sum(_w(x, _s2) for x in _t2) * _f2 + _g2 * (len(_t2) - 1)); _s2 *= _k; _g2 *= _k    # brought to the measure, as in the print
def _line(y, tex): return r'\vbox to 0pt{\kern%.2fbp\hbox to\hsize{\hss\smash{%s}\hss}\vss}\nointerlineskip' % (y, tex)
def _sc(f, size, words, gap):
    return (r'{\fol\fontsize{%.3fbp}{%.3fbp}\selectfont ' % (size, size)) + (r'\hskip %.2fbp ' % gap).join(r'\scalebox{%.4f}[1]{%s}' % (f, w) for w in words) + '}'
TITLE = (r'\thispagestyle{first}\enlargethispage{-10.8bp}\vbox to 190.17bp{\parindent=0pt\offinterlineskip' + '\n'
    + _line(44.0, _sc(_f0, 16.372, ['STUDIES'], 0) + r'\rlap{\kern1.5bp\raisebox{6.5bp}{\frm\fontsize{10bp}{10bp}\selectfont *}}') + '\n'
    + _line(63.3, _sc(_f1, 6.270, ['ON', 'THE'], 5.54)) + '\n'
    + _line(95.2, _sc(_f2, _s2, _t2, _g2)) + '\n'
    + _line(114.1, _sc(_f3, 5.225, ['BY'], 0)) + '\n'
    + _line(134.7, _sc(_f4, 12.888, [r'M{\folcc R}', 'HERMANN', 'FOL'], 7.15)) + '\n'
    + _line(151.5, r'{\fol\fontsize{7.022bp}{7.022bp}\selectfont Doctor of Medicine}') + '\n'
    + r'\vbox to 0pt{\kern 167.9bp\hbox to\hsize{\hss\includegraphics[width=165.6bp,height=8.16bp]{img/p01_f0.png}\hss}\vss}\vss}' + '\n'
    # footnote to the title (December 2026): what the reader holds, and where the notes are
    + r'\insert\footins{\fnsetup\interlinepenalty=10000 \noindent\vrule height7.43bp depth0pt width0pt\hskip9.5bp{\frm *}\kern0.3em Translated from the French. Notes on the text and on this edition are at the end of the document.\vrule height0pt depth3.19bp width0pt\par}' + '\n')
# ---- footnote 3 with figures 1-3 (p. 450 of the print): two regions cut out of the note, the first beside figures 1 and 2 and their
# common legend, the second beside figure 3. FN3K = full lines before the first region (what fits under the text of the page of the call).
FN3K = 2
def fnotefig():
    d1, d2, d3 = figdata(6, 0), figdata(6, 1), figdata(6, 2)
    def lab(n, xc): return r'\hbox to 0pt{\kern%.2fbp\hbox to 0pt{\hss\smash{%s}\hss}\hss}' % (xc, label_tex(n))
    up12 = (r'\kern 8.4bp\hbox to 252bp{' + lab(1, 75.4) + lab(2, 202.3) + r'\hss}\nointerlineskip'
            + r'\kern 4.8bp\hbox to 252bp{\includegraphics[width=%.2fbp]{img/%s}\hss}\nointerlineskip' % (d1['w'], d1['file'])
            + r'\kern-%.2fbp\kern 6.5bp\hbox to 252bp{\kern 134.6bp\includegraphics[width=%.2fbp]{img/%s}\hss}' % (d1['h'], d2['w'], d2['file']))
    up3 = (r'\kern 6.2bp\hbox to 147bp{' + lab(3, 76.0) + r'\hss}\nointerlineskip'
           + r'\kern 15.6bp\hbox to 147bp{\kern 1.5bp\includegraphics[width=%.2fbp]{img/%s}\hss}' % (d3['w'], d3['file']))
    small = r'\szVII\baselineskip=9.6bp'
    leg12 = legend_tex('E87', r'^', size=small, strut='5.6bp'); leg3 = legend_tex('E88', r'Fig\.\s3\.\s*', size=small, strut='5.6bp')
    p1 = inline('fn3', chars(FN['3'][0]), dict(foot=True)); p2 = inline('E86', chars(E['E86']), dict(foot=True))
    enl = r'\enlargethispage{22.2bp}' if LAYOUT.get('fn3_enlarge') else ''      # one line of the note under a call on the last line, as on p. 449 of the print
    return (r'\newcommand\fnotefig{' + enl + r'\pos{fn3}\stepcounter{footnote}\kern0.1em\supr{\thefootnote}\insert\footins{\fnsetup\tolerance=6000\emergencystretch=2.5em\hyphenpenalty=5\exhyphenpenalty=5\relax' + '\n'
            + r'\cutfig{101}{%d}{267.3bp}{101.2bp}{0bp}{%s}{227.2bp}{252bp}{%s}' % (FN3K, up12, leg12) + '\n'
            + r'\cutfig{102}{0}{154.7bp}{213.8bp}{0bp}{%s}{163.6bp}{147bp}{%s}' % (up3, leg3) + '\n'
            + r'\linedpar{\noindent\vrule height7.43bp depth0pt width0pt\hskip9.5bp\supr{\thefootnote}\kern0.3em ' + p1 + '}%\n'
            + r'\linedpar{\noindent\hskip9.5bp ' + p2 + r'\vrule height0pt depth3.19bp width0pt}\flushcut}}' + '\n')
PREAMBLE = PREAMBLE.replace(r'\begin{document}', fnotefig() + (r'\def\sourceline{' + SRC + '}' if OPT['source_line'] else '') + '\n' + r'\begin{document}')
# ---- key of the family (p. 492): three columns joined by braces cut from the scan. Positions in bp from the top left of the block.
def _key():
    A = text_of(chars(E['E244'])).strip()
    m = re.match(r'(\w+) (of the) (\w+\.)$', A); a1, a2, a3 = m.groups()
    b1 = inline('E246', chars(E['E246']), dict(italic=True, names=False)); b2 = inline('E248', chars(E['E248']), dict(italic=True, names=False))
    g = [inline(k, chars(E[k]), dict(italic=True, names=False)) for k in ('E250', 'E253', 'E256')]
    c1 = inline('E251', chars(E['E251']), dict(names=False)); c2 = inline('E254', chars(E['E254']), dict(names=False))
    colB = r'\szIX\baselineskip=12.7bp\lineskiplimit=-\maxdimen\parindent=0pt\tolerance=4000\emergencystretch=2em\hyphenpenalty=20 '
    colC = r'\szIX\baselineskip=9.8bp\lineskiplimit=-\maxdimen\parindent=0pt\tolerance=3000\emergencystretch=1.5em '
    H = KEYGEO['H']
    def put(x, y, tex): return r'\put(%.1f,%.1f){%s}' % (x, H - y, tex)
    s = r'\par\nobreak\dimen0=\prevdepth\nointerlineskip\vskip\dimexpr 15.2bp-\dimen0\relax minus 3bp\noindent{\unitlength=1bp\begin{picture}(368.5,%.1f)' % H + '\n'
    s += put(37, KEYGEO['fam'], r'\makebox(0,0)[b]{\szIX %s}' % a1) + put(37, KEYGEO['fam'] + 12, r'\makebox(0,0)[b]{\szIX %s}' % a2) + put(37, KEYGEO['fam'] + 24, r'\makebox(0,0)[b]{\szIX %s}' % a3) + '\n'
    s += put(75.6, KEYGEO['big'][1], r'\includegraphics[width=6.0bp,height=%.1fbp]{img/p48_f1.png}' % (KEYGEO['big'][1] - KEYGEO['big'][0])) + '\n'
    s += put(85.3, KEYGEO['t1'], r'\parbox[t]{93.3bp}{%s\hskip 5bp %s}' % (colB, b1)) + put(85.3, KEYGEO['t2'], r'\parbox[t]{93.3bp}{%s\hskip 5bp %s}' % (colB, b2)) + '\n'
    s += put(182.8, KEYGEO['br1'][1], r'\includegraphics[width=4.8bp,height=%.1fbp]{img/p48_f0.png}' % (KEYGEO['br1'][1] - KEYGEO['br1'][0]))
    s += put(182.1, KEYGEO['br2'][1], r'\includegraphics[width=6.0bp,height=%.1fbp]{img/p48_f2.png}' % (KEYGEO['br2'][1] - KEYGEO['br2'][0])) + '\n'
    s += put(279.5, KEYGEO['g1'], r'\makebox(0,0)[b]{\szIX %s}' % g[0]) + put(192.0, KEYGEO['g1'] + 12.7, r'\parbox[t]{175bp}{%s\hskip 5bp %s}' % (colC, c1)) + '\n'
    s += put(279.5, KEYGEO['g2'], r'\makebox(0,0)[b]{\szIX %s}' % g[1]) + put(192.0, KEYGEO['g2'] + 12.4, r'\parbox[t]{175bp}{%s\hskip 5bp %s}' % (colC, c2)) + '\n'
    s += put(279.5, KEYGEO['g3'], r'\makebox(0,0)[b]{\szIX %s}' % g[2]) + '\n'
    return s + r'\end{picture}}\par\prevdepth=0pt ' + '\n'
# baselines and brace extents, bp below the top of the block (print: tribe lines 18.6-69.5 and 104.3-155.2, braces 0-87.5 and 99-156.3)
KEYGEO = dict(H=170.0, fam=75.0, big=(2.8, 169.5), t1=18.6, t2=104.3, br1=(0.0, 87.5), br2=(99.0, 169.5), g1=8.6, g2=52.8, g3=137.0)
KEY = _key()
