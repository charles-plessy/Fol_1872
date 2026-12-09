> Written for the files delivered on 7 December 2026; file names as at that date (see `README.md` for the current names).

# Fol 1872, pages 445–499 set again in Fol 1872 Regular

`Fol_1872_FR_typeset.pdf`: 55 pages. Each page has the size of its scan page and carries the same lines at the same places, set as text in the font Fol 1872 Regular 1.0. The 10 inset figures, 3 braces, 2 ornaments and 1 swelled rule are grey images cut from the scans, with the paper turned white. 4 plain rules are drawn. The plates are left out.

## Method

1. Text and positions come from the text layer of the OCR version 1.0 (19,682 words in 1,877 lines). Printed typographic errors are kept, as in that layer.
2. Baselines were measured again on the scans, and word boxes were drawn tight around the ink. Boundaries between words that the layer had misplaced were moved to the white gap (58 cases).
3. The warp of each scan was taken out: the left and right edges of the text block are fitted as curves and mapped to straight verticals. Lines that share a margin start or end at the same position.
4. The type size of a line is one of four sizes, times the scale of its page (the scans differ by up to 2.5 %): 12, 10, 9.5 and 8 Didot points (1,229, 260, 277 and 91 lines). 20 lines have a size of their own: title lines, figure numbers, the legends of figures 1–3.
5. Each line is set as one box of its measured width, or as several where it has tabular gaps. The spaces between words are those measured in the print, all changed by one amount per line so that the line has its measured length. No space is thinner than 1/5 em. Where the words do not fit even so, the line is narrowed (28 of 2,051 segments, by 1.4 % in the median, 6.4 % at most).
6. Typeset with XeLaTeX. The PDF stores the characters of every word as typed, so that the text extracts with its case and its two kinds of hyphen.

## Read from the print

The styles follow the print where it differs from the Word document.

- Names of genera and species are upright in the print. Italic occurs in: figure numbers; "prenant sa nourriture" (legend of fig. 4); the key on p. 492 (tribes and genera); Kowalewsky and Kupffer in the small type of p. 450; "Vex." (p. 468); "flabellum", "Append. cœrulescens" (footnotes of pp. 470 and 472); "Astrolabe" (p. 493); reference letters.
- Small capitals: running heads, signature lines, 83 words in the text (author names, headings of species and of plates, authors in the list of literature). Found with templates of the font and confirmed by the height of the letters (no ascenders, no descenders). Authors in parentheses after a name, as in "(Gegbr.)" or "(Vogt)", are lower case in the print.
- Emphasised words at the start of sections (téguments, locomotion, corde …; 40 words) are in a wide, heavy italic. An elided article before them and a comma after them are roman.
- "Genre OIKOPLEURA (Mertens)." and the two other headings of genera are in a bold slab serif.
- Headings of species: genus in capitals and small capitals, species in small capitals, both in the size of the text.
- The unit "mm" after a number is a raised superior in all 52 cases, as are the endings of "2me", "1er".
- The rule at the end of p. 497 is swelled (thicker in the middle); it is kept as an image.

## Not set in Fol 1872 Regular

| In the print | Set in | Adjustment |
|---|---|---|
| Italic (129 words and letters) | Old Standard Italic | narrowed to 0.865 |
| Heavy italic of emphasised words (40) | Playfair Display Black Italic | widened to 1.27 |
| Bold slab serif of genus headings (7 words) | Besley Bold | – |
| Greek letters (64) | GFS Porson | – |
| ′ º ° ½ * « » (34 words) | Old Standard Regular | – |
| Superiors (¹ ², mm, me, er) | Fol 1872 figures and letters at 0.62, raised | – |

All four families are under the SIL Open Font License 1.1; subsets are embedded in the PDF. The x-heights follow the print: equal to the roman for the italic, 2 % above it for the heavy italic, 6 % above it for the slab serif. The two width factors are the median ratio of the printed width of the words to their width in the stand-in font (italic: 15 words, 0.82–0.91; heavy italic: 34 words, 1.22–1.33). Words of three or more such letters are then fitted to their printed width when they differ from it by more than 4 %.

Display lines (the five title lines of p. 445, "LITTÉRATURE", "EXPLICATION DES PLANCHES.") are set in capitals of Fol 1872 Regular, fitted to the height and width of the printed words. Their own typefaces are not reproduced.

## Checks

- Text: the text extracted from the PDF, page by page, equals the text layer: 101,010 characters other than spaces and leader dots, in the same order, with case and kind of hyphen. Display lines extract in capitals, as printed.
- Pages against scans: correlation of the blurred ink of each page with its scan, inside the text block: 0.90 to 0.98 on 53 pages; 0.81 and 0.84 on pp. 485 and 494, whose scans are warped.
- By eye: side-by-side views with the scan of pp. 445, 446, 450, 461, 467, 471, 481, 485, 492, 493, 494, 497, 498 and 499 (five of them on the final build), enlarged views of about 60 single lines, and reduced views of all 55 pages before the last changes of spacing. The page scores did not fall on any page after those changes.
- XeLaTeX reports no missing character. The forecast of line widths from the font metrics was off by more than 0.6 bp for one segment.

## Limits

- The three smaller sizes are other cuts in the print (lighter, narrower in the small sizes). Here they are the main-size design reduced.
- Lines do not coincide exactly with the scans: the scans are warped, the reproduction is straight. Along a line, words sit within about 1 px (at 150 dpi) of their printed place on flat pages.
- A line of the print that is foreshortened by the curl of the page is reproduced with thinner spaces or narrowed letters.
- The legends of figures 1–3 (p. 450) are in another face in the print (7 Didot points).
- The Greek φ of GFS Porson has the straight form; the print has the looped one.
- Figure images keep some specks and show-through of the paper.

## Scripts

`Fol_1872_FR_typeset_scripts.zip`. `run_all.sh` gives the order of the steps (2.4 minutes here); `get_standins.py` fetches the stand-in fonts. They need the page images, the text layer and the Word document of the OCR version 1.0, and the modules and intermediate data of `Fol1872_font_scripts.zip`. `cmp.py`, `zc.py`, `tall.py`, `standcmp.py` and `sclist.py` are diagnostics.
