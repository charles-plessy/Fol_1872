# Scripts

The scripts are kept as they were run in 2026, including some earlier versions and check
scripts. They hold the absolute paths of the working directory in which they ran
(`/home/claude/<folder>/`, where `<folder>` is given below); to run them elsewhere, change the
paths at their head. They read the scans of the Zenodo record 10.5281/zenodo.24912251 and
intermediate files that they write themselves; these intermediate files are not committed.

Needed: Python 3 with NumPy, SciPy, OpenCV, Pillow, lxml, fontTools, pikepdf and PyMuPDF;
XeLaTeX (TeX Live) with fontspec, polyglossia, eso-pic and hyperref; Poppler utilities;
rsvg-convert; Tesseract 5 for the OCR comparison; Node.js and pdf.js for the tests of text
extraction. Fonts other than OikoFol Regular (all under the SIL Open Font License 1.1): Old
Standard, Playfair Display, Besley, GFS Porson, GFS Didot.

| Folder | Working directory | Content |
|---|---|---|
| `ocr_layer/` | `pilot/`, `batch/`, `batch2/`, `fig/`, `plates/`, `final/` | Text layer of the scanned PDF file `Fol_1872_FR_OCR.pdf`. |
| `font/` | `font/`, `font_sel/` | OikoFol Regular, called Fol 1872 Regular in the scripts that built it (see `font/README.md` at the top of the repository). |
| `typeset_fr/` | `repro/` | French re-typeset, line for line; `run_all.sh` gives the order. |
| `text/` | – | Markdown texts: reading them (`mdtext.py`) and making `text/original/` (`original_md.py`). |
| `text_en/` | `en/work/` | The revision of 2026 of the English Word document (a record: the text is now `text/en/`). |
| `typeset_en/` | `en/tex/` | English typesetting. |
| `figures/` | `svg/` | Tracing of the inset figures; HF monogram of the draughtsman. |
| `plates/` | `plate/` | Tracing and cleaning of the plates; stain test. |
| `letters/` | `letters/` | Reference letters: erasure and drawing with a font (`README.md`). |
| `pdf_assembly/` | `en/vec/`, `versions/`, `notes/`, `outline/` | The PDF files: vector figures and plates, versions, notes pages, bookmarks. |

## Text layer (`ocr_layer/`)

1. `pilot/build.py`, `pilot/verify.py`: the method on page 445.
2. `batch1/batch.py`: pages 446–455.
3. `batch2/run2.py` … `run10.py`: the pipeline for the later pages, batch by batch;
   `decisions.py` holds the readings decided by hand.
4. `postprocess/v3g.py`: cumulative post-processing of pages 445–499 (geometry rules for the
   reading order of PDF software, figure letters, tables); `v3*.py` are its earlier versions.
   `seltest.py`: order of extraction and mouse selection per PDF engine.
5. `plates/plates.py`: text layer of the plates (`read_NN.json`: the readings).
6. `assemble/assemble.py`: the final file.

## French re-typeset (`typeset_fr/`)

See `run_all.sh` and `docs/typeset_fr.md`. `get_standins.py` fetches the stand-in fonts.
`tex.py` writes and runs `repro.tex`.

## English text (`text_en/`)

These scripts made the revision of 2026 on the Word documents, before the texts became Markdown
(9 December 2026); later changes are made in `text/en/Fol_1872_EN.md` directly.


1. `parse_docx.py`: a Word document as paragraphs of styled runs (`en.json`, `fr.json`).
2. `align.py`, `pairs.py`: English and French paragraphs paired (`pairs.json`).
3. `edits_00.py` … `edits_15.py`: the corrections, each as (paragraph, old text, new text),
   applied by `edit_engine.py`.
4. `post.py`: rules for the whole text (British spelling, characters, formats; Fol's term
   "ectothelium").
5. `mkdocx.py`: `Fol_1872_EN.docx` and `Fol_1872_EN_tracked.docx`; `notes_en.py` holds the
   notes added to the head of the document. `checkdocx.py` checks both.
6. `mkdiff.py` (with `diffs.py`): `Fol_1872_EN_differences.txt`.

## English typesetting (`typeset_en/`)

0. `text_md.py work/en_md.json`: the text of `text/en/Fol_1872_EN.md` with the keys of its paragraphs
   (`keys.json`), as `entex.py` reads it.

1. `mkfmt.sh`: private XeLaTeX format with the British English hyphenation patterns of
   hyph-utf8 (downloaded).
2. `auto.py`: runs `build.py` until the page make-up is stable. `build.py` runs `entex.py`
   (TeX source from the text; `blocks.py` for the preamble, title page and special blocks;
   `macros.tex`) and XeLaTeX.
3. `pagecheck.py`, `textcheck.py`: checks.

It needs the font, the figure images and the layout data of the French re-typeset.

## PDF files (`pdf_assembly/`)

1. `svg2pdf.py`: SVG of a plate to PDF; `mkvec.py`: the figures to PDF and the English build
   with vector figures and plates.
2. `mkversions.py LANG VARIANT`: the six typeset PDF files (`en`, `fr` × `vector`,
   `vector_plates`, `raster_plates`).
3. `make_v1.py` (with `mknotes.py`): the pages of notes, appended to the seven PDF files;
   `make_all.py` is its earlier version for four files.
4. `outline2.py`: bookmarks; `outline.py` is its earlier version for the English files.
