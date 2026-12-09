# Notes on the French text

These notes were written at the head of the Word document Fol\_1872\_FR.docx (2022, completed in November 2026). On 9 December 2026 the text was converted to Markdown (`Fol_1872_FR.md`) and the notes moved here; in them, “this document” means that text. The Word documents are kept in the Git history.

The provenance of the copy and of the transcription is described in “About this document” in `../../README.md`. The text as printed, page by page, is in `../original/`; the conventions of its transcription are described in `../original/README.md`.

## About the corrections for OCR (2022)

- I replaced hyphen‐minus characters (Unicode U+002D) with soft hyphens (Unicode U+00AD) in words that were split at the right edges of the text blocks in the original manuscript and by hyphens (U+2010) in other words.

- I added accents on the capital letters that were missing them, for instance changing A to À when it was grammatically correct.

- I ensured that all Greek letters are from the Unicode block for Greek and Coptic (range: 0370–03FF).

- In list items such as 1º, 2º, etc.
  I used the Unicode character U+00BA MASCULINE ORDINAL INDICATOR, assuming that they stand for primo, secundo, etc.

- I replaced simple quotes by apostrophe signs (’, U+2019) where needed, and by the Unicode prime symbol ′ (U+2032) in figure annotations.

- I corrected some typographic errors in order to facilitate text search or translation, but legacy orthographic standards were not corrected in the OCR.

- Some words were inconsistently accentuated, in particular “Oikopleura”, which sometimes has an “ï” in the original manuscript.
  To ease text search, I standardized the spelling to the form without accent.

- All Greek letters are formatted in italics, as well as all the lower‐case letters used in figure annotations.
  Only upper‐case letters in figure annotations are not in italics in the original manuscript, nor in this document.

- Words in bold italics in the original manuscript are formatted as such in this document.

- I have transformed the small capitals of the author names in lower‐case characters.
  This RTF document does not appear to support small capitals, but if PDF documents do so, they should be formatted as such.

- I inserted non‐breakable space after “Fig.”, and before question marks, colons and semicolons.
  It may be possible that some are still missing.

- Some unit names are represented as a superscript in the original manuscript, but I could not reproduce it in the RTF. I keep them close to the numbers, with no space, and not extra formatting.
  For example: “1mm”.

- I used Unicode characters for fractions such as ½ (U+2044 FRACTION SLASH).

- I used superscript Unicode characters preceded by a non‐breakable space for the calls to footnotes.

- I could not add footnotes in this RTF document, therefore the footnotes of the original manuscript are inserted as regular paragraph starting with a Unicode superscript number, after the paragraphs of the same page.
  I did the same with the legends of the figures inset in the main text.

- Species names are not in italics in the original, and I did not correct that in the OCR.

The RTF document named in these items, `Fol_1872_FR.rtf`, is kept in the Git history.

## About the extra corrections in this document

- I have corrected old orthographic forms to new ones, to facilitate automated translation.

- I have expanded or standardized abbreviations, so that genus names are either a single letter or the whole word, and author names are never abbreviated.

- I have formatted author names in small capitals like in the original document.

- I have standardized measurements to modern conventions.
  For instance, “1^mm^,1” becomes “1,1 mm”.

- I used the MS-word footnote system.

- I removed the soft hyphens, that MS-Word displayed unconditionally.

- Species names are not in italics in the original, but I formatted them like that in this document.

- To facilitate the work of search engines, and following Fol’s publication in 1874 (Note sur un nouveau genre d’Appendiculaires, Arch. de Zool.
  Exp. et Gén., tome III, note XVII, 1874, pp XLIX–LIII), I have corrected the genus name *Kowalewskaia* to *Kowalewskia* and the species name *aplostoma* to *haplostoma*.
  I also replaced “ectothélium” with “ectoderme” and “endothélium” with “endoderme” following the footnote 1 of the same manuscript.
  In that footnote, where Fol proposes these terms, his words are kept.

## About the corrections made to this document in November 2026

- The comparison with the scans revealed residual errors of the first OCR in pages 445–499 of this document.
  They were corrected as follows.
  Page 445: “clans ce groupe” → “dans ce groupe”.
  Page 446: “(Pflaslerepithel)” → “(Pflasterepithel)”; in footnote 1, “mésothelium” → “mésothélium” and “clans ce sujet” → “dans ce sujet”.
  Page 448: “aplaties et qui” → “aplaties, et qui”; “bande musculaire) et qui” → “bande musculaire, et qui”.
  Page 449: “toute la, surface” → “toute la surface”.
  Page 450, legend of Fig. 3: “théorique à travers” → “théorique, à travers”.
  Page 452: “sons le microscope” → “sous le microscope”.
  Page 454: in “intermittente ; il”, the space before the semicolon was made non‐breakable.
  Page 456: “incolore. qui tapisse” → “incolore, qui tapisse”.
  Page 457: “parlent plusieurs filets” → “partent plusieurs filets”.
  Page 458: “qui parlent de chacune” → “qui partent de chacune”.
  Page 459: “valeur de cellule ;” → “valeur de cellules ;”; “testicule (t) tantôt” → “testicule (t), tantôt”; “(Pl I, fig. 1, t)” → “(Pl.
  I, fig. 1, t)”; “en cellule distinctes” → “en cellules distinctes”.
  Page 461: “(Pl. 1, fig. 7)” → “(Pl. I, fig. 7)”.
  Page 464: “de cc canal” → “de ce canal”.
  Page 466: “(p.4 67,” → “(p. 467,”.
  Page 467: “qui parlent du nerf caudal” → “qui partent du nerf caudal”.
  Page 470: “et Pl. Ill, fig. 1—4.)” → “et Pl. III, fig. 1—4.)”; “de ce genre‐là plus difficile” → “de ce genre la plus difficile”.
  Page 471: “fig. 2 et 3, τ)” → “fig. 2 et 3, σ)”; “très‐fréquemment, dans le port” → “très‐fréquemment dans le port”.
  Page 479: “carrée.
  An milieu” → “carrée.
  Au milieu”; in “un angle de 120°” and “un arc de 90°”, the degree sign (U+00B0) replaces the ordinal indicator (U+00BA).
  Page 481: “se reconnait facilement” → “se reconnaît facilement”.
  Page 482: “à dé‐ ployer leur coquille” → “à déployer leur coquille”.
  Page 484: “Pl. XI, Fig. 4, q)” → “Pl. XI, fig. 4, q)”.
  Page 485: “II débouche” → “Il débouche”; “d’un même coté” → “d’un même côté”.
  Page 487: “Le lapis ciliaire” → “Le tapis ciliaire”; “sur tout on pourtour” → “sur tout son pourtour”; “comme chez le autres” → “comme chez les autres”.
  Page 489: “se met en monument” → “se met en mouvement”; “enchâssée flans la substance” → “enchâssée dans la substance”.
  Page 491: “Cet amas, protoplasmique” → “Cet amas protoplasmique”; “mamelonnés, sur la fig. 2 (Pl. XI) les granules” → “mamelonnés sur la fig. 2 (Pl. XI), les granules”; “complètement” → “complétement” (the spelling of the print, as elsewhere in this document); “fig. 5) sauf que” → “fig. 5), sauf que”; legend of Fig. 10: “tenuis adulte,” → “tenuis, adulte,”.
  Page 493: “Salpa and Pyrosoma together” → “Salpa and Pyrosoma, together”.
  Page 494: “Journ. rnicrosc. science” → “Journ. microsc. science”.
  Page 495, Planche III: the punctuation of two rows was exchanged; fig. 4 is now “Tout entière.
  Vue de dos.” and fig. 8 “Tout entière, vue de dos.”, as printed.
  Pages 495 and 496: the headings “PLANCHE III.” and “PLANCHE VII.” → “Planche III.” and “Planche VII.”, like the nine other headings.
  Page 496, Planche VI: “Fig. 5 —” → “Fig. 5. —”.
  Page 497, Planche XI, fig. 6: “et les nerfs vus par transparence” → “et les nerfs, vus par transparence”.
  Captions of the plates: the full stop engraved at the end of the caption was added for plates I, VII, VIII, IX and XI (“Oikopleura cophocerca.”, “Fritillaria formica.”, “Fritillaria urticans.”, “Kowalewskia tenuis.”); plate V: “(3 & 4)” → “(3 & 4.)”.
