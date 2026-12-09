"""make_v1.py [--append] [name ...]: pages of notes for the eight PDF files of the edition (English and French, each as vector,
vector with plates, raster with plates; French scanned PDF with its text layer), appended at their end.
Order: about this document; about the text; about this PDF file (technical, last). The Word documents are not mentioned."""
import sys; sys.path.insert(0, '/home/claude/notes'); from mknotes import *
exec(open(H + 'make_all.py').read().split('jobs = [')[0].split("EN = doc_paras")[0])          # imports only
exec('\n'.join(l for l in open(H + 'make_all.py').read().split('jobs = [')[0].split('\n') if not l.startswith('EN = doc_paras')))
def about(items): return [('head', 'About this PDF file.')] + [('item', '— ' + t) for t in items]
SIG = ('sig', 'Charles Plessy, December 2022 and December 2026.')
def fr(prefix): return note('fr', prefix)                    # a paragraph of the French notes (Markdown), by its first words
def fix(t, pairs):
    for a, b in pairs:
        assert a in t, a
        t = t.replace(a, b)
    return t
FR_DOC = [('head', 'About this document.'), ('par', fr('The manuscript from which this text was extracte')), SIG]
# --- English ---
EN_FIGS_RASTER = 'The inset figures, the two ornaments, the swelled rule and the braces of the key are images cut from the scans, with the paper made white.'
EN_FIGS_VECTOR = EN_VECTOR[0]
LETTERS = 'In the figures%s, the engraved reference letters were erased and replaced by letters drawn from the typeface GFS Didot Italic, with the readings of the text layer of Fol\\_1872\\_FR\\_OCR.pdf. The figure numbers%s are those of the engraving, as is the monogram in figure 2.'
PL_VECTOR = EN_VECTOR[1]
PL_RASTER = 'The plates follow the text, one plate per page, each at the size of its 600-dpi scan. They are cleaned images of the scans in shades of grey: the paper is made white and the stains of the paper were removed; the engraved reference letters are kept.'
NOPL = 'The plates are not included.'
EN_VAR = {'vector': [EN_FIGS_VECTOR, LETTERS % ('', ''), NOPL],
          'vector_plates': [EN_FIGS_VECTOR, PL_VECTOR, LETTERS % (' and the plates', ', the captions and the signatures of the plates')],
          'raster_plates': [EN_FIGS_RASTER, PL_RASTER]}
# --- French typeset ---
FR_TEXT = [('head', 'About the text.'),
 ('item', '— The text is that of the print of 1872, with its spelling, its abbreviations, its names (for instance Allmann, Kowalewskaia, aplostoma, ectothélium, endothélium) and its measurements. Where the print writes Oikopleura and dioica with a diaeresis (Oïkopleura, dioïca), so does this file.'),
 ('item', '— ' + fix(fr('Printed typographic errors that are corrected in')[2:].strip(), [('Printed typographic errors that are corrected in this document are corrected in the text layer too', 'A few typographic errors of the print are corrected'), ('which the text layer has as', 'which this file has as')]))]
FR_PDF_A = [fix(FR_TYPESET[0], []),
 'The text is the same as that of the text layer of Fol\\_1872\\_FR\\_OCR.pdf, the scanned copy of the memoir with its rebuilt text layer.']
FR_FIGS_RASTER = 'The inset figures, the ornaments, the swelled rule and the braces are images cut from the scans, with the paper made white.'
FR_FIGS_VECTOR = 'The inset figures, the ornaments, the swelled rule and the braces are vector drawings traced from the scans (the 600-dpi scans for the figures except figure 9; for figure 9, the ornaments, the rule and the braces, the page images of Fol\\_1872\\_FR\\_OCR.pdf).'
FR_VAR = {'vector': [FR_FIGS_VECTOR, LETTERS % ('', ''), NOPL],
          'vector_plates': [FR_FIGS_VECTOR, PL_VECTOR, LETTERS % (' and the plates', ', the captions and the signatures of the plates')],
          'raster_plates': [FR_FIGS_RASTER, PL_RASTER]}
MADE_FR = ['The file was made with the assistance of Claude (Anthropic) in November and December 2026.']
# --- French scanned PDF ---
OCR_TEXT = [('head', 'About the transcription of the text layer.')] + [('item', fr(p)) for p in ('I added accents on the capital letters that were', 'I ensured that all Greek letters are from the Un', 'In list items such as 1º, 2º, etc. I used the Un')] + [
 ('item', fr('I replaced simple quotes by apostrophe signs (’,')), ('item', fr('I corrected some typographic errors in order to ')),
 ('item', fix(fr('I have transformed the small capitals of the aut'), [(' This RTF document does not appear to support small capitals, but if PDF documents do so, they should be formatted as such.', '')])),
 ('item', fr('I used Unicode characters for fractions such as ')),
 ('item', fix(fr('The text layer keeps the original text of 1872. '), [('It follows the conventions listed above under “About the corrections for OCR”, but not the extra corrections of this document. One convention is not followed: where this document has a non‐breakable space, the text layer has an ordinary space (U+0020), because the software that writes the layer replaces U+00A0 by U+0020. A search typed with ordinary spaces therefore finds the text.', 'It follows the conventions listed above. Spaces are ordinary spaces (U+0020), also after “Fig.” and before question marks, colons and semicolons, so that a search typed with ordinary spaces finds the text.'),
                        ('(for instance “0,03 mm” where this document has “30 μm”, “1 ½ mm” where it has “1,5 mm”, “0,95” without a unit,', '(for instance “0,03 mm”, “1 ½ mm”, “0,95” without a unit,')])),
 ('item', fix(fr('Printed typographic errors that are corrected in'), [('Printed typographic errors that are corrected in this document are corrected in the text layer too', 'A few typographic errors of the print are corrected in the text layer')])),
 ('item', fix(fr('Words that are split at the end of a line carry '), [('All other hyphens are U+2010 as in this document,', 'All other hyphens are U+2010,')])),
 ('item', fr('The calls to footnotes are superscript digits pr')),
 ('item', fix(fr('Running heads and page numbers are transcribed a'), [('have the letter case of this document', 'are in upper and lower case')])),
 ('item', fr('For each inset figure, the text layer contains t'))]
OCR_PDF = FR_OCR + [fix(fr('In November 2026, the text layer of the scanned '), [('the text was taken from this document and compared', 'the text was taken from the corrected OCR text of 2022 and compared')]),
 fix(fr('In each page, the text is stored in this order: '), [('; this document has it column by column', '')])[2:].strip(), fr('Poppler (Evince, pdftotext) derives the reading ')[2:].strip(), fr('The invisible box of each word covers the printe')[2:].strip(),
 fix(fr('On pages 494 to 499 (end of the list of literatu'), [(' The rows of this list were built from the scan and from the list of this document, with “ectothélium” where the print has it.', '')])[2:].strip(),
 fr('On each plate (pages 57, 59, … 77 of the PDF fil')[2:].strip(), fix(fr('The numbers of the figures and the letters of th'), [('Primes are written as in this document', 'Primes are written with the prime sign U+2032')])[2:].strip(), fr('In the file, the texts of a plate are stored in ')[2:].strip(), fr('The blank pages between the plates (pages 56, 58')[2:].strip()]
OCR_PDF = [t[2:].strip() if t.startswith('—') else t for t in OCR_PDF]
OCR_PDF[1] = OCR_PDF[1].replace(' it is described below under “About the text layer (OCR) of the PDF file”.', ' it is described in this section and in the one above.')
V = '/home/claude/versions/'; Ou = '/mnt/user-data/outputs/'
jobs = []
for v in ('vector', 'vector_plates', 'raster_plates'):
    jobs.append(('notes_EN_' + v, [('title', 'Notes')] + EN_NOTES + about(EN_PDF_A + EN_VAR[v] + MADE), 662.5, 825.8, Ou + 'Fol_1872_EN_%s.pdf' % v, V + 'Fol_1872_EN_%s.pdf' % v))
    jobs.append(('notes_FR_' + v, [('title', 'Notes')] + FR_DOC + FR_TEXT + about(FR_PDF_A + FR_VAR[v] + MADE_FR), 657.6, 822, Ou + 'Fol_1872_FR_%s.pdf' % v, V + 'Fol_1872_FR_%s.pdf' % v))
jobs.append(('notes_FR_OCR', [('title', 'Notes')] + FR_DOC + OCR_TEXT + about(OCR_PDF), 657.6, 822, Ou + 'Fol_1872_FR_OCR.pdf', H + 'Fol_1872_FR_OCR_base.pdf'))
names = [a for a in sys.argv[1:] if not a.startswith('--')]
for name, secs, pw, ph, out, src in jobs:
    if names and name not in names: continue
    f = build(name, secs, pw, ph)
    if '--append' in sys.argv: print('  appended:', appendnotes(src, f, out, 'Notes'))
