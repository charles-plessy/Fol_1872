# Notes on the transcription of the print

`Fol_1872_original.md` is the text of pages 445–499 as printed in 1872, with its spelling, abbreviations, names and typographic errors, page by page and line by line.
It was made on 9 December 2026 by `scripts/text/original_md.py` from the text layer of the scanned PDF file (described below) and from the styles found in the print for the French re-typeset (`docs/typeset_fr.md`).

## Conventions of the Markdown file

- Each page starts with a comment that gives its number and its running head (`<!-- page 446: 446 ÉTUDES SUR LES -->`); the signature lines at the foot of pages 445, 453, 461, 469, 477, 485 and 493 are comments too.
- Each printed line is one line of the file, so that words divided at the end of a line keep their hyphen (`repré-` / `sentant`).
  The line breaks are soft: a Markdown viewer joins the lines of a paragraph with spaces.
- A line that is indented relative to the line above starts a paragraph.
  A paragraph that runs over a page break is divided there.
  Centred lines (title, headings) and the lines with leaders (explanation of the plates, list of the letters) are paragraphs of their own; the key of the family on page 492 is divided into its blocks.
- Within a page, the order is that of the text layer: body, footnotes, then the number and the legend of each figure.
  Each figure number is preceded by a link to the drawing (`![Fig. 4](../../figures/Fol_1872_fig4.svg)`), which is not part of the text layer.
- Styles are those of the print: *italic*, **bold** (slab serif of the headings of genera), ***bold italic*** (the wide heavy italic of the keywords), [small capitals]{.smallcaps} and ^superior^ letters and figures.
  Greek letters and other signs are written as characters.
- The letters engraved in the figures and on the plates are not included; they are in the text layer of the scanned PDF file.

## About the text layer (OCR) of the scanned PDF file

- In November 2026, the text layer of the scanned PDF was rebuilt for pages 445–499 and for the eleven plates, with the assistance of Claude (Anthropic).
  The positions of the words were measured on the scanned images.
  For pages 445–499, the text was taken from this document and compared, word by word, with a new OCR (Tesseract 5) and with the scans.
  The texts of the plates were read on the scans.

- The text layer keeps the original text of 1872.
  It follows the conventions listed above under “About the corrections for OCR”, but not the extra corrections of this document.
  One convention is not followed: where this document has a non‐breakable space, the text layer has an ordinary space (U+0020), because the software that writes the layer replaces U+00A0 by U+0020.
  A search typed with ordinary spaces therefore finds the text.
  The spellings of the print are kept (for instance protége, siége, accollées, au delà, culs‐de‐sacs, entraînent), as well as its abbreviations (Phal. intest., Ac. acét., Forsk.), its names (Allmann, Clavellina, Kowalewskaia, ectothélium, endothélium), the feminine gender of “cloaque”, and its measurements (for instance “0,03 mm” where this document has “30 μm”, “1 ½ mm” where it has “1,5 mm”, “0,95” without a unit, and two‐digit years such as “69”).
  The unit that the print sets as a superscript after the number is written “mm” after a space.
  On page 492 the print sets the unit between the whole number and the decimals (1, superscript mm, comma, 1); the text layer has “1 mm,1” there.
  The print writes Oikopleura and dioica with or without a diaeresis (Oïkopleura, dioïca); the text layer follows the print at each place.

- Printed typographic errors that are corrected in this document are corrected in the text layer too (for instance “éctothélium” on page 447, “extrémité postérieur” on page 459, “fig, 5” on page 476, “vesicule” on page 489 and “Fritillara formica” on page 496, which the text layer has as “ectothélium”, “extrémité postérieure”, “fig. 5”, “vésicule” and “Fritillaria formica”).

- Words that are split at the end of a line carry a hyphen‐minus (U+002D) at the split, not a soft hyphen (U+00AD).
  The PDF text extractors that were tested (Poppler, MuPDF and pdf.js) join the two parts of such a word when they are separated by a hyphen‐minus; with a soft hyphen, only MuPDF did.
  All other hyphens are U+2010 as in this document, so that every hyphen‐minus of the text layer marks a split at the end of a line.
  A word split at the end of a page, in the body or in a footnote, carries a zero width space (U+200B) after its hyphen‐minus; this prevents PDF software from joining it to the text that follows in the page (a footnote or the text of a figure).

- The calls to footnotes are superscript digits preceded by a space.
  They stand before the punctuation mark and are numbered anew on each page, as in the print.
  Each footnote starts with the same superscript digit.

- Running heads and page numbers are transcribed as printed, in capitals (ÉTUDES SUR LES, APPENDICULAIRES.).
  The title of page 445 and the signature lines (Tome XXI, 2me Partie.) have the letter case of this document; the numbers of the signatures (57 to 63) are included.

- For each inset figure, the text layer contains the number of the figure, the letters engraved in the drawing (Figs 6, 8 and 9 have none) and the legend as printed (for instance “Oik. cophocerca” in the legends of Figs 7 and 8, “Kowalewskaia tenuis” in the legend of Fig. 10).
  The letters (Roman and Greek) were read on the scans; each one is a separate word placed on the printed letter.
  The monogram of the draughtsman, arrows, handwritten annotations and ornaments are not transcribed.

- In each page, the text is stored in this order: running head, body, footnotes, then for each inset figure its number, its letters and its legend, and finally the signature line.
  The synoptic table of page 492 is stored in reading order (the family, the first tribe and its two genera, the second tribe and its genus), which is also the order in which Poppler reads it; this document has it column by column.
  On page 493 the list of literature follows the body.
  Software that follows the order of the file (PDFium, MuPDF, pdf.js, pypdf) therefore selects and extracts the main text without the text of the figures.

- Poppler (Evince, pdftotext) derives the reading order from the positions and sizes of the words.
  For this software, each region of main text is written with a single size of invisible type, and the text of the figures with a type smaller than 0.4 times the size of the main text, stretched to the printed width.
  On page 452, the lines beside Fig. 4 are written 7 % smaller than the lines above them, so that Poppler treats them as a separate block.
  With these settings Poppler keeps the main text of a page in one sequence, without the text of the figures.
  Where the text of a figure lies inside the rectangle occupied by a block of main text (Figs 1, 2 and 5 to 10, and the letters of Fig. 3), Poppler finds it by search but does not select it with the mouse.

- The invisible box of each word covers the printed word.
  Where the printed space between two words is narrower than 0.2 em or wider than 0.8 em, the boxes of the two words were narrowed or widened accordingly, because PDF software infers spaces and line breaks from these gaps.
  On page 485 the printed lines are slanted.
  In 18 of them the baseline shifts by more than half the size of the type between the first and the last word, and Poppler then cuts such a line in two.
  These lines are written with a smaller slope, so that the boxes of their first and last words lie up to 1.4 pt above or below the printed words.
  Page 494 is slanted more strongly, the other way: 22 lines are written with a smaller slope in the same manner (boxes up to 3.3 pt above or below the print).
  Where the lines rise to the right, Poppler also cuts a row of a table that follows a shorter line starting further right; such rows (4 on page 494, 4 on page 495, 1 on page 496, 13 on page 497) are written without slope (boxes up to 2.3 pt above or below the print).

- On pages 494 to 499 (end of the list of literature, explanation of the plates, list of the letters) each printed row is one line of the text layer.
  The boxes of the words on both sides of the wide gaps between the columns are widened until the gap is 0.8 em, because Poppler otherwise reads the columns one after the other.
  In the explanation of the plates, the number of a figure and the dash that follows it are two words.
  In the list of the letters, the row of dots between a name and its letter is written as one word made of as many full stops as there are printed dots; without it, Poppler separates the letters from the names.
  The rows of this list were built from the scan and from the list of this document, with “ectothélium” where the print has it.

- On each plate (pages 57, 59, … 77 of the PDF file) the text layer contains the number of the plate (for instance “Pl. I.”), the two signatures (“Herm.
  Fol del.” and “Wagenschieber sc.” or “W. Grohmann sc.”), the caption, the numbers of the figures and the letters engraved in the drawings.
  The captions are transcribed as engraved, with their abbreviations: “Oikopl.
  Cophocerca.” (plate I), “O. cophoc. (1‐7.) O. spissa. (8 & 9.)” (II), “O. spissa. (1‐4.) O. fusiformis. (5‐8.)” (III), “O. dioica. (1‐6.) Salpa confoed. (7)” (IV), “Fritill. furcata. (1 & 2.) F. megachile. (3 & 4.)” (V), “F. furcata. (1‐5.) F. aplostoma. (6)” (VI), “Fritillaria formica.” (VII), “Fritillaria urticans.” (VIII and IX), “Frit. megach. (1. 2.) Oik. rufesc. (3.) Kow. ten. (4‐6.)” (X) and “Kowalewskaia tenuis.” (XI).

- The numbers of the figures and the letters of the plates (721 in total) were read on the scans.
  Each one is a separate word placed on the engraved number or letter and written with invisible type of the same height.
  A figure number carries its full stop where one is engraved (on plate IX, the numbers 1, 4 and 5 have none).
  Primes are written as in this document (η′, β′, N′, and L′, L′′, L′′′ on plate VII).
  Every letter of the list of pages 498–499 occurs on the plates, and no other letter does, apart from L′, L′′ and L′′′ (the lobes of the mouth, page 479).
  The engraver gives χ (the chord) the shape of a plain x; the letter x (three labels, on plates I and IV) has curved ends.
  The pairs œ and α, ν and v, γ and ν also have similar shapes.
  These letters were told apart by their shape and by the organ to which they point.

- In the file, the texts of a plate are stored in this order: number of the plate, numbers and letters from top to bottom (in bands of 250 pixels of the scan, which is 30 points, and from left to right within a band), signatures, caption.
  On plates IV, VII, VIII and XI, two neighbours in this order were exchanged in six places where the second one stands to the left of the first one at nearly the same height, because pdf.js otherwise joins the two.
  Poppler, pdfminer.six, MuPDF, PDFium, pdf.js and pypdf return every number, letter and word of the plates as a separate word.

- The blank pages between the plates (pages 56, 58, … 78 of the PDF file) carried a few stray characters of the first OCR (pages 56, 66, 70, 74 and 76); their text layer is now empty.

These notes were written at the head of the French Word document in November 2026; in them, “this document” is that Word document, whose text is now `../fr/Fol_1872_FR.md`.
