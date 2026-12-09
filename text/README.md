# Texts

| Folder | Text | Notes |
|---|---|---|
| `original/` | `Fol_1872_original.md`: the French text as printed in 1872, page by page and line by line. | `README.md` |
| `fr/` | `Fol_1872_FR.md`: the French text with the corrections of this edition (spelling, abbreviations, measurements, names). | `README.md` |
| `en/` | `Fol_1872_EN.md`: the English translation, made from `fr/`. | `README.md` |

Notes common to all texts (provenance of the copy, licence) are in `../README.md`.

## Markdown conventions

The texts of `fr/` and of the translations use [Pandoc Markdown](https://pandoc.org/MANUAL.html#pandocs-markdown):

- one sentence per line, paragraphs separated by a blank line (line breaks inside a paragraph are read as spaces);
- the title of the memoir is a level-1 heading (`# `);
- `*italic*`, `**bold**`, `***bold italic***` (the keywords at the head of sections), `[small capitals]{.smallcaps}`
  (author names), `^superscript^`;
- footnote calls `[^1]` in the text, and the footnotes `[^1]: …` at the end of the file;
- the inset figures are links to their SVG files in `../figures/`, each in a paragraph of its own before its legend
  (`![Fig. 4](../../figures/Fol_1872_fig4.svg)`); the scripts skip them;
- characters as typed: no-break spaces (U+00A0) after “Fig.”, before `;` `:` `?` `!` in French and between a number and its
  unit; the hyphen of compound words U+2010; apostrophes U+2019;
- `\` before the characters that Markdown would otherwise read as markup (`\*`).

`scripts/text/mdtext.py` reads these files into paragraphs of styled runs for the typesetting scripts
(`python3 scripts/text/mdtext.py check text/en/Fol_1872_EN.md`). Pandoc converts them to other formats, for instance
`pandoc -f markdown-smart --resource-path=text/en text/en/Fol_1872_EN.md -o Fol_1872_EN.docx` (Pandoc converts
the SVG figures to PNG for Word only if `rsvg-convert` is installed).

## Adding a translation

1. Make a folder named by the language code (ISO 639-1), for instance `de/`.
2. Translate `fr/Fol_1872_FR.md` into `de/Fol_1872_DE.md`, paragraph by paragraph, keeping the same paragraphs, footnotes
   and markup, so that the paragraphs of the two files correspond one to one as far as possible.
3. Write `de/README.md`: who translated, from which text and when, and the choices of the translation (terms, spelling,
   names). The notes of `en/README.md` can serve as a model.
4. Add the folder to the table above.

The typesetting of a translation in the manner of the print (as `scripts/typeset_en/` does for English) needs its own
scripts; the pairing of paragraphs with the French text is the starting point.
