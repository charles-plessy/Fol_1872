"""Apply lists of corrections to the parsed English document.
An edit is (where, old, new) with where = 'E<paragraph index>' or 'fn<footnote id>'; old must occur exactly once in that paragraph
(ordinary spaces match no-break spaces, - matches the Unicode hyphen, ' matches the typographic apostrophe); (where, old, new, n) takes the n-th occurrence.
Other operations: (where, 'DELETE'), (where, 'SPLIT', text at which the new paragraph starts), (where, 'FNREF', text after which the call is put, id),
(where, 'SET', whole new text), ('fnNEW', id, text).
The replacement takes the character format of the first character it replaces."""
import json, copy, glob, importlib.util, sys, difflib, re
D = '/home/claude/en/work/'
FL = ('i', 'b', 'sc', 'sup', 'sub', 'u')
def norm(s): return s.replace(' ', ' ').replace('‐', '-').replace('‑', '-').replace('’', "'")
def ptext(p): return ''.join(r['t'] for r in p['runs'])
def chars(p):
    """Paragraph as a list of (character, flags) plus footnote calls as ('', flags+fn)."""
    out = []
    for r in p['runs']:
        fl = tuple(bool(r.get(k)) for k in FL)
        if 'fn' in r: out.append(('￼', fl, r['fn']))
        else: out += [(c, fl, None) for c in r['t']]
    return out
def unchars(cs):
    runs = []
    for c, fl, fn in cs:
        if fn is not None: runs.append(dict(t='', fn=fn, **dict(zip(FL, fl)))); continue
        if runs and 'fn' not in runs[-1] and tuple(bool(runs[-1][k]) for k in FL) == fl: runs[-1]['t'] += c
        else: runs.append(dict(t=c, **dict(zip(FL, fl))))
    return runs
class Doc:
    def __init__(self, path=D + 'en.json'):
        self.d = json.load(open(path)); self.log = []; self.errors = []
        self.P = {('E%d' % i): p for i, p in enumerate(self.d['paras'])}; self.order = ['E%d' % i for i in range(len(self.d['paras']))]
        for k, v in self.d['footnotes'].items(): self.P['fn' + k] = v[0]
        self.before = {k: ptext(p) for k, p in self.P.items()}
    def find(self, key, old, n=None):
        t = norm(ptext(self.P[key]).replace('￼', '')); 
        cs = chars(self.P[key]); t = norm(''.join(c for c, _, _ in cs)); o = norm(old); hits = []; i = t.find(o)
        while i >= 0: hits.append(i); i = t.find(o, i + 1)
        if not hits: self.errors.append((key, 'not found', old)); return None
        if len(hits) > 1 and n is None: self.errors.append((key, '%d occurrences' % len(hits), old)); return None
        return cs, hits[(n or 1) - 1]
    def apply(self, e):
        key = e[0]
        if key == 'fnNEW':
            self.d['footnotes'][e[1]] = [dict(style='FootnoteText', jc=None, ind=None, runs=[dict(t=' ' + e[2], i=False, b=False, sc=False, sup=False, sub=False, u=False)])]; self.P['fn' + e[1]] = self.d['footnotes'][e[1]][0]; self.before.setdefault('fn' + e[1], ''); return
        if key not in self.P: self.errors.append((key, 'no such paragraph', '')); return
        p = self.P[key]
        if e[1] == 'DELETE': p['deleted'] = True; return
        if e[1] == 'STYLE':                                                            # (where, 'STYLE', text, flags such as 'bi', 'i', 'sc' or '')
            r = self.find(key, e[2], e[4] if len(e) > 4 else None)
            if r is None: return
            cs, a = r; fl = tuple(k in e[3].replace('sc', 'S').replace('b', 'B') for k in ('i', 'B', 'S', '~', '~', '~'))
            for j in range(a, a + len(e[2])):
                if cs[j][2] is None: cs[j] = (cs[j][0], fl, None)
            p['runs'] = unchars(cs); return
        if e[1] == 'SET': fl = p['runs'][0] if p['runs'] else dict.fromkeys(FL, False); p['runs'] = [dict(t=e[2], **{k: bool(fl.get(k)) for k in FL})]; return
        if e[1] == 'SPLIT':
            r = self.find(key, e[2])
            if r is None: return
            cs, a = r; q = copy.deepcopy(p); p['runs'] = unchars(cs[:a]); q['runs'] = unchars(cs[a:])
            while p['runs'] and p['runs'][-1]['t'].strip() == '' and 'fn' not in p['runs'][-1]: p['runs'].pop()
            if p['runs']: p['runs'][-1]['t'] = p['runs'][-1]['t'].rstrip()
            nk = key + 'b'; self.P[nk] = q; self.order.insert(self.order.index(key) + 1, nk); self.before[nk] = ''; return
        if e[1] == 'FNREF':
            r = self.find(key, e[2])
            if r is None: return
            cs, a = r; a += len(e[2]); cs.insert(a, ('￼', (False,) * len(FL), e[3])); p['runs'] = unchars(cs); return
        old, new = e[1], e[2]; r = self.find(key, old, e[3] if len(e) > 3 else None)
        if r is None: return
        cs, a = r; self.replace_at(key, cs, a, len(old), new)
    def replace_at(self, key, cs, a, n, new, exact=False):
        p = self.P[key]; old = 'x' * n; nm = (lambda x: x) if exact else norm
        seg = cs[a:a + len(old)]; plain = (False,) * len(FL)
        # characters that stay keep their own format (and their no-break spaces and Unicode hyphens); new characters take the format of the
        # character they replace, or of the character before an insertion
        out = []; sm = difflib.SequenceMatcher(None, nm(''.join(c for c, _, _ in seg)), nm(new), autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == 'equal': out += seg[i1:i2]; continue
            out += [x for x in seg[i1:i2] if x[2] is not None]                           # a footnote call inside a replaced piece is kept
            if j2 > j1:
                if tag == 'replace': fl = seg[i1][1]
                else: fl = out[-1][1] if out else (cs[a - 1][1] if a else plain)
                if ' ' in new[j1:j2].strip() and (i2 == len(seg) or not any(seg[i2][1])): fl = plain if not any(seg[i2][1] if i2 < len(seg) else plain) and tag == 'insert' else fl
                out += [(c, fl, None) for c in new[j1:j2]]
        cs[a:a + len(old)] = out; p['runs'] = unchars(cs)
    def run(self, edits):
        for e in edits: self.apply(e)
    def resub(self, key, pat, repl, flags=0):
        """Regular-expression replacement in one paragraph (on the text as it is, no normalisation); returns the number of replacements."""
        n = 0; pos = 0
        while True:
            cs = chars(self.P[key]); t = ''.join(c for c, _, _ in cs); m = re.compile(pat, flags).search(t, pos)
            if not m: return n
            new = m.expand(repl) if isinstance(repl, str) else repl(m)
            if new != m.group(0): self.replace_at(key, cs, m.start(), m.end() - m.start(), new, exact=True); n += 1
            pos = m.start() + max(len(new), 1)
    def restyle(self, key, pat, flags_, group=0):
        """Set the character format of every match of a regular expression."""
        cs = chars(self.P[key]); t = ''.join(c for c, _, _ in cs); n = 0
        fl = tuple(k in flags_.replace('sc', 'S').replace('b', 'B') for k in ('i', 'B', 'S', '~', '~', '~'))
        for m in re.finditer(pat, t):
            for j in range(m.start(group), m.end(group)):
                if cs[j][2] is None and cs[j][1] != fl: cs[j] = (cs[j][0], fl, None); n += 1
        if n: self.P[key]['runs'] = unchars(cs)
        return n
def load_edits():
    out = []
    for f in sorted(glob.glob(D + 'edits_*.py')):
        spec = importlib.util.spec_from_file_location('m', f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); out += [(f.split('/')[-1],) + (e,) for e in m.EDITS]
    return out
if __name__ == '__main__':
    doc = Doc(); E = load_edits(); n0 = 0
    for f, e in E:
        k = len(doc.errors); doc.apply(e)
        if len(doc.errors) > k: print(f, doc.errors[-1])
    print(len(E), 'edits,', len(doc.errors), 'errors')
    json.dump(dict(paras=[doc.P[k] for k in doc.order], order=doc.order, footnotes=doc.d['footnotes']), open(D + 'en_edited.json', 'w'), ensure_ascii=False)
