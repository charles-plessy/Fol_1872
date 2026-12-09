"""outline.py in.pdf out.pdf: the bookmarks (outline) of the English PDF files, found from the text and its fonts:
title; Anatomy (the keywords of the general part); each genus with its keywords and species (and the keywords of a species);
classification; bibliography; explanation of the plates with plates I-XI; list of letters; the plates (if any); the notes and
their sections. Each bookmark opens its page at the height of the heading."""
import sys, re, warnings
warnings.filterwarnings('ignore')
import pymupdf, pikepdf
src, out = sys.argv[1:3]
d = pymupdf.open(src); N = len(d)
lines = []                                                    # (page, top, text, fonts)
for p in range(N):
    for b in d[p].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t: lines.append((p, l['bbox'][1], t, l['spans'], l['bbox'][0]))
def cap(s): return s[:1].upper() + s[1:]
ev = []                                                       # (level-kind, title, page, top)
plates_pages = [p for p in range(N) if not d[p].get_text().strip() and p > 50 and p < N - 1]
notes_start = next(p for p in range(N) if d[p].get_text().strip().startswith('Notes'))
left = {}
for p, y, t, spans, x0 in lines:
    if spans and spans[0]['size'] > 9 and y > 140: left[p] = min(left.get(p, 1e9), x0)
for p, y, t, spans, x0 in lines:
    if p >= notes_start:
        if t.startswith('About ') and t.endswith('.') or t.startswith('About ') and t.endswith(').'): ev.append(('note', t.rstrip('.'), p, y))
        continue
    if p == 0 and t.startswith('STUDIES'): ev.append(('top', 'Studies on the Appendicularians of the Strait of Messina', p, y)); continue
    pf = [s for s in spans if 'Playfair' in s['font'] and s['text'].strip()]
    if pf:
        k = ' '.join(s['text'].strip() for s in pf); ev.append(('kw', cap(k), p, y))
    if any('Besley' in s['font'] for s in spans):
        g = re.match(r'Genus (\w+)(.*)$', t); ev.append(('genus', 'Genus ' + cap(g.group(1).lower()) + g.group(2).rstrip('.'), p, y)); continue
    if re.fullmatch(r'(Oikopleura|Fritillaria|Kowalewskia) [a-z]+( \d)?(, n\. sp\.)?[.,]?', t.replace('­', '')) and x0 > left.get(p, 0) + 40 and abs(spans[0]['size'] - 12.8) < 0.2:   # centred, not the end of a paragraph
        ev.append(('species', re.match(r'\w+ \w+', t).group(0), p, y)); continue
    if t.startswith('In summary, all Appendicularians'): ev.append(('top', 'Classification of the Appendicularians', p, y))
    elif t == 'BIBLIOGRAPHY': ev.append(('top', 'Bibliography', p, y))
    elif t.startswith('EXPLANATION OF THE PLATES'): ev.append(('top', 'Explanation of the plates', p, y))
    elif re.fullmatch(r'Plate [IVX]+\.', t): ev.append(('plate', t.rstrip('.'), p, y))
    elif t.startswith('The letters designate the same organs'): ev.append(('top', 'List of letters', p, y))
# the general part: keywords before the first genus go under "Anatomy"
first_genus = next(i for i, e in enumerate(ev) if e[0] == 'genus'); first_kw = next(i for i, e in enumerate(ev) if e[0] == 'kw')
ev.insert(first_kw, ('top', 'Anatomy', ev[first_kw][2], ev[first_kw][3]))
pdf = pikepdf.open(src)
H = lambda p: float(pdf.pages[p].mediabox[3])
def item(title, p, y): return pikepdf.OutlineItem(title, p, 'XYZ', left=0, top=min(H(p), H(p) - y + 14))
with pdf.open_outline() as ol:
    ol.root.clear(); cur_top = cur_genus = cur_species = None; expl = None
    for kind, title, p, y in ev:
        it = item(title, p, y)
        if kind == 'top': ol.root.append(it); cur_top = it; cur_genus = cur_species = None; expl = it if title.startswith('Explanation') else None
        elif kind == 'genus': ol.root.append(it); cur_genus = it; cur_species = None; cur_top = it
        elif kind == 'species': cur_genus.children.append(it); cur_species = it
        elif kind == 'kw': (cur_species or cur_genus or cur_top).children.append(it)
        elif kind == 'plate': expl.children.append(it)
    if plates_pages or any(not d[p].get_text().strip() for p in range(54, notes_start)):
        pp = [p for p in range(54, notes_start)]
        if pp:
            top = item('Plates', pp[0], 0); ol.root.append(top)
            R = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
            for i, p in enumerate(pp): top.children.append(pikepdf.OutlineItem('Plate ' + R[i], p))
    notes = item('Notes', notes_start, 0); ol.root.append(notes)
    for kind, title, p, y in ev:
        if kind == 'note': notes.children.append(item(title, p, y))
pdf.save(out)
def show(items, ind=0):
    for i in items:
        print('  ' * ind + i.title, ''); show(i.children, ind + 1)
with pikepdf.open(out) as q, q.open_outline() as o:
    n = 0
    def cnt(items):
        global n
        for i in items: n += 1; cnt(i.children)
    cnt(o.root); print(out, n, 'bookmarks'); show(o.root) if '-v' in sys.argv else None
