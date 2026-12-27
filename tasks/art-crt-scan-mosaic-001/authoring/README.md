# art-crt-scan-mosaic-001 authoring notes

- `generate.py` deterministically renders `environment/assets/crt_scan.mp4`
  (800x600, 500 fps, 250 frames, 0.50 s, silent H.264; seed 2026122703).
  A 640x480 flat CRT canvas is mapped to the 800x600 image with radial barrel
  distortion `r_d = r_u * (1 - 0.10 r_u^2)` (normalized by 400 px, centre
  (400,300)). The CRT scans the canvas top-to-bottom at 50 Hz; the 500 fps
  global-shutter camera with 1/500 s exposure records only 48-row bands:
  frame `f` shows canvas rows `[48*(f mod 10), 48*(f mod 10)+48)`, so frames
  0..9 exactly tile the canvas.
- The static title card contains geometric art-deco artwork and the code
  `R8T2K5` drawn in a 3x5-cell block font (28 px cells, 16 px gaps). No single
  frame contains all five glyph rows.
- `solvability_check.py` reads only the public MP4: for each of the first 10
  frames it undoes the scan-band assignment and forward barrel map (10-band
  mosaic), reconstructs `authoring/reconstructed.png`, isolates the bright
  block glyphs, infers cell/gap geometry from the bright bounding box, matches
  the 3x5 patterns and recovers `R8T2K5` exactly.
- `title_card_reference.png` is the un-degraded card for visual comparison;
  `reconstructed.png` is produced by `solvability_check.py`.
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.