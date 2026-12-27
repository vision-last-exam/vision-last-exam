# art-mirrorball-code-001 authoring notes

- `generate.py` ray-renders the two 1600x1200 pinhole photographs of a chrome
  sphere (R = 0.080 m) on a checkerboard tabletop. The curved screen behind the
  camera occupies world spherical coordinates phi in [100°, 160°], theta in
  [-20°, 20°] and displays `K7M4Q9`; it is outside the direct field of view and
  appears only as a strongly compressed sliver near the sphere's right limb.
  Camera: f = 1800 px, principal point (800,600), aimed at sphere centre,
  distance 0.300 m, elevation 25°, azimuths -10° / +10°.
- `solvability_check.py` implements the inverse specular reflection mapping
  using only the public photos and the stated camera/sphere parameters; the
  saved equirectangular unwraps (`unwrap_check_1.png`, `unwrap_check_2.png`)
  show the readable code `K7M4Q9`.
- GT: `tests/gt.json` (`code = "K7M4Q9"`).
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.