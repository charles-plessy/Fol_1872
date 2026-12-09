"""Style of every character of every typeset word, as the print has it:
r roman, i italic, b bold (slab serif), B bold italic (fat face), s small capital from a lower-case letter, S small capital from a capital,
g Greek, x other glyph the font lacks, u superior.
Italic comes from the measured slant of the printed word (the Word document italicises names that the print sets upright);
for words of one or two letters the Word document decides. Bold comes from the Word document, small capitals from the print."""
import sys, json, pickle, collections, unicodedata
sys.path.insert(0, '/home/claude/font'); import ink, pipe
D = '/home/claude/repro/'
FONT = pipe.load('R1.pkl'); FONT.pop('_info', None); HAVE = {k for k in FONT if len(k) == 1}
GREEK = lambda c: 0x370 <= ord(c) <= 0x3FF
def load():
    return pickle.load(open(D + 'styles.pkl', 'rb')), pickle.load(open(D + 'slant.pkl', 'rb')), pickle.load(open(D + 'smallcaps.pkl', 'rb'))['accepted']
def height_test():
    """Verdicts of the height-profile test (sccheck.py; it needs the type sizes of a first layout run). Empty on the first run."""
    import os
    return pickle.load(open(D + 'sccheck.pkl', 'rb')) if os.path.exists(D + 'sccheck.pkl') else {}
INITIAL = lambda t: all(len(p.strip('.')) <= 1 for p in t.replace('‐', '-').split('-')) and t.endswith('.')         # A.  T.-H.
def structure(P):
    """Lines with a fixed typographic form: entries of the list of literature (author in small capitals up to the first dash),
    headings of species (genus in capitals and small capitals, species in small capitals), headings of genera (bold), signature lines."""
    lines = P['lines']; out = {}
    txt = [' '.join(w['text'] for w in l['words']) for l in lines]
    lit = next((i for i, t in enumerate(txt) if t.strip() == 'LITTÉRATURE'), None); expl = next((i for i, t in enumerate(txt) if t.startswith('EXPLICATION DES PLANCHES')), None)
    zone = range(lit + 1, len(lines)) if lit is not None else (range(1, expl) if (expl is not None and P['printed'] == 494) else range(0))
    zl = [i for i in zone if lines[i].get('role') in ('foot', 'body') and lines[i]['words']]
    if zl:
        left = min(lines[i]['words'][0]['x0'] for i in zl)
        for i in zl:
            ws = lines[i]['words']
            if ws[0]['x0'] - left > 0.8 * max(lines[i]['asc'], 20): continue                  # continuation line (hanging indent)
            dash = next((j for j, w in enumerate(ws) if w['text'] == '—'), None)
            if not dash: continue                                                            # no author before a dash ("— * Bemerkungen ...")
            for j in range(dash):
                t = ws[j]['text']
                if t == '*' or INITIAL(t): continue
                out[(i, j)] = ('name', t[0].isupper() and (sum(c.isalpha() for c in t) > 3 or j + 1 == dash))      # particles (de, et) are small capitals throughout
    for i, l in enumerate(lines):
        ws = l['words']
        if not ws or l.get('role') == 'figletter': continue
        t0 = ws[0]['text']; caps = lambda t: sum(c.isalpha() for c in t) >= 4 and t == t.upper()
        if txt[i].strip() == 'LITTÉRATURE' or txt[i].startswith('EXPLICATION DES PLANCHES') or (P['printed'] == 445 and l.get('role') is None and i <= 4):
            for j in range(len(ws)): out[(i, j)] = ('display', None)                           # display type: set in capitals of the font, fitted in height and width
        elif t0 == 'Genre' and len(ws) <= 4:
            for j in range(len(ws)): out[(i, j)] = ('genre', None)
        elif l.get('role') == 'body' and caps(t0) and len(ws) <= 7 and txt[i].strip() not in ('LITTÉRATURE',) and not txt[i].startswith('EXPLICATION'):
            for j, w in enumerate(ws):
                if caps(w['text']): out[(i, j)] = ('species', j == 0)
        elif l.get('role') == 'sign' or (l.get('role') is None and t0 == 'Tome'):
            for j, w in enumerate(ws):
                if w['text'].strip('.,') in ('Tome', 'Partie') or (w['text'].strip('.,').isalpha() and w['text'].isupper()): out[(i, j)] = ('sign', False)
    return out
def word_styles():
    st, sl, scw = load(); out = {}; cnt = collections.Counter(); roman_ok = set(); HT = height_test()
    for c in 'ABCD':
        for g in pipe.load(f'align2_{c}.pkl'):
            if g['ok'] and g['hyp'] == 'text': roman_ok.add((g['pno'], g['li'], g['wi']))
    # first round: words that are certainly italic (three letters or more and slanted; or marked lower-case reference letters)
    strong = set()
    for P in ink.layers():
        for li, l in enumerate(P['lines']):
            if l.get('role') == 'figletter': continue
            for wi, w in enumerate(l['words']):
                k = (P['pno'], li, wi); t = w['text'].replace('\u200b', ''); fl = st.get(k) or [''] * len(w['text'])
                nalpha = sum(c.isalpha() and not GREEK(c) for c in t); slant = sl.get(k, (0.0, 0))[0]
                low_latin = len(fl) == len(w['text']) and any(c.isalpha() and c.islower() and not GREEK(c) and 'i' in f for c, f in zip(w['text'], fl))
                def upright_name(j):                                   # a neighbour of three letters or more, italic in the Word document, upright in the print
                    if not (0 <= j < len(l['words'])): return False
                    tj = l['words'][j]['text']; kj = (P['pno'], li, j); fj = st.get(kj) or []; nj = sum(c.isalpha() and not GREEK(c) for c in tj)
                    return nj >= 3 and len(fj) == len(tj) and sum(1 for c, f in zip(tj, fj) if c.isalpha() and 'i' in f) >= 0.5 * nj and sl.get(kj, (0.0, 0))[0] < 0.14
                if (nalpha >= 3 and slant >= 0.14) or (nalpha < 3 and low_latin and not (upright_name(wi - 1) or upright_name(wi + 1))): strong.add(k)
    for P in ink.layers():
        fixed = structure(P)
        for li, l in enumerate(P['lines']):
            role = l.get('role')
            if role == 'figletter': continue
            for wi, w in enumerate(l['words']):
                k = (P['pno'], li, wi); t = w['text'].replace('\u200b', ''); fl = st.get(k) or [''] * len(w['text'])
                if len(fl) != len(w['text']): fl = [''] * len(w['text'])
                fl = [f for c, f in zip(w['text'], fl) if c != '\u200b']
                nalpha = sum(c.isalpha() and not GREEK(c) for c in t); slant = sl.get(k, (0.0, 0))[0]; docx_i = any('i' in f for f in fl); bold = [('b' in f) for f in fl]
                near = ((P['pno'], li, wi - 1) in strong) or ((P['pno'], li, wi + 1) in strong)
                italic = k in strong or (nalpha < 3 and slant >= 0.14 and near and any(c.isalnum() for c in t))
                sc = None; letters = [c for c in t if c.isalpha()]; capitalised = len(letters) >= 2 and letters[0].isupper() and all(c.islower() for c in letters[1:])
                if role == 'head' and nalpha >= 2: sc = dict(first_full=False, head=True)
                elif k in scw: sc = dict(first_full=True if capitalised else scw[k]['first_full'])
                elif role in ('sign', None) and t.strip('.,') in ('Tome', 'Partie'): sc = dict(first_full=True)
                elif any('s' in f for f in fl) and not any(bold) and k not in roman_ok and not italic and nalpha >= 3: sc = dict(first_full=True, from_docx=True)
                ht = (HT.get(k) or {}).get('v'); form = fixed.get((li, wi)); genre = bool(form and form[0] == 'genre')
                if sc is not None and not sc.get('head') and ht == 'lc' and not t.isupper(): sc = None      # ascenders or descenders seen: lower case in the print
                if any(bold) or italic: sc = None
                if form and form[0] in ('name', 'species', 'sign'): sc = dict(first_full=bool(form[1]), form=form[0]); italic = False; bold = [False] * len(bold)
                if genre: sc = None; italic = False; bold = [True] * len(bold)
                elif any(bold): italic = True                                                 # emphasised words are set in a bold italic (fat face) throughout
                chars = []; first_alpha = next((i for i, ch in enumerate(t) if ch.isalpha()), -1)
                di = sum(1 for c, f in zip(t, fl) if c.isalpha() and 'i' in f); part_italic = nalpha >= 3 and 0.5 * nalpha <= di < nalpha      # the Word document italicises only a part of the word (l'Astrolabe)
                for j, (c, f) in enumerate(zip(t, fl)):
                    if GREEK(c): s_ = 'g'
                    elif c in '¹²': s_ = 'u'
                    elif c in '\xa0 ': s_ = 'r'
                    elif genre: s_ = 'b'
                    elif bold[j]: s_ = 'B'                                                    # the emphasised word itself; an elided article before it and a comma after it are roman
                    elif any(bold): s_ = 'r' if (c in HAVE or c in '-‐') else 'x'
                    elif italic and (('i' in f) if (docx_i and (nalpha < 3 or part_italic)) else (c.isalnum() or c in '.’')): s_ = 'i'
                    elif sc is not None and c.isalpha(): s_ = 'r' if (j == first_alpha and sc['first_full']) else 's'
                    elif c in HAVE or c in '-‐': s_ = 'r'
                    else: s_ = 'x'
                    chars.append((c, ('S' if c.isupper() else 's') if s_ == 's' else s_))       # S: a capital of the text shown as a small capital
                out[k] = dict(chars=chars, sc=sc, italic=italic, bold=any(bold), form=form[0] if form else None); cnt.update(set(s for c, s in chars))
    return out, cnt
if __name__ == '__main__':
    out, cnt = word_styles(); pickle.dump(out, open(D + 'wordstyle.pkl', 'wb')); print('words with each style:', dict(cnt))
    x = collections.Counter(c for v in out.values() for c, s in v['chars'] if s == 'x'); print('characters set in the other font:', dict(x))
    it = collections.Counter(''.join(c for c, s in v['chars']) for v in out.values() if v['italic']); print('italic words', sum(it.values()), it.most_common(60))
    scs = collections.Counter(''.join(c for c, s in v['chars']) for v in out.values() if v['sc'] and not v['sc'].get('head')); print('small-capital words', sum(scs.values()), scs.most_common(50))
