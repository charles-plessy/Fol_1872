# Reference letters of Fol 1872 drawn from a font

The engraved reference letters of the inset figures (1–5, 7, 10; figures 6, 8, 9 have none) and of plates I–XI are replaced
in the SVGs by letters drawn from a font. The letters and their readings are those of the text layer of `Fol_1872_FR_OCR.pdf`
(79 in the figures, 649 on the plates); figure numbers, plate numbers, captions and signatures stay as engraved.

Font: GFS Didot Italic (Greek Font Society, SIL Open Font License 1.1) for Latin and Greek letters; primes from
Old Standard Italic (OFL). The letters are stored as outlines, so the SVGs need no font; each outline carries its letter
as `<title>`.

| Step | Script | Result |
|---|---|---|
| 1 | `reg_pages.py` | affine transform from each page image of the OCR PDF to its 600-dpi TIFF (`page_to_tif.json`; median error 0.3–0.6 px) |
| 2 | `collect.py` | the letters and their boxes in TIFF pixels (`labels.json`) |
| 3 | `erase.py page out.tif` | the TIFF with its engraved letters erased: each letter filled, piece by piece, with patches of the texture beside it |
| 4 | `plate3.py cfg=plN.json src=out.tif out=out_plNE/ greys=190,155,120,85,45 gamma=1.4`; for the figures `ERASED=1 OUTDIR=.../erased/ python3 trace.py 25 12 0.4 1.0 0.5 p06_f0 ...` | the SVGs traced again from the erased scans |
| 5 | `relabel.py plate N ... --erased`, `relabel.py fig N ... --erased` | the SVGs with the drawn letters; `report_<name>.json` per plate or figure |
| – | `erasecheck.py`, `view.py` | sheets: scan / erased scan; scan / SVG before / SVG after, letter by letter |

The plates are traced again whole; their dots change only around the letters, except that a few components elsewhere
move by one grey level (the levels follow percentiles of the whole plate). For the text figures, the delivered SVG is
kept and only its outlines around each letter are replaced by those of the new tracing. The cleaned images (C) keep the
engraved letters. Without `--erased`, `relabel.py` gives the earlier method: removal of the traced shapes on the letter and
a white edge around the drawn letter.

`erase.py` and `relabel.py` use `lettermask.py` (ink of an engraved letter in the scan), `svgsub.py` (sub-paths of the SVG path data) and
`glyphs.py` (outlines of the drawn letters). Its rules are described at its head. Inputs: the plate outputs of `plate3.py`
(stain test on), the figure SVGs of `trace.py`, the TIFFs, and the text-layer data of the French version.
