> Written for the files delivered on 4 December 2026; file names as at that date (see `README.md` for the current names).

# Fol 1872 in English, with vector figures and the plates

`Fol_1872_EN_typeset_with_plates.pdf`: 65 pages. Pages 1–54 are those of `Fol_1872_EN_typeset.pdf` (same TeX source, same text and
page make-up; their extracted text is identical), with the images of the figures replaced by the vector drawings; pages 55–65 are
plates I–XI. Notes on the text: `Fol_1872_EN_typeset_notes.md`.

- Figures 1–10, the two ornaments, the swelled rule and the three braces: the SVGs traced from the 600-dpi scans (300-dpi pages for
  figure 9, the ornaments, the rule and the braces), converted to PDF with rsvg-convert, at the sizes and places of the images.
  The reference letters of figures 1–5, 7 and 10 are drawn in GFS Didot Italic.
- Plates: the grey-dot SVGs (B) of the whole plate, with the stain test and the reference letters drawn in GFS Didot Italic.
  One plate per page, without running head or page number (page labels "Pl. I" … "Pl. XI" and bookmarks "Plate I" …).
  Each is placed at its size in the scan, the 600-dpi page of the scan centred on the page (scan 657.6 × 822 bp, page 662.5 × 825.8 bp).
  The engraved figure numbers, captions and signatures are the traced engraving.
- File size: 46.8 MB, of which about 45 MB are the plates (3.1–5.0 MB each: hundreds of thousands of filled polygons). The plates
  are written to PDF by `svg2pdf.py` (integer coordinates, one Flate-compressed stream per plate), which gives files about 20 % smaller
  than rsvg-convert.
- The PDF metadata (subject) says how figures and plates were made.

Scripts: `mkvec.py` (writes `fol_en_vec.tex` from `fol_en.tex` of the English build and runs XeLaTeX twice), `svg2pdf.py`.
