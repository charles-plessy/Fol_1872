"""Write the pages as a XeLaTeX file: every segment of every line is a box of the measured width at the measured place; the spaces
between its words stretch equally. Figures are placed as images, rules as rules."""
FOLFONT = '/home/claude/font_sel/'   # Fol 1872 Regular with one Unicode value per glyph (font_sel/fixfont.py)
import sys, pickle, subprocess, collections, numpy as np
sys.path.insert(0, '/home/claude/font'); sys.path.insert(0, '/home/claude/repro'); import ink, lay
import layout as layout_mod, re, standins, fmetrics
ORD = re.compile(r'^(\d+)(me|mes|er|re)([.,;:)]*)$')
from fontTools.ttLib import TTFont
D = '/home/claude/repro/'
SPECIAL = {'&': r'\&', '%': r'\%', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}', '\\': r'\textbackslash{}', '$': r'\$',
           '-': '{-}', '‐': '{‐}', '’': '{’}', '‘': '{‘}', ',': '{,}', '?': '{?}', '!': '{!}', '`': '{`}', "'": "{'}", '<': '{<}', '>': '{>}', '«': '«', '»': '»'}
NO2010 = {k for k, d in standins.STYLE.items() if 0x2010 not in TTFont(d['path'] + d['file'] + d['ext']).getBestCmap()}     # stand-in fonts without the Unicode hyphen
def esc(t, st='r'): return ''.join(SPECIAL.get('-' if (c == '‐' and st in NO2010) else c, c) for c in t)
FONT = {'r': r'\fol', 's': r'\folsc', 'S': r'\folcc', 'i': r'\fit', 'b': r'\fbf', 'B': r'\fbi', 'g': r'\fgr', 'x': r'\frm'}
def char_tex(c, st):
    if c == '\xa0': return r'\tsp{}'
    if c == ' ': return r'\isp{}'
    if st == 'u': return r'\supr{' + {'¹': '1', '²': '2'}.get(c, c) + '}'
    if c == '′': return r'{\frm ′}'
    if st == 'r': return esc(c)
    return '{' + FONT[st] + ' ' + esc(c, st) + '}'
def word_tex(chars, spread=False):
    """TeX of a word. With spread, the glyphs are separated by stretchable space (letter-spaced setting)."""
    if spread:
        parts = [char_tex(c, st) for c, st in chars if c not in '\xa0 ']; return r'\hfil '.join(parts)
    out = []; i = 0
    while i < len(chars):
        c, st = chars[i]
        if c in '\xa0 ′' or st in ('u',): out.append(char_tex(c, st)); i += 1; continue
        j = i
        while j < len(chars) and chars[j][1] == st and chars[j][0] not in '\xa0 ′': j += 1
        t = esc(''.join(ch for ch, _ in chars[i:j]), st); out.append(t if st == 'r' else '{' + FONT[st] + ' ' + t + '}'); i = j
    return ''.join(out)
def cap_height(P, l, s):
    """Typical height of the capitals of a line above its baseline, page px."""
    Dk = ink.dark(P['pno']); hs = []
    for w in l['words']:
        yb = ink.base_at(l, (w['x0'] + w['x1']) / 2); top = int(yb - 2.6 * max(l['asc'], 10 * s)); c = np.asarray(Dk[max(0, top):int(yb), int(w['x0']):int(w['x1']) + 1], np.float32) > 0.3
        for col in c.T:
            idx = np.nonzero(col)[0]
            if len(idx): hs.append(len(col) - idx[0])
    return float(np.percentile(hs, 55)) if hs else None
def build(layout, pages=None, out='repro'):
    L2 = {P['pno']: P for P in lay.layers()}; tex = []; stats = collections.Counter()
    for pno in sorted(layout):
        if pages and pno not in pages: continue
        pg = layout[pno]; pt = pg['pt']; W, H = pg['mb'][2], pg['mb'][3]; P = L2[pno]; s = ink.scale(pno)
        tex.append(('\\clearpage' if tex else '') + f'\\pdfpagewidth={W:.3f}bp\\pdfpageheight={H:.3f}bp\\noindent\\begin{{picture}}(0,0)%  page {pg["printed"]}')
        for f in pg['figs']:
            if f['kind'] == 'figure': tex.append(f"\\put({f['x0'] * pt:.2f},{-(f['y0'] + f['h']) * pt:.2f}){{\\includegraphics[width={f['w'] * pt:.2f}bp,height={f['h'] * pt:.2f}bp]{{img/{f['file']}}}}}%")
            else: t = max(0.3, f['t'] * pt); tex.append(f"\\put({f['x0'] * pt:.2f},{-f['y'] * pt - t / 2:.2f}){{\\rule{{{(f['x1'] - f['x0']) * pt:.2f}bp}}{{{t:.2f}bp}}}}%")
        for l in sorted(pg['lines'], key=lambda q: q['role'] in ('legend', 'fignum')):          # figure captions after the running text, as in the text layer of the scan
            size = l['size']; role = l['role']
            title = any(w['ws'].get('form') == 'display' for w in l['words'])                  # display lines: capitals of the font fitted in height and width
            if title:
                ch = cap_height(P, P['lines'][l['li']], s); size = (ch / s) / 0.689 if ch else size
            if role == 'fignum':                                                              # the size of a figure number follows from its width
                w = l['words'][0]; nat = standins.natural(list(w['ws']['chars'])); size = (w['x1'] - w['x0'] + 2.0) / max(nat or 0.1, 0.1)
            fs = size * pt; FW = lambda t: fmetrics.width(t)[0] / 1000.0 * fs
            for sg in l['segs']:
                ws_tex = []; seps = []; wid = []; glued = []                                   # TeX of each word, old-style separators, width as set (bp), fixed join to the word before
                for j_, w in enumerate(sg['words']):
                    chars = list(w['ws']['chars']); wb = (w['b'] - w['a']) * pt; wi_ = w['key'][2]; before = sg['words'][j_ - 1]['text'] if j_ else ''
                    if title: chars = [(c.upper() if st == 'r' else c, st) for c, st in chars]
                    mo = ORD.match(w['text']); nat = standins.natural(chars); nat = None if nat is None else nat * fs
                    if mo:                                                                     # 2me, 1er: the ending is a raised superior
                        ws_tex.append(mo.group(1) + r'\supr{' + mo.group(2) + '}' + esc(mo.group(3))); seps.append(r'\wsp '); glued.append(False)
                        wid.append(FW(mo.group(1)) + 0.62 * FW(mo.group(2)) + (FW(mo.group(3)) if mo.group(3) else 0.0)); continue
                    if w['text'].startswith('mm') and (before[-1:].isdigit() or before[-1:] == '½'):      # the unit after a number is printed as a raised superior close to it (all 52 cases)
                        rest = [(c, st) for c, st in chars[2:]]; close = True; nr = standins.natural(rest) if rest else 0.0
                        ws_tex.append(r'\supr{mm}' + word_tex(rest)); seps.append(r'\nsp ' if close else r'\wsp '); glued.append(close); wid.append(None if nr is None else 0.62 * FW('mm') + nr * fs); continue
                    seps.append(r'\wsp '); glued.append(False); nstyled = sum(1 for c, st in chars if st in 'ibB' and c.isalpha())
                    if w['ws']['sc']:
                        t = f"{{\\def\\cw{{{wi_}}}\\spread{{{wb:.2f}bp}}{{{word_tex(chars)}}}{{{word_tex(chars, True)}}}}}"; stats['small-capital words'] += 1
                        wid.append(None if nat is None else (wb if (nat < 0.985 * wb or nat > 1.03 * wb) else nat))
                    elif title or nstyled >= 3: t = f"{{\\def\\cw{{{wi_}}}\\fitw{{{wb:.2f}bp}}{{{word_tex(chars)}}}}}"; stats['fitted words'] += 1; wid.append(wb)
                    else: t = word_tex(chars); wid.append(nat)
                    ws_tex.append(t)
                Wd = (sg['b'] - sg['a']) * pt; x = sg['a'] * pt; y = l['y'] * pt; n = len(sg['words']); ident = f"\\def\\cur{{{pno}:{l['li']}}}"; body = None
                if l.get('leader'):
                    k = next(i for i, w in enumerate(sg['words']) if layout_mod.LEADER.match(w['text'])); body = r'\fsp '.join(ws_tex[:k]) + r'\ldr ' + r'\fsp '.join(ws_tex[k + 1:]); mode = 'seg'
                elif n > 1 and not l.get('track') and all(v is not None for v in wid):
                    # the spaces of the print: each gap as measured between the bodies of the words, all of them corrected by the same amount so that the line
                    # has its measured length (the words set in the font differ a little in width from the printed ones)
                    gmin = 0.20 * fs;                                                          # no space of the print is thinner than a fifth of an em
                    G = [None if glued[j + 1] else (sg['words'][j + 1]['a'] - sg['words'][j]['b']) * pt for j in range(n - 1)]
                    free = [j for j in range(n - 1) if G[j] is not None]; total = Wd - sum(wid) - 0.04 * fs * (n - 1 - len(free))
                    if free and total >= gmin * len(free):
                        lo, hi = -2000.0, 2000.0
                        for _ in range(60):
                            lam = (lo + hi) / 2
                            if sum(max(gmin, G[j] + lam) for j in free) > total: hi = lam
                            else: lo = lam
                        g = {j: max(gmin, G[j] + lam) for j in free}; stats['segments with measured spaces'] += 1; stats['space correction, sum of |bp|'] += abs(lam); mode = 'segx'
                        body = ws_tex[0] + ''.join((r'\nsp ' if G[j] is None else f'\\gsp{{{g[j]:.2f}bp}}') + ws_tex[j + 1] for j in range(n - 1))
                if body is None:
                    body = ''.join((seps[i] if i else '') + ws_tex[i] for i in range(n)); mode = 'seg'
                    if l.get('track'): body = '{\\addfontfeature{LetterSpace=%.1f}%s}' % (l['track'] * 45.0, body)
                if n == 1: tex.append(f"{ident}\\put({x:.2f},{-y:.2f}){{\\fs{{{fs:.3f}}}\\one{sg.get('anchor', 'l')}{{{Wd:.2f}bp}}{{{body}}}}}%")
                else: tex.append(f"{ident}\\put({x:.2f},{-y:.2f}){{\\fs{{{fs:.3f}}}\\{mode}{{{Wd:.2f}bp}}{{{body}}}}}%")
                stats['segments'] += 1
        tex.append('\\end{picture}%')
    pre = r'''\documentclass{article}
\usepackage{fontspec,graphicx}
\usepackage[setpagesize=false,hidelinks,pdfencoding=auto]{hyperref}
\hypersetup{pdftitle={Études sur les Appendiculaires du détroit de Messine},pdfauthor={Hermann Fol},pdfsubject={Pages 445–499 of tome XXI, 2me partie. Text set again with the font Fol 1872 Regular 1.0, line for line; inset figures from the scans; plates not included.},pdfcreator={XeLaTeX},pdfproducer={xdvipdfmx}}
\usepackage[paperwidth=667.2bp,paperheight=829.92bp,margin=0bp,nohead,nofoot]{geometry}
\newfontfamily\fol[Path=''' + FOLFONT + r''',Extension=.otf,Ligatures={Common}]{Fol1872-Regular}
\newfontfamily\folsc[Path=''' + FOLFONT + r''',Extension=.otf,Letters=SmallCaps]{Fol1872-Regular}
\newfontfamily\folcc[Path=''' + FOLFONT + r''',Extension=.otf,Letters=UppercaseSmallCaps]{Fol1872-Regular}
''' + ''.join(r'\newfontfamily\%s[Path=%s,Extension=%s,Scale=%.4f%s]{%s}' % (name, standins.STYLE[k]['path'], standins.STYLE[k]['ext'], standins.scale(k), (',FakeStretch=%.3f' % standins.stretch(k)) if standins.stretch(k) != 1 else '', standins.STYLE[k]['file']) + '\n' for name, k in (('fit', 'i'), ('fbi', 'B'), ('fbf', 'b'), ('frm', 'x'), ('fgr', 'g'))) + r'''\XeTeXgenerateactualtext=0 % no ActualText: it breaks the drawing of text selections in Poppler (Evince); the font maps each glyph to one character instead
\pagestyle{empty}\parindent=0pt\topskip=0pt\parskip=0pt\unitlength=1bp\frenchspacing\lineskiplimit=-\maxdimen
\newcommand\fs[1]{\fol\fontsize{#1bp}{#1bp}\selectfont}
\newcommand\wsp{\hskip 0.2em plus 1fil\relax}
\newcommand\gsp[1]{\hskip #1 plus 1fil minus 1fil\relax}
\newcommand\tsp{\kern 0.125em\relax}
\newcommand\fsp{\hskip 0.30em\relax}
\newcommand\nsp{\kern 0.04em\relax}
\newcommand\ldr{\hskip 0.25em\leaders\hbox to 0.47em{\hss.\hss}\hfill\hskip 0.25em\relax}
\newcommand\isp{\kern 0.28em\relax}
\newcommand\supr[1]{\raisebox{0.36em}{\scalebox{0.62}{#1}}}
\newbox\wbx\newbox\sbx\newdimen\wlim\def\cw{-}
% a word brought to a given width when its natural width differs by more than 4 per cent
\newcommand\fitw[2]{\setbox\wbx\hbox{#2}\wlim=#1\relax\ifdim\wd\wbx>1.04\wlim\typeout{FITW \cur:\cw\space \the\wd\wbx\space to \the\wlim}\resizebox{\wlim}{\height}{\box\wbx}\else\ifdim\wd\wbx<0.96\wlim\typeout{FITW \cur:\cw\space \the\wd\wbx\space to \the\wlim}\resizebox{\wlim}{\height}{\box\wbx}\else\hbox to \wlim{\hss\box\wbx\hss}\fi\fi}
% small capitals: letter-spaced to the measured width when that is wider, narrowed when it is narrower by more than 3 per cent
\newcommand\spread[3]{\setbox\wbx\hbox{#2}\wlim=#1\relax\ifdim\wd\wbx<0.985\wlim\typeout{SPREAD \cur:\cw\space \the\wd\wbx\space to \the\wlim}\hbox to \wlim{#3}\else\ifdim\wd\wbx>1.03\wlim\typeout{SPREAD \cur:\cw\space \the\wd\wbx\space to \the\wlim}\resizebox{\wlim}{\height}{\box\wbx}\else\box\wbx\fi\fi}
% a segment of a line: the spaces stretch to the measured width; if the words do not fit even with narrow spaces, the segment is narrowed
\newcommand\seg[2]{\setbox\sbx\hbox{#2}\ifdim\wd\sbx>#1\relax\typeout{NARROWED \cur\space \the\wd\sbx\space to #1}\resizebox{#1}{\height}{\box\sbx}\else\hbox to #1{#2}\fi}
% a segment whose spaces are given: set at its natural width first (to report a wrong forecast of the widths), then to the measured width
\newdimen\sdiff
\newcommand\segx[2]{\setbox\sbx\hbox{#2}\sdiff=\wd\sbx\advance\sdiff by -#1\relax\ifdim\sdiff<0pt\sdiff=-\sdiff\fi\ifdim\sdiff>0.6bp\typeout{SEGDIFF \cur\space \the\wd\sbx\space to #1}\fi\hbox to #1{\unhbox\sbx}}
\newcommand\onex[3]{\setbox\sbx\hbox{#2}\wlim=#1\relax\ifdim\wd\sbx>1.10\wlim\typeout{NARROWED1 \cur\space \the\wd\sbx\space to #1}\resizebox{\wlim}{\height}{\box\sbx}\else\hbox to \wlim{#3}\fi}
\newcommand\onel[2]{\onex{#1}{#2}{\box\sbx\hss}}
\newcommand\oner[2]{\onex{#1}{#2}{\hss\box\sbx}}
\newcommand\onec[2]{\onex{#1}{#2}{\hss\box\sbx\hss}}
\begin{document}
'''
    open(D + out + '.tex', 'w').write(pre + '\n'.join(tex) + '\n\\end{document}\n'); return stats
def compile(out='repro'):
    r = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error', out + '.tex'], cwd=D, capture_output=True, text=True); log = open(D + out + '.log', errors='replace').read()
    return r.returncode, log
if __name__ == '__main__':
    layout = pickle.load(open(D + 'layout.pkl', 'rb')); pages = [int(a) for a in sys.argv[1:]] or None; st = build(layout, pages); print(dict(st)); rc, log = compile()
    print('xelatex', rc, '| narrowed segments:', log.count('NARROWED '), '| narrowed single words:', log.count('NARROWED1'), '| missing characters:', log.count('Missing character'), '| segments whose width was forecast wrongly by more than 0.6 bp:', log.count('SEGDIFF'))
    if rc: print(log[-1500:])
    for ln in log.split('\n'):
        if 'Missing character' in ln or ln.startswith('NARROWED') or ln.startswith('SEGDIFF'): print('  ', ln[:150])
    import re as _re; fits = [(m.group(1), m.group(2), float(m.group(3)) / float(m.group(4))) for m in _re.finditer(r'(FITW|SPREAD) (\d+:\d+:\d+) ([\d.]+)pt to ([\d.]+)pt', log)]; pickle.dump(fits, open(D + 'fits.pkl', 'wb'))
