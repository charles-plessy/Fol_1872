"""mknotes.py: pages of notes to append to the PDF files: a section on the PDF file itself, then the notes at the head of the
Word document from which its text comes (paragraphs with their italics and superscripts). Set in GFS Didot (OFL) with XeLaTeX.
appendnotes() adds the pages at the end of a PDF file, with a bookmark."""
import sys, json, subprocess, os, re, pikepdf
H = '/home/claude/notes/'
def esc(s):
    s = s.replace('\\', r'\textbackslash{}')
    for a, b in (('&', r'\&'), ('%', r'\%'), ('$', r'\$'), ('#', r'\#'), ('_', r'\_'), ('{', r'\{'), ('}', r'\}'), ('~', r'\textasciitilde{}'), ('^', r'\textasciicircum{}')):
        s = s.replace(a, b)
    s = s.replace(' ', '~').replace('\t', ' ').replace('→', r'{\arr →}')
    s = s.replace('\\textbackslash\\{\\}', r'\textbackslash{}')
    return s
def runs_tex(runs):
    out = ''
    for r in runs:
        t = esc(r.get('t', ''))
        if not t: continue
        if r.get('sup'): t = r'\textsuperscript{%s}' % t
        if r.get('i'): t = r'\textit{%s}' % t
        if r.get('b'): t = r'\textbf{%s}' % t
        out += t
    return out.strip()
REPO = '/home/claude/fol_1872/'
NOTE_FILES = {'en': ['README.md', 'text/en/README.md'], 'fr': ['README.md', 'text/fr/README.md', 'text/original/README.md']}
_NOTES = {}
def note(lang, prefix):
    """The paragraph of the notes (README.md and the README.md files of the texts of the language, Markdown) that starts with prefix, as TeX;
    an item of a list starts with an em dash, as in the Word documents the notes come from."""
    if lang not in _NOTES:
        sys.path.insert(0, REPO + 'scripts/text'); import mdtext
        _NOTES[lang] = [p for f in NOTE_FILES[lang] for p in mdtext.read_md(REPO + f, lenient=True)['paras']]
    hits = [p for p in _NOTES[lang] if ''.join(r.get('t', '') for r in p['runs']).startswith(prefix)]
    assert len(hits) == 1, (lang, prefix, len(hits))
    t = runs_tex(hits[0]['runs'])
    return '— ' + t if hits[0]['kind'] == 'item' else t
def doc_paras(path, skip_sections=()):
    """Paragraphs of the notes at the head of a parsed Word document, up to the reference of the memoir: [('head'|'item'|'par', tex)]."""
    P = json.load(open(path))['paras']; out = []; skipping = False
    for p in P:
        t = ''.join(r.get('t', '') for r in p['runs']).strip()
        if t.startswith('Mémoires de la Société'): break
        if not t or set(t) <= set('—'): continue
        head = t.startswith('About ')
        if head: skipping = any(t.startswith(s) for s in skip_sections)
        if skipping: continue
        out.append(('head' if head else 'item' if t.startswith('—') else 'sig' if t.startswith('Charles Plessy') else 'par', runs_tex(p['runs'])))
    return out
PRE = r'''\documentclass{article}
\usepackage[paperwidth=%(pw)sbp,paperheight=%(ph)sbp,textwidth=%(tw)sbp,top=%(top)sbp,textheight=%(th)sbp,hmarginratio=1:1,nohead,nofoot]{geometry}
\usepackage{fontspec}\setmainfont{GFS Didot}[ItalicFont=GFSDidotItalic.otf,BoldFont=GFSDidotBold.otf,BoldItalicFont=GFSDidotBoldItalic.otf,Path=/usr/share/fonts/opentype/didot/,Extension=,UprightFont=GFSDidot.otf]
\newfontfamily\arr{DejaVu Serif}
\pagestyle{empty}\frenchspacing\parindent=0pt\parskip=4.5bp plus 1bp\tolerance=3000\emergencystretch=2em
\begin{document}\fontsize{9.5bp}{12.2bp}\selectfont
'''
def build(name, sections, pw, ph):
    """sections: list of (heading or None, [('head'|'item'|'par', tex)])."""
    tw = round(min(368.5, 0.58 * pw), 1); top = round(0.16 * ph, 1); th = round(0.70 * ph, 1)
    body = []
    for kind, tex in sections:
        if kind == 'head': body.append(r'\par\addvspace{10bp}{\centering\bfseries %s\par}\nobreak\vskip 3bp' % tex)
        elif kind == 'title': body.append(r'{\centering\fontsize{13bp}{16bp}\selectfont\bfseries %s\par}\vskip 10bp' % tex)
        elif kind == 'sig': body.append(r'{\raggedleft %s\par}' % tex)
        else: body.append(r'%s\par' % tex)
    src = PRE % dict(pw=pw, ph=ph, tw=tw, top=top, th=th) + '\n'.join(body) + '\n\\end{document}\n'
    open(H + name + '.tex', 'w').write(src)
    for _ in range(1):
        r = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error', name + '.tex'], cwd=H, capture_output=True, text=True)
        if r.returncode: print(r.stdout[-2500:]); raise SystemExit('xelatex failed: ' + name)
    log = open(H + name + '.log').read()
    miss = re.findall(r'Missing character: There is no (.) ', log)
    print(name, subprocess.run(['pdfinfo', H + name + '.pdf'], capture_output=True, text=True).stdout.split('Pages:')[1].split()[0], 'pages; missing characters:', sorted(set(miss)))
    return H + name + '.pdf'
def appendnotes(src, notes, out, title='Notes'):
    pdf = pikepdf.open(src); n0 = len(pdf.pages); add = pikepdf.open(notes)
    pdf.pages.extend(add.pages)
    with pdf.open_outline() as ol:
        ol.root.append(pikepdf.OutlineItem(title, n0))
    if '/PageLabels' in pdf.Root:                                    # a label range of its own for the pages of notes
        nums = list(pdf.Root.PageLabels.Nums); nums += [n0, pikepdf.Dictionary(S=pikepdf.Name.D, P=pikepdf.String('Notes '), St=1)]
        pdf.Root.PageLabels.Nums = pikepdf.Array(nums)
    pdf.save(out); return n0, len(pdf.pages)
