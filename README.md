# Hermann Fol (1872), *Études sur les Appendiculaires du détroit de Messine*

A new edition of Hermann Fol's memoir on the Appendicularians (Larvacea) of the Strait of
Messina, published in the *Mémoires de la Société de physique et d'histoire naturelle de
Genève*, tome XXI, 2ᵉ partie (1872), pp. 445–499, plates I–XI:

- a corrected transcription of the French text;
- an English translation;
- PDF files of both, set in *OikoFol Regular*, a typeface drawn from the print, with the
  figures and plates traced as vector drawings.

Work in progress.

## Content

| Path | Content |
|---|---|
| `Fol_1872_FR.rtf` | French text: the OCR layer of the scans, copied and corrected, with head notes on provenance and corrections (2022). |
| `Fol_1872_FR.docx` | The same text in Word format, with footnotes. |
| `Fol_1872_EN.docx` | English translation. |
| `font/` | *OikoFol Regular* (CC0), the typeface of the print. |
| `figures/` | Inset figures, ornaments, braces and rule as SVG. |
| `scripts/` | The scripts that build the PDF files, the font, the figures and the plates. |
| `docs/` | Notes on the method and on decisions. |

The Word documents are the sources of the texts of the PDF files. Their first commit holds
them as made in 2022; later commits hold the revision of 2026, so that `git log -p` shows it.

Built files (PDF files, SVG files of the plates, cleaned images of the plates) are not
committed: they are attached to the releases.

## Sources

The scans of the copy used for this edition (600-dpi TIFF files of the pages with figures
and of the plates, 300-dpi JPEG files of the other pages) are on Zenodo:
[10.5281/zenodo.24912251](https://doi.org/10.5281/zenodo.24912251).

## Comparing Word documents

`.gitattributes` assigns the `pandoc` diff driver to `.docx` files. To see their changes as
text, install [pandoc](https://pandoc.org) and run once in your clone:

    git config diff.pandoc.textconv "pandoc --to=plain --wrap=none"

## Licence

CC0 1.0 Universal (see `LICENSE`).
