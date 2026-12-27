# phys-thinfilm-code-001 authoring notes

- `generate.py` renders the six 1024x768 images from the stated single-layer
  SiO2-on-Si thin-film reflectance model with Gaussian RGB sensitivities and
  a fixed sRGB exposure. The six pads encode digits `417305` at 8 nm thickness
  steps (100 + 8*d nm), background field 20 nm, bare-Si border 0 nm.
- `solvability_check.py` reads only the public images, calibrates the exposure
  gain from the bare-Si border, fits each pad's thickness by the stated model
  over all six angles, and recovers the digits with sub-nanometre residual.
  Run: `python3 authoring/solvability_check.py` -> decoded code `417305`.
- GT: `tests/gt.json` (`code = "417305"`).
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.