# OikoFol Regular, version 1.1

Roman text face of the main text size of H. Fol, *Études sur les Appendiculaires du détroit de Messine* (pp. 445–499), rebuilt from the scans in `Fol_1872_FR_OCR.pdf` (version 1.0). The name refers to the memoir, on *Oikopleura* and its relatives, not to the designer of the type, who is unknown. Until version 1.001 the font was called Fol 1872 Regular.

Version 1.1 is version 1.001 renamed (family OikoFol, PostScript name OikoFol-Regular, files `OikoFol-Regular.*`). Version 1.001 is version 1.0 with licence and provenance metadata (see Metadata). Version 1.0 is version 0.1 with new version strings. Outlines, metrics and features are the same (compared glyph by glyph). Limits fixed with this version: no italic, no Greek.

Files: `OikoFol-Regular.otf` (cubic outlines), `OikoFol-Regular.ttf` (same glyphs and metrics, outlines converted to quadratic curves within 0.8 unit), a specimen (PDF, attached to the releases), and the Python scripts in `scripts/font/` (they need the page images and the text layer of the OCR version 1.0).

The PDF files of the edition use a copy of this font in which each glyph maps to one character (copies of the hyphen, dash and quote glyphs; small capitals renamed `a.sc` …), made with `scripts/font/fixfont.py`, so that text selection works in Poppler viewers without ActualText.

## Preview

Lines 17–23 of p. 454: above, the scan at 600 dpi, shown at the size of the print; below, the same lines set in the
font at 12 Didot points (12.84 pt) on 15.79 pt, with the word spaces stretched to the measure of the print (129.9 mm).

![The print and the font](img/specimen_print_and_font.png)

The glyphs taken from the main text. Under each glyph: the number of printed instances that were averaged.

Lower case and ligatures:

![Lower case](img/glyphs_lowercase.png)

Accented letters and œ:

![Accented letters](img/glyphs_accented.png)

Capitals (the capitals pooled from the four text sizes, B H K N Q R Z, and the derived glyphs are shown in the specimen only):

![Capitals](img/glyphs_capitals.png)

## How it was made

1. The text layer gave the text and the box of every word.
2. Words were cut into single sorts (letters, ligatures, marks) where the ink fell into as many groups as the text had sorts. The averages of these cuts served as first templates.
3. Every expected sort was then located in every word by template matching on the grey values, to a fraction of a pixel. 11,902 of 12,810 words of the main size were accepted (58,952 sorts).
4. For each sort, up to 2,000 instances were resampled on a common grid (2400 dpi-equivalent), registered and averaged (trimmed mean).
5. The outline was taken as the half-level contour of the average after correction of the measured blur of the scans (Gaussian, sigma 74 µm; the 300-dpi and 600-dpi pages have the same blur). Calibration on synthetic strokes: widths are right within about 7 % for strokes of 0.1 mm or more.
6. Contours were converted to Bézier curves with potrace (Python port).

Words that contained a given capital, cut out of the scans with the boxes of the text layer (steps 1–3). Capitals of the
smaller sizes were pooled with them after enlargement:

![Instances of capitals in the scans](img/instances_capitals.png)

The lower case as it was after averaging (step 4), with the half-level contour (red, step 5) and the baseline (green);
n was the number of instances at that intermediate stage (k: 6 then, 13 in the font). The averaged w (7 instances)
gave only the offset of the two v that form the w of the font:

![Averaged lower case](img/averaged_lowercase.png)

The font was checked against the print: above, the scan; in the middle, the scan and the same lines set in the font,
superposed (red: ink only in the scan; cyan: ink only in the font); below, the lines set in the font:

![Scan, overlay and font](img/scan_overlay_font.jpg)

7. Spacing comes from 47,000 measured distances between neighbouring sorts inside words, and 10,000 across word spaces for sorts that stand at the edges of words. A model with one left and one right side bearing per sort fits them with a residual of 0.2 px at 600 dpi: the type has no pair-specific spacing, so the font has none either (one exception, see Use).

## Measurements of the print

| Quantity | Value |
|---|---|
| Body (taken as) | 12 Didot points = 4.512 mm = 1000 font units |
| Word space, median | 333 units (1/3 em); clusters at 1/4, 1/3 and 1/2 em |
| Comma, full stop | 250 units (1/4 em) |
| Figures | 500 units (1/2 em), all equal |
| Parentheses | 1/3 em |
| Line pitch | 5.57 mm (1.234 em) |
| Measure, paragraph indent | 130 mm, 1 em |
| x-height / capitals / ascenders / descenders | 459 / 689 / about 700 / about −240 units (2.07 / 3.11 / 3.16 / 1.08 mm) |
| Small capitals | 490 units (0.71 of the capitals) |
| Stems: lower case, capitals | 0.42 mm, 0.57 mm |
| Hairlines, serifs | 0.13–0.18 mm |
| White before ; and ? | about 180 units in the print (font: 59 and 45); after ; about 130 units before the word space (font: 46) |

The round fractions of the em found for spaces, points and figures support the 12-point body. Words set in the font differ in length from the printed words by 0.0 % in the median, with a spread of 1.9 % (the print itself varies: letter-spaced lines, paper).

The document uses four text sizes (12, 10, 9.5 and 8 Didot points by the widths of their words). They are different cuts (proportions and weight differ), so only the main size is reproduced. The figures of this fount are heavier than its letters, in the print as in the font.

## Glyphs (157)

| Source | Glyphs | Instances averaged |
|---|---|---|
| Main text | a–z except w; à ç è é ê î ï ô ù œ; ff fi fl ffi; A C D E F G I J L M O P S T U V X; . , ; : ? ’ ( ) - | 2 to 2,000 (see specimen) |
| Main text + page numbers | 0–8; 9 from page numbers only | 13 to 77 |
| Running heads + author names | small capitals A C D E F G H I K L M N O P R S T U Y É | 8 to 146 |
| All four text sizes, enlarged to the main size, checked by eye | B H K N Q R Z; long dash (main size only) | 5 to 15 |
| Derived | W, w: two V, two v at the offset given by the real letter (2 and 7 instances); Y: small capital enlarged; small capitals B J Q V W X Z: capitals reduced; accented capitals and small capitals, â ä ë ö ü û: letter plus accent of another glyph; ‘ “ ”: from the apostrophe; short dash: long dash at half length | – |

Least reliable outlines (few instances): : (2), ? (3), G, Q, R, Z (5), N (6), H (9), F, M, ç (11), k (13), U (14). The print contains no capital Y and two capital W.

Not in the font: italic, Greek, superior figures and letters, ! [ ] / & % = + « » § * ° º ′ ½, Ç Œ Æ æ ß å ñ.

## Use

- Original size: 12.84 pt (12 Didot points) on 15.79 pt. The default line spacing stored in the font has this ratio.
- OpenType features: `liga` (ff fi fl ffi), `smcp` and `c2sc` (small capitals from lower case and from capitals), `kern`.
- `kern` holds one rule: space after f and ff before tall glyphs without a ligature (b h k l, capitals, ’ ” ) ?). The f overhangs its body as the metal sort did; a compositor put a thin space there.
- ; : ? carry the side bearings of , and . (English usage). For the spacing of the print, put U+202F (125 units in this font) before ; and ?.
- U+2010, U+2011 and U+00AD give the hyphen.
- Text extraction from a PDF returns small capitals as capitals (the glyphs are named A.sc, B.sc …). With XeTeX, `\XeTeXgenerateactualtext=1` stores the typed characters instead.
- No hinting: intended for print and PDF.

## Test: pages 445–499 set again

`Fol_1872_FR_typeset.pdf` sets the 55 pages again, line for line, with the measured word spaces of the print (see `Fol_1872_FR_typeset_notes.md`). For a line set in the font to reach its printed length, each of its spaces had to be changed by 0.21 bp on average (0.9 px at 300 dpi). 28 of 2,051 line segments were too long even with spaces of 1/5 em and were narrowed, by 1.4 % in the median.

## Limits

- Serif tips, brackets and the thinnest strokes are at the limit of the scans. Ink spread and blur round them. One page of body text scanned at 1200 dpi or more would allow calibrating them.
- The outlines keep the irregularities of the averaged print. Nothing was regularised (stems are not forced to one width, serifs not flattened).
- Outlines of rare letters are rougher than those of frequent ones.
- Side bearings of capitals that were pooled or derived, and left bearings of most capitals, follow letters with the same kind of side (stem, round, diagonal), because capitals nearly always follow a word space, which varies from line to line.

## Licence

CC0 1.0 Universal (https://creativecommons.org/publicdomain/zero/1.0/): dedicated to the public domain.

## Metadata

Written by `scripts/font/setmeta.py` into both files: copyright notice (none claimed), licence and licence URL (name IDs
13 and 14), designer field (original type from an unidentified foundry, in use at the Imprimerie Ramboz et Schuchardt,
Geneva; digital outlines 2026), description with the source, URL of this repository, version, unique identifier,
OS/2 code page Latin 1. Only Windows name records are kept.

Remaining remarks of Font Bakery (universal profile), left as they are:

- Vertical metrics: `OS/2.sTypoAscender` (740) differs from `hhea.ascent` (920), and `hhea.lineGap` is not 0. The
  line spacing stored in the font is that of the print (15.79 pt for 12.84 pt); changing these values changes the
  default line spacing in some applications.
- Lower case without a capital in the font (ç œ and others; see Not in the font).
- `smcp` lookups come after `liga`; no ligature caret positions; the TrueType file has no hinting.

The PDF files of the edition embed subsets of a copy made from version 1.1; embedded subsets carry no licence fields.

## Left open

- Italic. The print uses it for few words: figure numbers, the key on p. 492, reference letters, a few names (about 30 words of three letters or more, about 100 shorter items). Too few instances for an averaged italic alphabet.
- Greek letters and the missing characters listed above.
- Fonts for the three smaller sizes.
