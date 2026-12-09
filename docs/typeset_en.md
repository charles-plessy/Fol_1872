> Written for the files delivered on 7 December 2026; file names as at that date (see `README.md` for the current names).

# Fol 1872 in English, set in Fol 1872 Regular in the manner of the print

`Fol_1872_EN_typeset.pdf`: 54 pages of text, numbered 1–54, followed by 2 pages of notes: about the document, the corrections to the text, and this PDF file. A footnote to the title on page 1 says that the text is a translation and that the notes are at the end. Bookmarks: title, anatomy (with its keywords), each genus with its keywords and species, classification, bibliography, explanation of the plates (plates I–XI), list of letters, notes. The text is the translation as corrected in December 2026 (`Fol_1872_EN.docx`, without the notes at its head). Page, measure, type sizes, line pitches, headings, notes and the way figures are cut into the text are those of the print of 1872. Lines and pages are new. The 10 inset figures, 3 braces, 2 ornaments and the swelled rule are the grey images made for the French re-typeset. The plates are left out, with the lines engraved on them (the last 44 paragraphs of the Word document).

## Method

1. Text and character formats (italic, small capitals, bold italic) come from the data from which the corrected Word document is written, so the two have the same wording: 18,548 words from the title to the list of letters, and 901 words in footnotes, legends, the key and the two lines of page 1 that give the source.
2. Each English paragraph is paired with its French paragraph, and through the French re-typeset with its lines in the print. The pairing gives the type size and the role of the paragraph (text, heading of a genus or of a species, synonym, plate reference, legend, note) and the printed style of each author name.
3. Dimensions measured on the print: page 662.5 × 825.8 bp (median of the scan pages); measure 368.5 bp (130 mm); 32 lines of 12 Didot points on a pitch of 15.79 bp; running head 19.2 bp above the first line; paragraph indent 1 em. Smaller sizes on their printed pitches: 10 points on 13.88 bp, 9.5 on 12.68, 8 on 10.62, 7 on 9.6.
4. Typeset with XeLaTeX. A generator (`entex.py`) writes the TeX file from the text; nothing is edited by hand. Word division uses the British English patterns of hyph-utf8 (MIT licence), with exceptions for the Latin names; 123 words are divided at line ends.
5. Fol 1872 Regular is used in a version in which each glyph stands for one character (copies of the hyphen, dash and quote glyphs; small capitals reached from lower case as glyphs of their own), so that small capitals and ligatures extract as typed. The PDF has no ActualText: Poppler-based viewers (Evince) cannot draw a text selection over it. Words divided at line ends extract with their hyphen; Evince (Poppler) and Firefox (pdf.js) find them in a search.

## What follows the print

- Running heads in small capitals, the page number at the outer edge; page 1 without head, with "TOME XXI, 2ND PART." at the foot.
- Title lines of page 1: capitals of Fol 1872 Regular at the printed heights, widened or narrowed with the factors of the French title lines; ornament below.
- Emphasised words at the start of sections in a heavy italic; headings of genera in a bold slab serif; headings of species in capitals and small capitals; synonyms in 8 points and plate references in 9.5 points, centred; descriptions of species in the smaller type.
- Author names occurrence by occurrence as printed: small capitals 35, roman 25 (mostly names in parentheses after a species, synonyms and notes), italic 2 (note with figures 1–3); 1 name without a counterpart in the print follows the rule for names in parentheses.
- Latin names are upright, as in the print. Italic occurs where the print has it: the key (tribes, genera), "Astrolabe", "taking its food." (legend of fig. 4), reference letters, figure numbers.
- A thin white before ; : ? ! and after ; :, wider spaces after the end of a sentence.
- Footnotes in 8 points without rule, numbered anew on each page, 21 bp below the text.
- Figures 4–10 are cut into the text with the printed widths, on the printed side, with the number above and the legend below; the lines beside them are short lines of the same paragraph. Figures 1–3 stand inside their footnote as on p. 450 of the print, the note running beside them; one line of the note stands under its call on page 5 and the rest follows on page 6, as on pp. 449–450.
- The key of the family with the three braces of the print.
- List of literature: 9.5 points, authors in small capitals, further lines hanging.
- Explanation of the plates: "Fig. N. —", the name of the species, the text; in the entries that follow, "Ditto." stands centred under the name and the text begins in the column where the name ends; further lines hang one em to the right. Two groups stand in the column of a neighbouring name (plate II fig. 8, plate X fig. 1), a second "Ditto" stands under "The house" (plate II figs. 2–4) and "Id." stands under the magnification of the entry above (plate III fig. 3), as printed.
- List of the letters: leaders to the letter, main organs indented.
- No page begins with the last line of a paragraph (the print has no such page): the page before takes that line (pages 10, 24, 26 and 42). Page 18 takes one line more, so that two notes whose calls are one line apart stand on the same page. The print has pages of 31 and of 33 lines (pp. 460 and 467).
- Entries of the list of literature and of the explanation of the plates are not divided between two pages (the print divides none). A page that does not fill takes more white at the headings of the plates, as p. 496 of the print does.

## What differs from the print

- Pages are numbered 1–54; the places of the original page breaks are not marked. The reference of the memoir (first line of the translated text in the Word document) stands in small type above the title. Signature numbers are left out.
- "(p. 22, fig. 7 p)" on page 22 gives the page of figure 7 in this edition; the Word document has the page of the print, 467.
- The paragraph "In this last genus also I observed …" is the second paragraph of the note with figures 1–3, as in the print. The French Word document has this paragraph in the text.
- The legends carry no "Fig. N." at their head: the number stands above the figure.
- Descriptions of species are in 10 points throughout; the print changes to a fount of 9.5 points on p. 477.
- Measurements have the form of the Word document ("1.1 mm"); the print has a raised "mm". Ranges have an en dash.
- Fol's own terms ectothelium, endothelium, neurothelium and mesothelium are used as printed, in footnote 1 (page 2) and in the text.
- The heading "BIBLIOGRAPHY" is that of the Word document (print: "LITTÉRATURE"). "EXPLANATION OF THE PLATES." has the full stop of the print.
- The white before ; : ? ! is 0.095 em; the print has about 0.125 em. From 0.1 em on, PDF readers (Poppler, PDF.js) put a space into the extracted text.
- Each of figures 4–10 is cut into the paragraph that it accompanies in the print. Its height on the page follows from the new page breaks; a figure and the lines beside it stay on one page.

## Not set in Fol 1872 Regular

| Characters | Set in | Adjustment |
|---|---|---|
| Italic (99 runs: reference letters, key, figure numbers) | Old Standard Italic | narrowed to 0.865 |
| Heavy italic of emphasised words (28) | Playfair Display Black Italic | widened to 1.27 |
| Bold slab serif of genus headings (3) | Besley Bold | – |
| Greek letters (65 runs) | GFS Porson | – |
| ′ ° ½ * å µ (35 runs) | Old Standard Regular | – |
| Superiors (footnote figures, "ND") | Fol 1872 figures and letters at 0.62, raised | – |

All four families are under the SIL Open Font License 1.1; subsets are embedded. The factors are those of the French re-typeset. The µ of "µm" is the micro sign, because this Old Standard has no Greek.

## Checks

- Text: the words extracted from the PDF against the corrected text. 18,538 of the 18,548 words of the running text are found in order. The other 10: 8 words joined to a footnote figure by the extraction, "467" replaced by "22", "plates" with its full stop. All words of footnotes, legends and key are present; "Stammverwandschaft" is divided at a line end beside figure 3, whose number the extraction puts between its halves. Besides these the PDF has only running heads, page numbers, footnote figures, figure numbers and leader dots. The words are the same in the three modes of `pdftotext` (`-raw`, default, `-layout`); none puts a space before ; : ? !.
- XeLaTeX: no error, no missing character, no overfull line, no page reported for stretched white. 10 underfull lines, all in narrow columns: beside figures 5 and 10, in the key, and in a trial setting of a legend.
- Pages: the last line of every page was located in the PDF. 43 pages end on the last line of the text area. Page 1 ends one line higher, above its foot line; page 6 ends with the legend of figure 3; pages 10, 18, 24, 26 and 42 are one line longer. Page 25 ends one line short and page 35 about 5 lines short: the heading that follows did not fit with its first lines. Pages 52 and 54 end sections.
- By eye: reduced views of all 54 pages of the final build; pages 1, 6, 18, 22, 23, 25, 26, 35, 36 and 48–52 at reading size, each on the final build or on an earlier build since which the page did not change.
- Word documents: see the notes inside `Fol_1872_EN.docx`. The clean file equals the corrected text in all 503 paragraphs and 8 footnotes; the tracked file gives the original when its insertions are removed and the clean file when its deletions are removed (1,334 insertions, 1,242 deletions, 15 changes of format).

## Limits

- The font was drawn from a French text. Its w is built from two v and its k is the mean of 13 instances; W and Y are derived, K and H rest on 5 to 15 instances (font notes). The English text has 1,276 w and 268 k. The 7 w of the main size stand in "Kowalewskaia", "Kowal." and "Kow." on pp. 455, 481, 484, 488 and 492; higher-resolution scans of these pages would allow the w to be drawn from the print.
- The three smaller sizes are other cuts in the print. Here they are the main-size design reduced.
- The lines beside figures are short: 114 bp beside figure 5, 178 to 212 bp beside figures 4, 7, 8 and 10, 101 bp in the note beside figures 1 and 2. Their spaces are wider than those of full lines, as in the print.
- In the explanation of the plates 10 entries run over by the single word "times."; 2 others are set with thinner spaces on one line less. The print has 15 last lines of one or two short words in this section.
- The display faces of the title lines and of the two headings at the end are not reproduced; they are capitals of Fol 1872 Regular.
- Figure images keep some specks and show-through of the paper.

## Options in `entex.py`

- `italic_names=True` sets the Latin names in italic, as in the Word document.
- `source_line=False` removes the reference above the title.

## Scripts

`Fol_1872_EN_scripts.zip`; `README.md` inside gives the order of the steps. The typesetting needs the font, the figure images and the layout data of the French re-typeset (`Fol_1872_FR_typeset_scripts.zip`, `Fol1872_font_scripts.zip`).
