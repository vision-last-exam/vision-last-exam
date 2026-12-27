# art-jacquard-bitweave-001 authoring notes

- `generate.py` deterministically renders `environment/assets/jacquard.png`
  (1800x1200 RGB, seed 2026122706): a synthetic silk jacquard plain weave
  (thread pitch 12 px, identical-colour warp/weft yarns with directional
  float shading). A 6-column x 4-row grid of 36x36 px cells (top-left 792,528)
  overrides the plain weave: each cell is 3 warps x 3 wefts; bit 1 = all
  warp-faced, bit 0 = all weft-faced. Columns are six digits left-to-right,
  rows are BCD bits MSB first; encoded code is `729451`.
- `solvability_check.py` reads only the public PNG: computes horizontal and
  vertical absolute grayscale gradients inside each 36x36 cell (3 px inset);
  warp-faced cells (vertical ridges) have much larger horizontal gradient,
  weft-faced cells have larger vertical gradient. All 24 cells classify
  correctly (minimum directional gradient ratio 3.85); column bits decode via
  BCD to `729451`.
- `block_crop_2x_reference.png` is a 2x nearest-neighbour crop for visual
  reference of the weave pattern.
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.