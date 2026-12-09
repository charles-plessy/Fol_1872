"""outline2.py LANG in.pdf out.pdf [--ocr typeset.pdf]: bookmarks of the PDF files of the edition, found from the text and its fonts.
LANG en or fr. Title; anatomy (keywords of the general part); each genus with its keywords and species (keywords of a species under
it); classification; bibliography; explanation of the plates with plates I-XI; list of letters; the plates (if any); the notes and
their sections. Each bookmark opens its page at the height of the heading.
--ocr: for the scanned French PDF, whose pages 1-55 have the same size and layout as those of the French re-typeset: the bookmarks
of the text are taken from the re-typeset (given), the plates are pages 57, 59, ... 77, the notes follow."""
import sys, re, warnings
warnings.filterwarnings('ignore')
import pymupdf, pikepdf
lang, src, out = sys.argv[1:4]; ocr = sys.argv[sys.argv.index('--ocr') + 1] if '--ocr' in sys.argv else None
R = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
L = dict(en=dict(title='Studies on the Appendicularians of the Strait of Messina', anat='Anatomy', cls='Classification of the Appendicularians',
                 bib='Bibliography', expl='Explanation of the plates', letters='List of letters', plates='Plates', plate='Plate'),
         fr=dict(title='Études sur les Appendiculaires du détroit de Messine', anat='Anatomie', cls='Classification des Appendiculaires',
                 bib='Littérature', expl='Explication des planches', letters='Liste des lettres', plates='Planches', plate='Planche'))[lang]
def cap(s): s = s.strip(); return s[:1].upper() + s[1:]
def lines_of(d, rng):
    out = []
    for p in rng:
        for b in d[p].get_text('dict')['blocks']:
            for l in b.get('lines', []):
                t = ''.join(s['text'] for s in l['spans']).strip()
                if t: out.append((p, l['bbox'][1], t, l['spans'], l['bbox'][0]))
    return out
def text_events(d, last):
    ev = []; lines = lines_of(d, range(last)); left = {}
    for p, y, t, spans, x0 in lines:
        if spans and spans[0]['size'] > 9 and y > 140: left[p] = min(left.get(p, 1e9), x0)
    for p, y, t, spans, x0 in lines:
        if p == 0 and t.startswith(('STUDIES', 'ÉTUDES')) and not ev: ev.append(('top', L['title'], p, y)); continue
        if any('Besley' in s['font'] for s in spans):
            g = re.match(r'(Genus|Genre)\s+(\w+)(.*)$', t); ev.append(('genus', g.group(1) + ' ' + cap(g.group(2).lower()) + g.group(3).rstrip('.'), p, y)); continue
        pf = [s for s in spans if 'Playfair' in s['font'] and s['text'].strip()]
        if pf: ev.append(('kw', cap(re.sub(r'\s+', ' ', ' '.join(s['text'].strip() for s in pf))), p, y))
        tt = t.replace('­', '')
        if lang == 'en':
            if re.fullmatch(r'(Oikopleura|Fritillaria|Kowalewskia) [a-z]+( \d)?(, n\. sp\.)?[.,]?', tt) and x0 > left.get(p, 0) + 40 and abs(spans[0]['size'] - 12.8) < 0.2:
                ev.append(('species', re.match(r'\w+ \w+', tt).group(0), p, y)); continue
        else:
            m = re.fullmatch(r'(OIKOPLEURA|FRITILLARIA|KOWALEWSKAIA) ([A-Z]+)\s*\d?(, n\. sp\.)?\.?', tt)
            if m and spans[0]['size'] > 12.3: ev.append(('species', m.group(1).capitalize() + ' ' + m.group(2).lower(), p, y)); continue
        if t.startswith(('In summary, all Appendicularians', 'En résumé, toutes les Appendiculaires')): ev.append(('top', L['cls'], p, y))
        elif t in ('BIBLIOGRAPHY', 'LITTÉRATURE'): ev.append(('top', L['bib'], p, y))
        elif t.startswith(('EXPLANATION OF THE PLATES', 'EXPLICATION DES PLANCHES')): ev.append(('top', L['expl'], p, y))
        elif re.fullmatch(r'(Plate|Planche) [IVX]+\.', t): ev.append(('plate', t.rstrip('.'), p, y))
        elif t.startswith(('The letters designate the same organs', 'Les lettres désignent les mêmes organes')): ev.append(('top', L['letters'], p, y))
    i = next(i for i, e in enumerate(ev) if e[0] == 'kw'); ev.insert(i, ('top', L['anat'], ev[i][2], ev[i][3]))
    return ev
d = pymupdf.open(src); N = len(d)
notes_start = next(p for p in range(N) if d[p].get_text().strip().startswith('Notes'))
ntext = 55 if (ocr or lang == 'fr') else 54
if ocr: dt = pymupdf.open(ocr); ev = text_events(dt, 55); plates = list(range(56, 77, 2))
else: ev = text_events(d, ntext); plates = list(range(ntext, notes_start))
notes = [('note', t.rstrip('.'), p, y) for p, y, t, s, x in lines_of(d, range(notes_start, N)) if t.startswith('About ') and t.endswith('.')]
pdf = pikepdf.open(src); H = lambda p: float(pdf.pages[p].mediabox[3])
def item(title, p, y): return pikepdf.OutlineItem(title, p, 'XYZ', left=0, top=min(H(p), H(p) - y + 14))
with pdf.open_outline() as ol:
    ol.root.clear(); cur_top = cur_genus = cur_species = expl = None
    for kind, title, p, y in ev:
        it = item(title, p, y)
        if kind == 'top': ol.root.append(it); cur_top = it; cur_genus = cur_species = None; expl = it if title == L['expl'] else expl
        elif kind == 'genus': ol.root.append(it); cur_genus = cur_top = it; cur_species = None
        elif kind == 'species': cur_genus.children.append(it); cur_species = it
        elif kind == 'kw': (cur_species or cur_genus or cur_top).children.append(it)
        elif kind == 'plate': expl.children.append(it)
    if plates:
        top = item(L['plates'], plates[0], 0); ol.root.append(top)
        for i, p in enumerate(plates): top.children.append(pikepdf.OutlineItem(L['plate'] + ' ' + R[i], p))
    nt = item('Notes', notes_start, 0); ol.root.append(nt)
    for kind, title, p, y in notes: nt.children.append(item(title, p, y))
pdf.save(out)
def show(items, ind=0):
    for i in items: print('  ' * ind + i.title); show(i.children, ind + 1)
with pikepdf.open(out) as q, q.open_outline() as o:
    n = [0]
    def cnt(items):
        for i in items: n[0] += 1; cnt(i.children)
    cnt(o.root); print(out.split('/')[-1], n[0], 'bookmarks')
    if '-v' in sys.argv: show(o.root)
