"""original_md.py layout.pkl out.md: the text of pages 445-499 as printed, in Markdown, page by page and line by line.

Input: the layout data of the French re-typeset (scripts/typeset_fr/, file layout.pkl), which holds, for every printed line, its role
(running head, body, footnote, figure number, legend, signature), its words with their positions in the scan, and the style of every
character as found in the print (r roman, i italic, b bold slab serif, B bold italic, s/S small capitals, g Greek, x other sign,
u superior). The words are those of the text layer of Fol_1872_FR_OCR.pdf (November 2026).

Output conventions (see text/original/README.md):
- each page starts with a comment giving its number and its running head; the signature line is a comment too;
- each printed line is one line of the file; a line indented relative to the line above starts a paragraph; a paragraph that runs
  over a page break is split there; centred lines, lines with leaders and rows of the key of p. 492 are paragraphs of their own;
- order within a page: body, footnotes, then for each figure its drawing (a link to the SVG file in figures/), its number and
  its legend (the order of the text layer);
- styles: *italic*, **bold**, ***bold italic***, [small capitals]{.smallcaps}, ^superior^; Greek letters and other signs as text.
"""
import pickle, re, sys
sys.path.insert(0, '/home/claude/fol_1872/scripts/text')
from mdtext import esc

STY = {'r': '', 'g': '', 'x': '', 'i': 'i', 'b': 'b', 'B': 'B', 's': 'sc', 'S': 'sc', 'u': 'sup'}


def runs_of_word(w):
    chars = list(w['ws']['chars'] if w.get('ws') else [(c, 'r') for c in w['text']])
    for k in range(1, len(chars) - 1):                  # a no-break space between two characters of one style takes that style
        if chars[k][0] in ' \xa0\u202f' and chars[k - 1][1] == chars[k + 1][1]: chars[k] = (chars[k][0], chars[k - 1][1])
    out = []
    for c, s in chars:
        st = STY.get(s, '')
        if out and out[-1][0] == st: out[-1][1] += c
        else: out.append([st, c])
    for k in range(len(out) - 1):                       # the capital before small capitals belongs to the name: [Kowalewsky]{.smallcaps}
        if out[k][0] == '' and out[k + 1][0] == 'sc' and out[k][1][-1:].isupper() and not out[k][1][:-1].strip('('):
            out[k + 1][1] = out[k][1][-1] + out[k + 1][1]; out[k][1] = out[k][1][:-1]
    return [x for x in out if x[1]]


def line_md(l):
    runs = []
    for n, w in enumerate(l['words']):
        rw = runs_of_word(w)
        if n:
            sp = rw[0][0] if runs and runs[-1][0] == rw[0][0] else ''    # a space between two words of one style takes that style
            if runs[-1][0] == sp: runs[-1][1] += ' '
            else: runs.append([sp, ' '])
        for st, t in rw:
            if runs and runs[-1][0] == st: runs[-1][1] += t
            else: runs.append([st, t])
    s = ''
    for st, t in runs:
        m = esc(t)
        if st == 'sup': m = m.replace(' ', '\\ ')
        if st == 'i': m = '*%s*' % m
        elif st == 'b': m = '**%s**' % m
        elif st == 'B': m = '***%s***' % m
        elif st == 'sc': m = '[%s]{.smallcaps}' % m
        elif st == 'sup': m = '^%s^' % m
        s += m
    if re.match(r'^\d+[.)]( |$)', s): s = re.sub(r'^(\d+)([.)])', r'\1\\\2', s)   # not a list
    if re.match(r'^[-+] ', s): s = '\\' + s
    return s


def page_md(P):
    L = [l for l in P['lines'] if l['words']]
    for l in L:
        if l['role'] is None and ' '.join(w['text'] for w in l['words']).startswith('Tome XXI'): l['role'] = 'sign'
    head = [l for l in L if l['role'] == 'head']; sign = [l for l in L if l['role'] == 'sign']
    body = [l for l in L if l['role'] in ('body', None)]; foot = [l for l in L if l['role'] == 'foot']
    figs = [l for l in L if l['role'] in ('fignum', 'legend')]
    txt = lambda l: ' '.join(w['text'] for w in l['words'])
    out = ['<!-- page %d: %s -->' % (P['printed'], ' / '.join(txt(l) for l in head) or '(no running head)')]
    if body:
        left = sorted(l['words'][0]['x0'] for l in body)[len(body) // 4]; right = sorted(l['words'][-1]['x1'] for l in body)[-len(body) // 4]
    for group, kind in ((body, 'body'), (foot, 'foot'), (figs, 'fig')):
        paras = []; prev = None
        for l in group:
            x0 = l['words'][0]['x0']; x1 = l['words'][-1]['x1']; t = txt(l)
            own = False
            if kind == 'fig':
                new = prev is None or l['role'] == 'fignum' or prev['role'] == 'fignum'
            elif kind == 'foot':
                ws = l['words'][0].get('ws') or {}
                new = prev is None or (ws.get('chars') and ws['chars'][0][1] == 'u') or 25 < x0 - prev['words'][0]['x0'] < 120
            else:
                centred = body and x0 > left + 100 and x1 < right - 100
                key = l.get('zone') == 'key'; pkey = prev is not None and prev.get('zone') == 'key'
                own = (centred and not key) or '....' in t
                if key: new = not pkey or abs(x0 - prev['words'][0]['x0']) > 25
                else: new = prev is None or own or pkey or 25 < x0 - prev['words'][0]['x0'] < 120 or prev.get('_own')
            l['_own'] = own
            if kind == 'fig' and l['role'] == 'fignum':                    # the drawing, before its number
                m = re.search(r'(\d+)', t)
                if m: paras.append(['![Fig. %s](../../figures/Fol_1872_fig%s.svg)' % (m.group(1), m.group(1))])
            if new: paras.append([])
            paras[-1].append(line_md(l)); prev = l
        out += ['\n'.join(p) for p in paras]
    for l in sign: out.append('<!-- signature: %s -->' % txt(l))
    return '\n\n'.join(out)


HEADER = '''<!-- H. Fol (1872), Études sur les Appendiculaires du détroit de Messine, Mém. Soc. phys. hist. nat. Genève 21(2): 445-499.
     Text as printed, page by page and line by line; see README.md. Made by scripts/text/original_md.py. -->

'''

if __name__ == '__main__':
    L = pickle.load(open(sys.argv[1], 'rb'))
    pages = [page_md(L[k]) for k in sorted(L)]
    open(sys.argv[2], 'w').write(HEADER + '\n\n'.join(pages) + '\n')
