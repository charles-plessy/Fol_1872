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

The text layer (OCR) of the scanned PDF file is described in `text/original/README.md`.

## Texts and notes

The texts are Markdown files in `text/` (conventions in `text/README.md`); they are the sources of
the texts of the PDF files:

- the English typesetting reads `text/en/Fol_1872_EN.md` through `scripts/typeset_en/text_md.py`,
  which gives each paragraph its key (`keys.json`), and stops before the last 44 paragraphs (the
  lines engraved on the plates);
- the French re-typeset takes its words from the text layer of the scanned PDF file and its
  italics, small capitals and bold from `text/fr/Fol_1872_FR.md` (`scripts/typeset_fr/styles.py`);
- the pages of notes at the end of the PDF files take paragraphs of `README.md` and of the
  `README.md` files of `text/` by their first words (`scripts/pdf_assembly/make_v1.py`). They are shorter
  than the notes: they leave out what concerns only the texts as files (footnote system, soft
  hyphens, italics of species names, the corrections made to the French text).

Until 9 December 2026 the texts and their notes were the Word documents `Fol_1872_FR.docx` and
`Fol_1872_EN.docx` (and the RTF file `Fol_1872_FR.rtf` of 2022), kept in the Git history. The
conversion kept every paragraph, footnote and format (checked by reading the Markdown back and
comparing it with the Word documents run by run), except double spaces, which became single;
the typesetting gives the same TeX source and the same styles as from the Word documents. The
notes pages of the French PDF files now give the paragraph “About this document” in the version
of the English document (“The manuscript …, for the use in other formats and for translation”).

`scripts/text_en/` holds the scripts that made the revision of 2026 of the English Word
document; they work on Word documents and are kept as a record. Their companion files,
`Fol_1872_EN_tracked.docx` (the revision of 2026 as tracked changes on the translation of 2022)
and `Fol_1872_EN_differences.txt`, are attached to the releases; `git log -p text/en` shows
later changes.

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
  English text is "epidermis" for "épiderme". Outside footnote 1, the French text
  (`text/fr/`) still has "ectoderme" and "endoderme" (the correction of 2022, explained in
  `text/fr/README.md`). This choice is to be discussed with the proofreaders and may change.
- Genus and species names follow Fol's publication of 1874: Kowalewskia, haplostoma (see
  `text/fr/README.md`). The text layer of the scans and `text/original/` keep the printed forms.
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
