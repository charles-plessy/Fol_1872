"""English edition of H. Fol 1872 (pp. 445-499), typeset with XeLaTeX in the style of the print.
Input: the corrected English text (work/en_md.json, made from text/en/Fol_1872_EN.md; paragraphs with character formats), the pairing of its paragraphs with those of the French Word
document and their place in the print (work/pairs.json, work/frmap.pkl, the layout of the French re-typeset), the figures cut from the scans.
Output: fol_en.tex.  Lengths are in bp; the em of the main text is 12 Didot points = 12.79 bp."""
import json, pickle, re, sys, collections
D = '/home/claude/en/'
sys.path.insert(0, D + 'work'); sys.path.insert(0, '/home/claude/repro')
import roles                                                    # layout of the print, word styles, links French paragraph -> print
NB = ' '; OBJ = '￼'; ENL = '\ufffb'                 # marker: the page takes one line more
OPT = dict(italic_names=False,                                  # Latin names upright as in the print (True: italic as in the Word document)
           source_line=True)                                   # the reference of the memoir in small type above the title
# ----------------------------------------------------------------------------------------------------------------------------- text
en = json.load(open(D + 'work/en_md.json'))                   # from text/en/Fol_1872_EN.md by scripts/typeset_en/text_md.py
E = {k: p for k, p in zip(en['order'], en['paras']) if not p.get('deleted')}
FN = {k: [p for p in v if ''.join(r['t'] for r in p['runs']).strip()] for k, v in en['footnotes'].items()}
pairs = json.load(open(D + 'work/pairs.json')); FR_OF = {}
for ep, fp in pairs:
    for e in ep: FR_OF['E%d' % e] = fp
FR_OF['E126b'] = FR_OF.get('E126', [])
def chars(p):
    """[(character, style)] with style in r (plain), i, B (bold italic), b (bold), S (small capitals); a footnote call is (OBJ, id)."""
    out = []
    for r in p['runs']:
        if 'fn' in r: out.append((OBJ, r['fn'])); continue
        st = 'B' if (r['b'] and r['i']) else 'b' if r['b'] else 'S' if r['sc'] else 'i' if r['i'] else 'r'
        out += [(c, st) for c in r['t']]
    while out and out[-1][0] in ' \n\t': out.pop()
    while out and out[0][0] in ' \n\t' + NB: out.pop(0)
    return out
def text_of(cs): return ''.join(c for c, s in cs if c not in (OBJ, ENL))
# ----------------------------------------------------------------------------------------- author names: styles of the print
NAMES = {'Kowalewsky': 'kowalewsky', 'Mertens': 'mertens', 'Müller': 'müller', 'Busch': 'busch', 'Huxley': 'huxley', 'Leuckart': 'leuckart', 'Vogt': 'vogt',
         'Gegenbaur': 'gegenbaur|gegbr', 'Allman': 'allman', 'Claparède': 'claparède', 'Hancock': 'hancock', 'Kupffer': 'kupffer', 'Forskål': 'forsk',
         'Keferstein': 'keferstein', 'Ehlers': 'ehlers', 'Chamisso': 'chamisso(?!nis)', 'Quoy': 'quoy', 'Gaimard': 'gaimard'}
def print_names(keys):
    """Author names in the given words of the print, in order: (name, style) with style S small capitals, r roman, i italic."""
    out = []
    for key in keys:
        if key[:2] not in roles.LINE: continue
        P, l = roles.LINE[key[:2]]
        w = [w for w in l['words'] if w['key'] == key]
        if not w: continue
        t = w[0]['text'].lower(); ws = roles.WS[key]
        for n, pat in NAMES.items():
            if re.search(pat, t):
                st = 'S' if ws.get('sc') else ('i' if sum(s == 'i' for c, s in ws['chars']) >= 3 else 'r'); out.append((n, st))
    return out
NAME_LOG = []
def name_styles(key, cs):
    """Style of each small-capital name of an English paragraph, taken from the same name in the print where the two sequences agree."""
    names = [m for m in re.finditer('|'.join(NAMES), text_of(cs))]
    runs = []; i = 0; flat = [(c, s) for c, s in cs if c != OBJ]
    while i < len(flat):
        if flat[i][1] == 'S':
            j = i
            while j < len(flat) and flat[j][1] == 'S': j += 1
            runs.append(''.join(c for c, s in flat[i:j])); i = j
        else: i += 1
    if key.startswith('fn'): pk = roles.M['fn'].get(key[2:], [])
    else: pk = [k for f in FR_OF.get(key, []) for k in roles.M['para'].get(f, [])]
    pn = print_names(pk); out = []
    cnt = collections.Counter(); byname = collections.defaultdict(list)
    for n, st in pn: byname[n].append(st)
    ecount = collections.Counter(r for r in runs)
    for r in runs:
        k = cnt[r]; cnt[r] += 1
        if r in byname and len(byname[r]) == ecount[r]: out.append(byname[r][k])
        else: out.append(None)
    NAME_LOG.append((key, runs, pn, out))
    return out
# ----------------------------------------------------------------------------------------------------------- inline conversion
FOLMISS = set('′°½*åμµ')                                          # not in OikoFol Regular: set in Old Standard
def esc(c):
    return {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$', '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_', '^': r'\^{}', '~': r'\~{}'}.get(c, c)
def resolve(key, cs, ctx):
    """Final style per character: r roman, S small capitals, I italic, g Greek, x other font, B bold italic, b bold."""
    cs = list(cs); ns = name_styles(key, cs) if ctx.get('names', True) else []; out = []; i = 0; nrun = 0
    paren_after_name = False
    while i < len(cs):
        c, s = cs[i]
        if c in (OBJ, ENL): out.append((c, s)); i += 1; continue
        j = i
        while j < len(cs) and cs[j][1] == s and cs[j][0] not in (OBJ, ENL): j += 1
        seg = ''.join(ch for ch, _ in cs[i:j])
        if s == 'S':
            st = ns[nrun] if nrun < len(ns) else None; nrun += 1
            if st is None:                                                        # no counterpart found: the rule of the print
                before = text_of(cs[:i]).rstrip(); st = 'r' if (ctx.get('foot') or re.search(r'\((?:[A-Z]\.[ ' + NB + r'])?$', before)) else 'S'
            st = {'S': 'S', 'r': 'r', 'i': 'I'}[st]
            out += [(ch, st) for ch in seg]
        elif s == 'i':
            core = re.sub(r'[^A-Za-zœα-ω]', '', seg); short = len(core) <= 4
            for ch in seg:
                if 'α' <= ch <= 'ω': out.append((ch, 'g'))
                elif ch == '′': out.append((ch, 'x'))
                elif short or ctx.get('italic') or OPT['italic_names'] or seg.strip() in ctx.get('italic_words', ()): out.append((ch, 'I'))
                else: out.append((ch, 'r'))
        elif s in 'Bb': out += [(ch, s) for ch in seg]
        else:
            for ch in seg:
                if 'α' <= ch <= 'ω' and ch != 'μ': out.append((ch, 'g'))
                else: out.append((ch, 'r'))
        i = j
    # glyphs that Fol 1872 lacks
    # glyphs that Fol 1872 lacks; the mu of the unit is the micro sign of Old Standard (which has no Greek)
    return [('µ' if (c == 'μ' and s == 'r') else c, 'x' if (c in FOLMISS and s in 'rSI') else s) for c, s in out]
def inline(key, cs, ctx=None, fn=None):
    """TeX of a paragraph given as [(character, style)]."""
    ctx = ctx or {}; rs = resolve(key, cs, ctx); out = []; i = 0; n = len(rs)
    plain = ''.join(c if c not in (OBJ, ENL) else '\x00' for c, s in rs)
    def nxt(k): return plain[k] if 0 <= k < n else ''
    while i < n:
        c, s = rs[i]
        if c == OBJ:
            out.append(fn(s) if fn else ''); i += 1; continue
        if c == ENL:
            out.append(r'\enlargethispage{15.79bp}'); i += 1; continue
        j = i
        while j < n and rs[j][1] == s and rs[j][0] not in (OBJ, ENL): j += 1
        buf = []
        for k in range(i, j):
            ch = rs[k][0]; p = nxt(k - 1); q = nxt(k + 1)
            if ch == NB:
                if p.isdigit() and plain[k + 1:k + 3] in ('mm', 'μm'): buf.append(r'\kern0.2em ')
                else: buf.append(r'\nobreak\ ')
            elif ch == ' ':
                tie = False
                before = plain[max(0, k - 12):k]
                if re.search(r'(?:^|[\s(' + NB + r'])[A-Z]\.$', before) and q.isupper(): tie = True                      # initials
                elif re.search(r'(?:^|[\s(' + NB + r'])(?:p|No|Vol)\.$', before) and q.isdigit(): tie = True
                elif re.search(r'(?:^|[\s(' + NB + r'])(?:n|l)\.$', before) and plain[k + 1:k + 4] in ('sp.', 'c.,', 'c.)'): tie = True
                elif p.isdigit() and k + 1 == j and j < n and rs[j][1] in 'Ig':                                    # figure number and reference letter
                    e = j
                    while e < n and rs[e][1] in 'Igx' and rs[e][0] != OBJ: e += 1
                    if len(re.sub(r'[^A-Za-zœα-ω]', '', plain[j:e])) <= 3: tie = True
                buf.append(r'\nobreak\ ' if tie else ' ')
            elif ch == '‐':
                buf.append(r'\hy ' if (p.isalpha() and q.isalpha()) else '‐')
            elif ch in ';:?!' and s in 'rS' and (q in (' ', '', NB, '”', ')') or not q.isdigit()):   # not inside "1872;21(1–2):445–99"
                if p and not p.isspace() and p != NB: buf.append(r'\tsp ')
                buf.append(ch)
                if ch in ';:' and (q == ' ' or q == ''): buf.append(r'\asp{}')
            elif ch == '°' and q in '.,;': buf.append('°' + r'\kern-0.1em ')         # the degree sign of the other font has wide side bearings
            elif ch == '\t': buf.append(' ')
            else: buf.append(esc(ch))
        t = ''.join(buf)
        if s == 'r': out.append(t)
        elif s == 'S':
            m = re.match(r'([A-ZÀ-Þ])(.*)$', t, re.S)
            out.append(m.group(1) + r'{\folsc ' + m.group(2) + '}' if m else r'{\folsc ' + t + '}')
        elif s == 'I': out.append(r'{\fit ' + t + '}')
        elif s == 'g': out.append(r'{\fgr ' + t + '}')
        elif s == 'x': out.append(r'{\frm ' + t + '}')
        elif s == 'B': out.append(r'{\fbi ' + t + '}')
        elif s == 'b': out.append(r'{\fbf ' + t + '}')
        i = j
    return ''.join(out)
def strip_prefix(cs, pat):
    """Remove a leading piece of text (regular expression) from a character list."""
    m = re.match(pat, text_of(cs))
    if not m: return cs
    k = m.end(); out = []; seen = 0
    for c, s in cs:
        if c != OBJ:
            if seen < k: seen += 1; continue
        out.append((c, s))
    return out
def smallcaps(t, space=' '):
    """Text in capitals and small capitals: capitals stay, lower case becomes small capitals."""
    out = ''; buf = ''
    for ch in t:
        if ch.islower(): buf += ch
        else:
            if buf: out += r'{\folsc ' + buf + '}'; buf = ''
            out += space if ch == ' ' else ch
    if buf: out += r'{\folsc ' + buf + '}'
    return out
# ---------------------------------------------------------------------------------------------------------------- footnotes
def fn_tex(fid):
    ps = FN[fid]
    if fid == '3': return r'\fnotefig '
    body = r'\par\fnindent '.join(inline('fn' + fid, chars(p), dict(foot=True)) for p in ps)
    return r'\fnote{' + body + '}'
# ------------------------------------------------------------------------------------------------------------------ figures
lay = roles.lay
def figdata(pno, idx):
    P = lay[pno]; f = P['figs'][idx]; k = P['pt'] / P['scale']
    return dict(file=f['file'], w=f['w'] * k, h=f['h'] * k)
def legend_tex(key, pat, ctx=None, size=r'\szVIII\baselineskip=9.2bp', strut='6.5bp'):
    cs = strip_prefix(chars(E[key]), pat); body = inline(key, cs, dict(ctx or {}, names=False))
    return (size + r'\lineskiplimit=-\maxdimen\parindent=0pt\tolerance=2000\emergencystretch=1em\hyphenpenalty=20 '
            r'\legend{\vrule height ' + strut + r' width 0pt\relax ' + body + '}')
def label_tex(n): return r'{\fit\fontsize{9bp}{9bp}\selectfont Fig.\kern0.25em ' + str(n) + '.}'
# offsets below the baseline of the first cut line: label baseline, top of the image, first baseline of the legend; x of the block; inner offsets
FIGS = {
    4: dict(src=(8, 0), side='r', cut=187.5, bx=187.0, bw=181.5, imgx=11.7, lab=11.5, labc=88.5, top=20.8, leg=255.4, key='E92', pat=r'Fig\.\s4\.\s*'),
    5: dict(src=(10, 0), side='r', cut=254.9, bx=140.0, bw=228.5, imgx=0.1, lab=21.3, labc=100.2, top=25.9, leg=224.6, key='E94', pat=r'Fig\.\s5\.\s*'),
    6: dict(src=(15, 0), side='l', cut=101.0, bx=0.0, bw=95.5, imgx=12.2, lab=10.0, labc=51.3, top=20.8, leg=81.6, key='E104', pat=r'Fig\.\s6\.\s*'),
    7: dict(src=(23, 0), side='l', cut=177.7, bx=0.0, bw=164.5, imgx=10.7, lab=11.5, labc=89.3, top=21.7, leg=232.1, key='E122', pat=r'Fig\.\s7\.\s*'),   # label: -3.2 in the print (head of the page)
    8: dict(src=(23, 1), side='l', cut=190.9, bx=0.0, bw=182.0, imgx=13.2, lab=11.6, labc=95.9, top=26.9, leg=131.4, key='E123', pat=r'Fig\.\s8\.\s*'),
    9: dict(src=(24, 0), side='r', cut=70.6, bx=303.2, bw=65.3, imgx=10.3, lab=8.6, labc=28.7, top=21.1, leg=106.3, key='E125', pat=r'Fig\.\s9\.\s*'),
    10: dict(src=(47, 0), side='l', cut=156.7, bx=0.0, bw=147.0, imgx=19.6, lab=9.8, labc=77.2, top=17.0, leg=219.2, key='E236', pat=r'^'),
}
# where each figure is cut into the text: paragraph, full lines before the cut. Tuned by hand against the page breaks (see build.py).
ANCHOR = {4: 'E91', 5: 'E93', 6: 'E103', 7: 'E121', 8: 'E124', 9: 'E124', 10: 'E234'}
# full lines before each cut (for figure 9: after the region of figure 8), and whether the page of the call of footnote 3 is lengthened by one
# line of the note. Both depend on the page breaks and are set by auto.py, which reads the positions of a previous run.
LAYOUT = json.load(open(D + 'tex/layout.json'))
PLACE = {f: (ANCHOR[f], LAYOUT['k'][str(f)]) for f in ANCHOR}
MEASURE = 368.5
TWEAKS = {}
def cutfig(n, k):
    f = FIGS[n]; d = figdata(*f['src']); ind, length = (0.0, MEASURE - f['cut']) if f['side'] == 'r' else (f['cut'], MEASURE - f['cut'])
    ctx = dict(italic_words=('taking its food.',)) if n == 4 else {}
    cs = strip_prefix(chars(E[f['key']]), f['pat'])
    if n == 4:                                                    # "taking its food." is italic in the legend of the print
        t = text_of(cs); a = t.find('taking its food.')
        if a >= 0: cs = cs[:a] + [(c, 'i') for c, s in cs[a:a + 16]] + cs[a + 16:]
    body = inline(f['key'], cs, dict(ctx, names=False, italic=False))
    leg = (r'\szVIII\baselineskip=9.2bp\lineskiplimit=-\maxdimen\parindent=0pt\tolerance=3000\emergencystretch=1.5em\hyphenpenalty=%d ' % (20 if f['bw'] < 110 else 2000)
           + r'\legend{\vrule height 6.5bp width 0pt\relax ' + body + '}')
    upper = (r'\label{fig:%d}\kern%.2fbp\hbox to%.2fbp{\kern%.2fbp\hbox to 0pt{\hss\smash{%s}\hss}\hss}' % (n, f['lab'], f['bw'], f['labc'], label_tex(n))
             + r'\nointerlineskip\kern%.2fbp\hbox to%.2fbp{\kern%.2fbp\includegraphics[width=%.2fbp]{img/%s}\hss}' % (f['top'] - f['lab'], f['bw'], f['imgx'], d['w'], d['file']))
    return r'\cutfig{%d}{%d}{%.2fbp}{%.2fbp}{%.2fbp}{%s}{%.2fbp}{%.2fbp}{%s}' % (n, k, ind, length, f['bx'], upper, f['leg'], f['bw'], leg)
# ------------------------------------------------------------------------------------------------------------- the document
out = []
def emit(s): out.append(s)
def gap(b2b, bs, plus=0.0, minus=0.0):
    """Vertical space that gives a baseline-to-baseline distance b2b before a line set on baselineskip bs."""
    s = r'\vskip %.2fbp' % (b2b - bs)
    if plus: s += ' plus %.2fbp' % plus
    if minus: s += ' minus %.2fbp' % minus
    return s + r'\relax '
BS = {12: 15.79, 10: 13.88, 9.5: 12.68, 8: 10.62}
SZ = {12: r'\szXII', 10: r'\szX', 9.5: r'\szIX', 8: r'\szVIII'}
def idx(k): return int(re.sub(r'\D', '', k))
def para(key, size=12, ctx=None, pre=''):
    cs = chars(E[key])
    if key in LAYOUT.get('long', []):                             # the page before the last line of this paragraph takes one line more
        t = text_of(cs); a = t.rfind(' ', 0, max(1, len(t) - 110)); n = 0
        for j, (c, s_) in enumerate(cs):
            if c == OBJ: continue
            if n == a: cs = cs[:j + 1] + [(ENL, '')] + cs[j + 1:]; break
            n += 1
    if key in LAYOUT.get('long_at', []): cs = [(ENL, '')] + cs      # the page on which this paragraph begins takes one line more
    body = inline(key, cs, ctx or {}, fn_tex) + r'\epos{%s}' % key
    if key == 'E121':                                             # "(p. 467, fig. 7 p)": the page of figure 7 in this edition
        assert 'p.\\nobreak\\ 467' in body, body[:300]; body = body.replace('p.\\nobreak\\ 467', 'p.\\nobreak\\ \\pageref{fig:7}')
    pre = r'\pos{%s}' % key + pre
    if size == 12: emit(r'\P{%s%s}' % (pre, body) + ' % ' + key)
    else: emit(r'{%s\parindent=11.8bp\P{%s%s}}' % (SZ[size], pre, body) + ' % ' + key)
FILL = r'\vskip 0pt plus 60bp\penalty3000\vskip 0pt plus -60bp\relax '
def centred(tex, size, b2b, plus=0.0, minus=0.0, nobreak=True, key='', fill=False):
    emit((FILL if fill else '') + (gap(b2b, BS[size], plus, minus)) + r'{%s\leftskip=0pt plus 1fil\rightskip=0pt plus 1fil\parfillskip=0pt\noindent %s\par}' % (SZ[size], tex) + (r'\nobreak ' if nobreak else '') + ' % ' + key)
def rule(b2b_before, width=57.0, t=0.5, minus=0.0):
    emit(r'\nobreak\vskip %.2fbp plus 3bp minus %.2fbp\relax\nointerlineskip\hbox to\hsize{\hss\vrule width %.1fbp height %.2fbp depth 0pt\hss}\nointerlineskip\prevdepth=0pt ' % (b2b_before, minus, width, t))
# sizes of the body paragraphs from the print (10 and 9.5 Didot points both become 10: the print changes fount at a page break)
def size_of(key):
    fp = FR_OF.get(key, []); keys = [k for f in fp for k in roles.M['para'].get(f, [])]
    if not keys: return 12
    s = roles.info(keys)['size']
    return 10 if s in (10, 9.5) else 12 if s == 12 else s
SPECIES = ['E128', 'E137', 'E144', 'E154', 'E160', 'E175', 'E185', 'E188', 'E193', 'E198', 'E206']
GENUS = ['E107', 'E166', 'E205']
SYN = ['E129', 'E176', 'E177', 'E178']
PLREF = ['E108', 'E130', 'E138', 'E145', 'E155', 'E161', 'E167', 'E179', 'E186', 'E189', 'E194', 'E199', 'E207']
LEGENDS = ['E87', 'E88', 'E92', 'E94', 'E104', 'E122', 'E123', 'E125', 'E235', 'E236']
INFN = ['E86']                                                   # continuation of footnote 3, a body paragraph in the Word documents
def species_head(key):
    cs = chars(E[key]); t = text_of(cs); m = re.match(r'([A-Z]+ [A-Z]+)(.*)$', t)
    name, rest = m.group(1), m.group(2)
    g, sp = name.split(' ')
    tex = g[0] + r'{\folsc ' + g[1:].lower() + ' ' + sp.lower() + '}'
    # the rest: footnote call, full stop or ", n. sp."
    restcs = cs[len(name):]
    return tex + inline(key, [(c, 'r' if c != OBJ else s) for c, s in restcs], dict(names=False), fn_tex).replace('n. sp.', r'n.\nobreak\ sp.')
def genus_head(key):
    t = text_of(chars(E[key])).strip()
    return r'{\fbf ' + t.replace(' ', r'\ ') + '}'
def build():
    keys = [k for k in E if 64 <= idx(k) <= 449]
    prev_kind = None; i = 0
    # ---- first page
    emit(TITLE)
    while i < len(keys):
        key = keys[i]; n = idx(key); t = text_of(chars(E[key])).strip(); i += 1
        if not t: continue
        if n in (64, 66, 68, 70): continue                                         # title lines: set above
        if key in LEGENDS or key in INFN: continue
        if t.startswith('—————'):
            if n == 241: emit(FILL); rule(17.2, minus=6); kind = 'rule241'
            elif n == 258: rule(15.3, 80.7, minus=5); kind = 'rule258'
            elif n == 393: emit(r'\nobreak\vskip 13.3bp\nointerlineskip\hbox to\hsize{\hss\includegraphics[width=70.2bp]{img/p53_f0.png}\hss}\nointerlineskip\prevdepth=0pt\clearpage '); kind = 'rule393'
            prev_kind = kind; continue
        if key in GENUS:
            centred(genus_head(key), 12, 40.5, 8, 3, key=key, fill=True)
            prev_kind = 'genus'; continue
        if key in SPECIES:
            b = 29.4 if prev_kind == 'genus' else 29.0
            centred(species_head(key), 12, b, 8 if prev_kind != 'genus' else 0, 2 if prev_kind != 'genus' else 0, key=key, fill=(prev_kind != 'genus')); prev_kind = 'species'; continue
        if key in SYN:
            cs = chars(E[key]); centred(inline(key, cs, dict(foot=True)), 8, 17.0 if prev_kind == 'species' else 11.3, key=key); prev_kind = 'syn'; continue
        if key in PLREF:
            b = {'genus': 22.2, 'species': 17.5, 'syn': 16.5}.get(prev_kind, 17.5)
            centred(inline(key, chars(E[key])), 9.5, b, key=key); prev_kind = 'plref'; continue
        if 242 <= n <= 256:
            if n == 242: emit(r'\nobreak ' + gap(31.6, 15.79, 3, 9) + r'{\interlinepenalty=10000 '); para(key); emit('}' + KEY); prev_kind = 'key'
            continue
        if n == 260: emit(gap(29.0, 15.79, 3)); para(key); prev_kind = 'body'; continue
        if n == 262:
            emit(gap(19.9, BS[9.5]) + r'{\szIX\noindent\hskip 39bp %s\par}' % inline(key, chars(E[key]))); prev_kind = 'sign'; continue
        if n == 264:
            rule(18.5 - 0.0, 56.9); emit(gap(38.9 + 0.5, 0) + r'{\noindent\hbox to\hsize{\hss\display{15.03bp}{%s}\hss}\par}\nobreak ' % 'LITERATURE'.replace('LITERATURE', t.upper())); prev_kind = 'lithead'; continue
        if 266 <= n <= 290:
            lit(key, first=(prev_kind == 'lithead')); prev_kind = 'lit'; continue
        if n == 292:
            rule(20.0, 58.3); emit(gap(32.6 + 0.4, 0) + r'{\noindent\hbox to\hsize{\hss\display{12.79bp}{%s}\hss}\par}\nobreak ' % (t.upper() + ('.' if not t.endswith('.') else ''))); prev_kind = 'exphead'; continue
        if 293 <= n <= 391:
            if re.match(r'Plate [IVX]+\.?$', t):
                m = re.match(r'Plate ([IVX]+)', t)
                centred(r'P{\folsc late} ' + m.group(1) + '.', 9.5, 25.9 if prev_kind == 'exphead' else 22.3, 3 if prev_kind == 'exphead' else 8, 1, key=key, fill=(prev_kind != 'exphead')); prev_kind = 'plate'
            else: plate_entry(key, first=(prev_kind == 'plate')); prev_kind = 'pentry'
            continue
        if n == 394:
            emit(r'\vbox to 25bp{}\nointerlineskip{\szIX\noindent\hbox to\hsize{\hss\vrule height 12bp width 0pt %s\hss}\par}\nobreak ' % inline(key, chars(E[key]))); prev_kind = 'letintro'; continue
        if 395 <= n <= 449:
            letter(key, first=(prev_kind == 'letintro')); prev_kind = 'letter'; continue
        # ---- running text
        size = size_of(key)
        if prev_kind == 'plref': emit(gap(26.6 if size == 12 else 21.5, BS[size], 2, 1))
        elif prev_kind == 'rule241': emit(gap(31.6, 15.79))
        elif prev_kind == 'rule258': emit(gap(29.0, 15.79))
        for fno, (pk, k) in PLACE.items():
            if pk == key: emit(cutfig(fno, k))
        if key in TWEAKS: emit(TWEAKS[key])
        para(key, size); prev_kind = 'body'
    emit(r'\nobreak\vskip 98.6bp\nointerlineskip\hbox to\hsize{\hss\includegraphics[width=119.6bp]{img/p55_f0.png}\hss}')
# ---- list of literature: 9.5 Didot points, hanging indent, author in small capitals up to the first dash
def lit(key, first=False):
    cs = chars(E[key]); t = text_of(cs); m = re.match(r'(\*\s)?([^—]*?\.)\s—\s', t)
    b = 27.8 if first else 21.9
    if m and not t.startswith('—'):
        a0 = len(m.group(1) or ''); a1 = m.end(2); head = (r'{\frm *}\ ' if m.group(1) else '') + smallcaps(t[a0:a1].replace(' De ', ' de '), r'\ ')
        body = head + inline(key, cs[a1:], dict(names=False, italic_words=('Astrolabe',)))      # the ship's name is italic in the print
    else: body = inline(key, cs, dict(names=False))
    emit(gap(b, BS[9.5], 1.5, 0.5) + r'{\szIX\interlinepenalty=10000 \noindent\hangindent=19.6bp\hangafter=1 %s\par} %% %s' % (body, key))    # an entry is not divided between two pages
# ---- explanation of the plates, arranged as in the print: "Fig. N. —", then the name of the species; in the entries that follow, "Ditto."
# stands centred under that name and the text begins in the column where the name ends; further lines hang one em to the right of that column.
# An entry with a new name and no "Ditto." entries after it keeps the hanging indent of the group before it (Salpa, F. haplostoma: as in the print).
PLATE_ALIGN = {'E312': 'E309', 'E377': 'E379'}      # groups set in the column of another name, with white after their own (print: pl. II fig. 8, pl. X fig. 1)
PLATE_DD = ('E306', 'E307', 'E308')                 # a second "Ditto" stands under these words of the first entry of the plate (print: pl. II figs. 2-4)
PLATE_DD_WORDS = 'The house'
_PLT = {}
def plate_table():
    group = None; first = True; prev = None
    for k in [k for k in E if 293 <= idx(k) <= 391]:
        cs = chars(E[k]); t = text_of(cs)
        if not t.strip(): continue
        if re.match(r'Plate [IVX]+\.?\s*$', t): group = None; first = True; prev = None; continue
        while cs and cs[-1][0] in ' ' + NB: cs = cs[:-1]
        t = text_of(cs); m = re.match(r'Fig\.\s(\d+)\.\s—\s', t); rest = cs[m.end():]; tr = text_of(rest)
        if tr.startswith('Ditto. '):
            _PLT[k] = dict(kind='ditto', no=m.group(1), body=rest[7:], group=group, prev=prev); _PLT[group]['dittos'] += 1
        else:
            mm = re.match(r'(?:\S+\s)*?\S*[.,](?=\s)', tr); a = mm.end()
            _PLT[k] = dict(kind='name', no=m.group(1), name=rest[:a], body=rest[a + 1:], dittos=0, first=first, prev=prev); group = k; first = False
        prev = k
def plate_entry(key, first=False):
    if not _PLT: plate_table()
    e = _PLT[key]; ctx = dict(names=True); tx = lambda cs: inline(key, cs, dict(ctx))
    pre = gap(18.5, BS[9.5], 4) if first else ''
    if e['kind'] == 'name':
        ref = PLATE_ALIGN.get(key)
        if ref: emit(pre + r'{\szIX\plsetname{%s}\plsethang}\plnamecol{%s}{%s}{%s} %% %s' % (inline(ref, _PLT[ref]['name'], dict(ctx)), e['no'], tx(e['name']), tx(e['body']), key))
        else:
            keep = (e['dittos'] == 0 and not e['first'])
            emit(pre + ('' if keep else r'{\szIX\plsetname{%s}\plsethang}' % tx(e['name'])) + r'\plname{%s}{%s}{%s} %% %s' % (e['no'], tx(e['name']), tx(e['body']), key))
        return
    body = e['body']; tb = text_of(body)
    if key in PLATE_DD:
        m = re.match(r'(Ditto,?)\s', tb); assert m, tb
        emit(pre + r'\pldd{%s}{%s}{%s}{%s} %% %s' % (e['no'], PLATE_DD_WORDS, m.group(1), tx(body[m.end():]), key)); return
    if tb.endswith(' Id.'):
        # "Id." stands under the magnification of the entry above when that entry is one line (print: pl. III fig. 3, pl. IV fig. 4)
        p = _PLT[e['prev']]; pb = p['body']; tp = text_of(pb); m = re.match(r'(.*\.)\s(Magnified [^.]*\.)$', tp)
        if m:
            emit(pre + r'\plditto{%s}{\plid{%s}{%s}{%s}} %% %s' % (e['no'], tx(body[:-4]), inline(e['prev'], pb[:m.end(1)], dict(ctx)), inline(e['prev'], pb[m.start(2):], dict(ctx)), key)); return
    emit(pre + r'\plditto{%s}{%s} %% %s' % (e['no'], tx(body), key))
# ---- list of the letters: leaders, the letter at the right
LETIND = {395: 20, 400: 20, 404: 20, 407: 20, 409: 20, 412: 20, 414: 20, 432: 20, 434: 20, 446: 20}
def letter(key, first=False):
    # the letters stand in a column, aligned on the left as in the print (x of the letter 304 bp from the start of the line); the leaders end before it
    cs = chars(E[key]); t = text_of(cs); m = re.match(r'(.*\S)\s+(\S+)$', t)
    a = len(m.group(1)); head = inline(key, cs[:a], dict(names=False)); let = inline(key, [x for x in cs[a:] if x[0] not in ' ' + NB], dict(names=False))
    emit((gap(28.5, BS[9.5]) if first else '') + r'{\szIX\noindent\hbox to\hsize{\hss\hbox to 312bp{\kern%dbp %s\ldr\hbox to 8bp{%s\hss}}\hss}\par} %% %s' % (LETIND.get(idx(key), 0), head, let, key))
exec(open(D + 'tex/blocks.py').read())
if __name__ == '__main__':
    build()
    open(D + 'tex/fol_en.tex', 'w').write(PREAMBLE + '\n'.join(out) + '\n\\end{document}\n')
    json.dump([(k, r, [list(x) for x in pn], o) for k, r, pn, o in NAME_LOG if r], open(D + 'tex/names_log.json', 'w'), ensure_ascii=False, indent=0)
    print(len(out), 'blocks written')
