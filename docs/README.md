# Notes on the edition

The font was called *Fol 1872 Regular* until version 1.001; it was renamed *OikoFol Regular* in version 1.1
(9 December 2026), because Fol wrote the text but did not design the type. The notes in this folder that
predate the rename keep the old name.

| File | Content |
|---|---|
| `typeset_fr.md` | The French re-typeset: pages 445–499 set line for line in OikoFol Regular. |
| `typeset_en.md` | The English typeset edition. |
| `vector_figures_plates.md` | Vector figures and plates in the PDF files. |
| `plates.md` | Tracing of the plates, stain test, reference letters. |
| `../font/README.md` | The font. |
| `../scripts/README.md` | The scripts and the order in which they run. |

The text layer (OCR) of the scanned PDF file is described in the head notes of
`Fol_1872_FR.docx` ("About the text layer (OCR) of the PDF file").

## The Word documents

`Fol_1872_FR.docx` and `Fol_1872_EN.docx` are the sources of the texts of the PDF files. Their
head notes (provenance, corrections for OCR, extra corrections, revision of 2026) are for the
readers of the Word documents. The notes appended to the PDF files are shorter: they leave out
what concerns only the Word documents (MS-Word footnotes, soft hyphens, italics of species
names, the corrections made to the French Word document).

The English typesetting reads the text of `Fol_1872_EN.docx` through the scripts in
`scripts/text_en/` (paragraphs of styled runs), without its head notes, and stops before the
last 44 paragraphs (the lines engraved on the plates).

Two companion files are made by `scripts/text_en/` and attached to the releases:
`Fol_1872_EN_tracked.docx` (the revision of 2026 as tracked changes on the translation of 2022)
and `Fol_1872_EN_differences.txt` (the same, as text).

## PDF files

Attached to the releases; not committed.

| File | Content |
|---|---|
| `Fol_1872_EN_vector.pdf` | English, vector figures, no plates. |
| `Fol_1872_EN_vector_plates.pdf` | English, vector figures, plates I–XI as vector drawings. |
| `Fol_1872_EN_raster_plates.pdf` | English, figures and plates as cleaned images of the scans. |
| `Fol_1872_FR_vector.pdf`, `Fol_1872_FR_vector_plates.pdf`, `Fol_1872_FR_raster_plates.pdf` | The same for the French re-typeset. |
| `Fol_1872_FR_OCR.pdf` | The scans of pp. 445–499 and of the plates, with the corrected text layer. |

Each PDF file ends with pages of notes and has bookmarks. Earlier names, used in the notes of
this folder: `Fol_1872_EN_typeset.pdf` (now the text of `Fol_1872_EN_raster_plates.pdf`
without the plates), `Fol_1872_EN_typeset_with_plates.pdf` (now
`Fol_1872_EN_vector_plates.pdf`), `Fol_1872_FR_typeset.pdf` (now the text of
`Fol_1872_FR_raster_plates.pdf`). The archives `*_scripts.zip` named in these notes are
replaced by `scripts/`.

## Decisions on the text

- Fol's own terms are kept as printed, in French and in English: "ectothélium" /
  "ectothelium", "endothélium" / "endothelium" (7 December 2026). The only "-derm" word of the
  English text is "epidermis" for "épiderme". Outside footnote 1, the French Word document
  still has "ectoderme" and "endoderme" (the correction of 2022, explained in its head
  note). This choice is to be discussed with the proofreaders and may change.
- Genus and species names follow Fol's publication of 1874: Kowalewskia, haplostoma (see the
  head notes of the Word documents). The text layer of the scans keeps the printed forms.
- "Docteur-médecin" is translated "Doctor of Medicine".

## Decisions on the PDF files

- Words divided at line ends carry a plain hyphen. Searching finds them in Poppler (Evince)
  and pdf.js (Firefox); copying gives "at-", a line break, "tention". A soft hyphen (U+00AD)
  was tried: search across line ends then fails in Poppler and pdf.js.
- No ActualText: with it, Poppler draws a text selection as empty boxes. The PDF files use a
  copy of the font in which each glyph maps to one character (`scripts/font/fixfont.py`).
- The English page 1 has a footnote to the title: the text is a translation, notes at the end.
  The French re-typeset reproduces the print line for line and has no such footnote (open).

## Open

- Version stamp ("Version 1.0") for the English edition: on release.
- Licence of the font (`font/README.md`, "Left open").
- Release of the corrected font (one character per glyph, 203 glyphs) as OikoFol Regular,
  with updated notes, TrueType file and specimen.
- Copying of words divided at line ends: look again if viewers change, or for another PDF
  mechanism that keeps both search and copying; test also in Preview and Acrobat.
- After the DOI of the scans: inform BHL and e-rara; check whether the Internet Archive copy of
  tome XXI (`memoiresdelasoci1872soci`) contains pp. 445–499 and the plates.
