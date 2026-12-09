"""make_all.py: the pages of notes of the four PDF files, appended at their end."""
import sys; sys.path.insert(0, '/home/claude/notes'); from mknotes import *
EN = doc_paras(H + 'en.json'); FR_ALL = doc_paras(H + 'fr.json'); FR_NOLAYER = doc_paras(H + 'fr.json', skip_sections=('About the text layer',))
def about(items): return [('head', 'About this PDF file.')] + [('item', '— ' + t) for t in items]
INTRO_EN = 'The notes that follow are those at the head of the Word document Fol\\_1872\\_EN.docx, from which the text of this file was set. In them, “this document” is that Word document, and page numbers are those of the original print.'
EN_TYPESET = [
 'This file sets the English translation of Hermann Fol’s memoir, as corrected in December 2026 (Fol\\_1872\\_EN.docx), in the manner of the original print of 1872 (Mémoires de la Société de physique et d’histoire naturelle de Genève, tome XXI, 2\\textsuperscript{me} partie, pages 445–499). The size of the page, the width and height of the text block, the type sizes, the line spacing, the running heads, the footnotes and the placing of the inset figures follow the original pages. The lines and the pages are new: the pages are numbered 1–54, and the page numbers cited in the text and in the notes below are those of the original.',
 'The typeface is Fol 1872 Regular, drawn in 2026 from the scans of the original print. Italics, the bold italics of the keywords, the bold type of the headings of genera, Greek letters and a few signs are set in other typefaces under the SIL Open Font License (Old Standard, Playfair Display, Besley, GFS Porson). These notes are set in GFS Didot.',
]
EN_IMAGES = ['The inset figures, the two ornaments, the swelled rule and the braces of the key are images cut from the scans, with the paper made white. The plates are not included.']
EN_VECTOR = ['The inset figures, the two ornaments, the swelled rule and the braces of the key are vector drawings traced from the scans (the 600-dpi scans for the figures except figure 9; for figure 9, the ornaments, the rule and the braces, the page images of Fol\\_1872\\_FR\\_OCR.pdf).',
 'The plates follow the text, one plate per page, each at the size of its 600-dpi scan. They are vector drawings traced from the scans: each dot or stroke of the engraving is a filled shape in one of five greys, and the stains of the paper were left out.',
 'In the figures and the plates, the engraved reference letters were erased and replaced by letters drawn from the typeface GFS Didot Italic, with the readings of the text layer of Fol\\_1872\\_FR\\_OCR.pdf. The figure numbers, the captions and the signatures of the plates, and the monogram in figure 2, are those of the engraving.']
MADE = ['The file was made with the assistance of Claude (Anthropic) in December 2026.']
fr_intro = lambda extra: 'The notes that follow are those at the head of the Word document Fol\\_1872\\_FR.docx%s. In them, “this document” is that Word document.' % extra
FR_TYPESET = ['This file sets pages 445–499 of the original print of 1872 again, line for line: each page has the size of its scan and carries the same lines at the same places, set in the typeface Fol 1872 Regular, drawn in 2026 from the scans of the print. Italics, bold types, Greek letters and a few signs are set in other typefaces under the SIL Open Font License (Old Standard, Playfair Display, Besley, GFS Porson). These notes are set in GFS Didot.',
 'The text is that of the text layer of Fol\\_1872\\_FR\\_OCR.pdf: the text of 1872, with its spelling, abbreviations and names, transcribed according to the conventions described below under “About the corrections for OCR”. The extra corrections of the Word document are not applied.',
 'The inset figures, the ornaments, the swelled rule and the braces are images cut from the scans, with the paper made white. The plates are not included.',
 'The file was made with the assistance of Claude (Anthropic) in November and December 2026.']
FR_OCR = ['This file is the scan of the copy of the memoir described below: pages 445–499 of tome XXI, 2\\textsuperscript{me} partie, of the Mémoires de la Société de physique et d’histoire naturelle de Genève (pages 1–55 of the file), followed by the eleven plates (pages 57, 59, … 77) and the blank pages between them.',
 'The scanned images are not changed. The text layer of pages 445–499 and of the plates was rebuilt in November 2026 with the assistance of Claude (Anthropic); it is described below under “About the text layer (OCR) of the PDF file”. These pages of notes were added in December 2026; they have no scanned image.']

EN_RAW = doc_paras(H + 'en.json')
_d = json.load(open(H + 'en.json'))['paras']
def para_tex(i): return runs_tex(_d[i]['runs'])
_ab = para_tex(2); _a = 'and edited it further for the use in other formats and for translation.'
assert _ab.count(_a) == 1
_ab = _ab.replace(_a, _a[:-1] + ', which was done in two rounds: Google Translate plus manual edits in 2022 and polishing of the English text with Claude Opus 5.5 in 2026.')
EN_NOTES = [('head', 'About this document.'), ('par', _ab), ('sig', 'Charles Plessy, December 2022 and December 2026.'),
 ('head', 'About the corrections to the text.')] + [('item', para_tex(i)) for i in (43, 45, 47, 55)] + [
]
EN_PDF_A = ['This file sets the English translation of Hermann Fol’s memoir in the manner of the original print of 1872 (Mémoires de la Société de physique et d’histoire naturelle de Genève, tome XXI, 2\\textsuperscript{me} partie, pages 445–499). The size of the page, the width and height of the text block, the type sizes, the line spacing, the running heads, the footnotes and the placing of the inset figures follow the original pages. The lines and the pages are new: the pages are numbered 1–54, and the page numbers cited in the text and in these notes are those of the original.',
 'Latin names are upright, as in the original print; italics are used where the print has them (reference letters, figure numbers, the key of the family).',
 'The typeface is Fol 1872 Regular, drawn in 2026 from the scans of the original print. Italics, the bold italics of the keywords, the bold type of the headings of genera, Greek letters and a few signs are set in other typefaces under the SIL Open Font License (Old Standard, Playfair Display, Besley, GFS Porson). These notes are set in GFS Didot.']
jobs = [
 ('notes_en_typeset', [('title', 'Notes')] + EN_NOTES + about(EN_PDF_A + EN_IMAGES + MADE), 662.5, 825.8, '/mnt/user-data/outputs/Fol_1872_EN_typeset.pdf.tmp', '/home/claude/en/tex/fol_en.pdf'),
 ('notes_en_plates', [('title', 'Notes')] + EN_NOTES + about(EN_PDF_A + EN_VECTOR + MADE), 662.5, 825.8, '/mnt/user-data/outputs/Fol_1872_EN_typeset_with_plates.pdf.tmp', '/home/claude/en/tex/fol_en_vec.pdf'),
 ('notes_fr_typeset', [('title', 'Notes')] + about(FR_TYPESET) + [('par', fr_intro(', except the section on the text layer, which concerns Fol\\_1872\\_FR\\_OCR.pdf'))] + FR_NOLAYER, 657.6, 822, '/mnt/user-data/outputs/Fol_1872_FR_typeset.pdf.tmp', '/home/claude/notes/Fol_1872_FR_typeset_base.pdf'),
 ('notes_fr_ocr', [('title', 'Notes')] + about(FR_OCR) + [('par', fr_intro(''))] + FR_ALL, 657.6, 822, '/mnt/user-data/outputs/Fol_1872_FR_OCR.pdf.tmp', '/home/claude/notes/Fol_1872_FR_OCR_base.pdf'),
]
for name, secs, pw, ph, out, src in jobs:
    names = [a for a in sys.argv[1:] if not a.startswith('--')]
    if names and name not in names: continue
    f = build(name, secs, pw, ph)
    if '--append' in sys.argv: print('  appended:', appendnotes(src, f, out.replace('.tmp', ''), 'Notes'))
