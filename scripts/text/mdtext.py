"""Conversion between the texts of the edition in Markdown and paragraphs of styled runs.

Runs are dicts {t: text, i: italic, b: bold, sc: small capitals, sup: superscript, sub: subscript, u: underline}
and, for a footnote call, {fn: id}. A paragraph is {style: None or 'Title', runs: [...]}.

Markdown conventions (Pandoc Markdown, read with the extensions of READ below):
- one sentence per line; paragraphs separated by a blank line;
- *italic*, **bold**, ***bold italic***, [small capitals]{.smallcaps}, ^superscript^, ~subscript~, [underlined]{.underline};
- footnote calls [^n] and footnotes [^n]: at the end of the file;
- the title of the memoir is a level-1 heading;
- figures are links to the SVG files of figures/, each in a paragraph of its own (`![Fig. 4](../../figures/Fol_1872_fig4.svg)`);
  the reader skips them.

    python3 mdtext.py check file.md        parse and print the number of paragraphs and footnotes
"""
import json, re, subprocess, sys

READ = 'markdown-smart-citations-fancy_lists-tex_math_dollars-raw_html-auto_identifiers'
FLAGS = ('i', 'b', 'sc', 'sup', 'sub', 'u')
ESC = re.compile(r'([\\`*_\[\]^~<>@$|#])')


# ------------------------------------------------------------------------------------------------ runs -> Markdown
def esc(t):
    return ESC.sub(r'\\\1', t)


def merge(runs):
    """Adjacent runs with the same flags joined; empty runs dropped."""
    out = []
    for r in runs:
        if 'fn' in r:
            out.append({'fn': str(r['fn'])}); continue
        if not r.get('t'):
            continue
        fl = {k: bool(r.get(k)) for k in FLAGS}
        if out and 'fn' not in out[-1] and all(out[-1][k] == fl[k] for k in FLAGS):
            out[-1]['t'] += r['t']
        else:
            out.append(dict(t=r['t'], **fl))
    return out


def inline(runs):
    s = ''
    for r in merge(runs):
        if 'fn' in r:
            s += '[^%s]' % r['fn']; continue
        t = r['t']
        lead = re.match(r'^\s*', t).group(); trail = re.search(r'\s*$', t).group()
        core = t[len(lead):len(t) - len(trail)] if trail else t[len(lead):]
        if not core:
            s += t; continue
        m = esc(core)
        if r['sup'] or r['sub']:
            m = m.replace(' ', '\\ ')
        if r['sc']: m = '[%s]{.smallcaps}' % m
        if r['u']: m = '[%s]{.underline}' % m
        if r['sup']: m = '^%s^' % m
        if r['sub']: m = '~%s~' % m
        if r['i'] and r['b']: m = '***%s***' % m
        elif r['b']: m = '**%s**' % m
        elif r['i']: m = '*%s*' % m
        s += lead + m + trail
    return re.sub(r'[ \t]+', ' ', s).strip()


SENT = re.compile(r'(?<=[a-zà-ÿ0-9)»”’*][.!?]) (?=[A-ZÀ-ÝŒ«“—])')


def lines(s):
    """One sentence per line (the line breaks are soft: they read as spaces)."""
    return SENT.sub('\n', s)


def para_md(p):
    s = lines(inline(p['runs']))
    if p.get('style') == 'Title':
        s = '# ' + s.replace('\n', ' ')
    return s


def to_md(paras, footnotes, header=''):
    """paras: list of paragraphs; footnotes: {id: [paragraphs]} (only those called are written)."""
    blocks = [para_md(p) for p in paras if not p.get('deleted') and inline(p['runs'])]
    called = [r['fn'] for p in paras for r in p['runs'] if 'fn' in r]
    for n in called:
        fps = [inline(q['runs']) for q in footnotes[str(n)]]
        fps = [lines(t) for t in fps if t]
        first = fps[0].replace('\n', '\n    ')
        rest = ['    ' + t.replace('\n', '\n    ') for t in fps[1:]]
        blocks.append('\n\n'.join(['[^%s]: %s' % (n, first)] + rest))
    return header + '\n\n'.join(blocks) + '\n'


# ------------------------------------------------------------------------------------------------ Markdown -> runs
def _inl(xs, fl, out, notes):
    for x in xs:
        t = x['t']; c = x.get('c')
        if t == 'Str': out.append(dict(t=c, **fl))
        elif t in ('Space', 'SoftBreak', 'LineBreak'): out.append(dict(t=' ', **fl))
        elif t == 'Emph': _inl(c, dict(fl, i=True), out, notes)
        elif t == 'Strong': _inl(c, dict(fl, b=True), out, notes)
        elif t == 'SmallCaps': _inl(c, dict(fl, sc=True), out, notes)
        elif t == 'Superscript': _inl(c, dict(fl, sup=True), out, notes)
        elif t == 'Subscript': _inl(c, dict(fl, sub=True), out, notes)
        elif t == 'Underline': _inl(c, dict(fl, u=True), out, notes)
        elif t == 'Span':
            cls = c[0][1]
            _inl(c[1], dict(fl, sc=fl['sc'] or 'smallcaps' in cls, u=fl['u'] or 'underline' in cls), out, notes)
        elif t == 'Image': pass                                        # figures are illustrations, not text
        elif t == 'Code': out.append(dict(t=c[1], **fl))
        elif t == 'Link': _inl(c[1], fl, out, notes)
        elif t == 'Quoted': q = '“”' if c[0]['t'] == 'DoubleQuote' else '‘’'; out.append(dict(t=q[0], **fl)); _inl(c[1], fl, out, notes); out.append(dict(t=q[1], **fl))
        elif t == 'Note':
            n = str(len(notes) + 1); notes[n] = [blk for blk in c]; out.append({'fn': n})
        else:
            raise ValueError('unexpected inline element %s' % t)


def _block(b, notes, lenient=False):
    """A block as a list of paragraphs. Paragraphs carry kind: 'par', 'head' (with level) or 'item' (an item of a bullet list)."""
    fl0 = {k: False for k in FLAGS}
    if b['t'] == 'Figure' or (b['t'] in ('Para', 'Plain') and b['c'] and all(x['t'] in ('Image', 'Space', 'SoftBreak') for x in b['c'])):
        return []                                                      # a paragraph that holds only images: not text
    if b['t'] in ('Para', 'Plain'):
        out = []; _inl(b['c'], fl0, out, notes); return [dict(style=None, kind='par', runs=merge(out))]
    if b['t'] == 'Header':
        out = []; _inl(b['c'][2], fl0, out, notes)
        return [dict(style='Title' if b['c'][0] == 1 else None, kind='head', level=b['c'][0], runs=merge(out))]
    if b['t'] == 'BulletList':
        res = []
        for item in b['c']:
            for i, blk in enumerate(item):
                for p in _block(blk, notes, lenient):
                    if i == 0 and p['kind'] == 'par': p['kind'] = 'item'
                    res.append(p)
        return res
    if lenient: return []
    raise ValueError('unexpected block %s' % b['t'])


def read_md(path_or_text, is_text=False, lenient=False):
    """Paragraphs and footnotes of a Markdown text: {'paras': [...], 'footnotes': {n: [...]}}. Footnotes are numbered in the order
    of their calls (Pandoc does not keep the labels)."""
    args = ['pandoc', '-f', READ, '-t', 'json']
    src = path_or_text if is_text else open(path_or_text, encoding='utf-8').read()
    src = re.sub(r'<!--.*?-->\n?', '', src, flags=re.S)                   # comments
    ast = json.loads(subprocess.run(args, input=src, capture_output=True, text=True, check=True).stdout)
    notes = {}; paras = [p for b in ast['blocks'] for p in _block(b, notes, lenient)]
    fns = {}
    for n, blks in notes.items():
        fns[n] = [p for b in blks for p in _block(b, {})]
    for p in paras + [q for v in fns.values() for q in v]:
        for r in p['runs']:
            if 't' in r: r['t'] = r['t']
        if p['runs'] and 't' in p['runs'][0]: p['runs'][0]['t'] = p['runs'][0]['t'].lstrip()
        if p['runs'] and 't' in p['runs'][-1]: p['runs'][-1]['t'] = p['runs'][-1]['t'].rstrip()
    return dict(paras=paras, footnotes=fns)


def norm(p):
    """Comparable form of a paragraph: one entry per character with its flags (none for spaces), spaces collapsed, ends stripped;
    a footnote call is the entry ('fn',)."""
    out = []
    for r in p['runs']:
        if 'fn' in r: out.append(('fn',)); continue
        for c in r['t']:
            if c in ' \t\n':
                if out and out[-1] == (' ',): continue
                out.append((' ',))
            else:
                out.append((c,) + tuple(bool(r.get(k)) for k in FLAGS))
    while out and out[0] == (' ',): out.pop(0)
    while out and out[-1] == (' ',): out.pop()
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        d = read_md(sys.argv[2]); print(len(d['paras']), 'paragraphs,', len(d['footnotes']), 'footnotes')
