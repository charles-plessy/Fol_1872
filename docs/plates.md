# Plates I–XI

Source: the 600-dpi TIFF files of the plates (Zenodo record 10.5281/zenodo.24912251).
Scripts: `scripts/plates/` (`plate3.py`, plate I by default, `plN.json` for the others; `plate.py`, `plate2.py` and
`plate3_pl1.py` are earlier versions) and `scripts/letters/`.

Two outputs per plate, attached to the releases:

- **B, grey dots (SVG), one file per figure and one of the whole plate.** The engraving is traced as filled polygons in five grey levels
  (190, 155, 120, 85, 45), from the darkness of the red channel after an adaptive threshold
  and a 2× upsampling, with a gamma of 1.4. Each figure of a plate is a region of its own
  (`plN.json`), and the frame rule is drawn as a rule.
- **C, cleaned image (JPEG).** The scan with the paper turned white and the stains removed.

## Stain test

Some dots of the scans are stains of the paper, not ink. They are told apart by colour: for
each dot, the optical densities in the red and blue channels are measured against the local
paper (closing of 41 px and blur of 30 px). Ink follows blue ≈ 1.08 × red + 0.03; a stain has
more blue than that. With ex the excess of blue and r = blue / red:

- small dots (largest side ≤ 160 px at 1200 dpi): stain if r ≥ 2.2 and ex > 0.025, or
  r ≥ 1.9 and ex > 0.065, or ex > 0.08;
- longer dots: stain if r ≥ 2.4 and ex > 0.08;
- in dense areas (density ≥ 0.1, Gaussian of σ 40 px at 600 dpi), the excess must also stand
  above that of the neighbourhood: ex − nx > 0.15, or r ≥ 2.8 and ex − nx > 0.05.

Stains are left out of B and filled in C (inpainting, Telea). `stain=0` gives the output
without the test. `check_stain.py`, `stain_review.py`, `stainsheet.py` and `diffview.py`
make the sheets used to check the rule.

## Reference letters

The engraved letters (649 on the plates, 79 in the figures) are erased from the scans and
drawn again with GFS Didot Italic; see `scripts/letters/README.md`. The plates are traced
again from the erased scans. The cleaned images (C) keep the engraved letters.
