# art-halftone-screen-001 authoring notes

- `generate.py` deterministically renders `environment/assets/poster.png`
  (1800x1200 RGB, seed 2026122702): a synthetic CMYK halftone geometric poster
  using idealized subtractive inks and round-dot AM screens (pitch 8 px).
- C/M/K use fixed screen angles 15/75/45 deg. The yellow separation has constant
  coverage 0.28 on the code panel; inside a 23x5 grid of 32x32 px cells
  (top-left 532,520) yellow uses 30 deg for bit 1 and 0 deg for bit 0.
  Digits use the 3x5 font from `instruction.md`; GT code is `390847`.
- `solvability_check.py` reads only the public PNG, extracts the blue channel
  (ideal yellow ink affects blue), computes FFT band energy at the 0-deg and
  30-deg screen reciprocal-lattice peaks for every 32x32 cell, and decodes the
  glyphs. All 115 cells classify correctly; decoded code equals GT `390847`.
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.