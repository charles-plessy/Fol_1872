#!/bin/sh
# Order of the steps that produce the typeset PDF. Inputs: the page images and the text layer of the OCR version 1.0 (see ../font/ink.py),
# the Word document (styles.py), the font in font/ and the stand-in fonts in stand/.
set -e
cd "$(dirname "$0")"
python3 styles.py        # per-character italic / bold / small-capital flags of the Word document, matched to the words of the layer
python3 slant.py         # slant of every printed word
python3 smallcaps.py     # small capitals found with templates of the font
python3 geom.py          # baselines measured again
python3 lay.py           # word boxes drawn tight around the ink
python3 fsizes.py        # type size per line from word widths
python3 figs.py          # figures, rules, ornaments
python3 wordstyle.py     # style of every character (first pass)
python3 layout.py        # sizes, geometry, segments (first pass)
python3 sccheck.py       # height test for small capitals (needs the sizes)
python3 wordstyle.py     # second pass with the height test
python3 layout.py
python3 tex.py           # repro.tex -> repro.pdf (XeLaTeX)
python3 textcheck.py     # text of the PDF against the text layer
python3 score.py         # agreement of each page with its scan
