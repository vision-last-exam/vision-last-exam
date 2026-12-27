# art-bokeh-deconv-001 authoring notes

- `generate.py` deterministically renders `environment/assets/bokeh_1.png` and
  `bokeh_2.png` (1600x1200 RGB, seeds 2026122704/2026122705): a synthetic night
  scene with a bright lightbox sign (sign panel x in [400,1200), y in [470,730))
  carrying the code `H6D2N9` in a 3x5 block font, convolved with two known
  regular-polygon aperture PSFs (7-gon R=42 px phi=10 deg; 5-gon R=32 px
  phi=36 deg), plus a sharp foreground railing and mild sensor noise.
- The raw sign is unreadable: glyph strokes merge into overlapping bokeh blobs
  (naive threshold OCR on raw images fails for both photos).
- `solvability_check.py` reads only the two public PNGs: constructs the exact
  normalized polygon kernels (8x8 supersampling), Wiener-deconvolves each
  image with lambda_rel=0.002, crops/isolates the dark block glyphs and
  template-matches the 3x5 bitmap font. Both photos independently recover
  `H6D2N9`; deconvolved sign crops are saved as `deconv_sign_1.png` and
  `deconv_sign_2.png`, and the unblurred background reference is
  `sharp_background_reference.png`.
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.