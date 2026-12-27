# art-optical-soundtrack-001 authoring notes

- `generate.py` deterministically renders `environment/assets/soundtrack_scan.png`
  (3200x1000 RGB, seed 2026122701): a synthetic 35 mm film scan with sprocket
  holes, grain, scratches and a unilateral variable-area optical soundtrack.
- Signal model: track `x in [260,2852)`, `y in [240,760)`; `y_b(t)=500+95*s(t)`;
  scan scale 3600 px/s, t=0 at x=260; six 0.10 s pure-tone bursts starting at
  `t_i=0.02+0.12*i`; frequency->digit table
  70/95/125/160/200/245/295/350/410/475 Hz -> 0..9.
- Encoded GT: `583127` (bursts 245, 410, 160, 95, 125, 350 Hz).
- `solvability_check.py` reads only the public PNG, extracts the boundary
  column-by-column, performs per-window Hann-windowed FFT and maps peaks to the
  stated frequency table. Estimated frequencies are within 0.02 Hz of the true
  tones, recovering `583127` exactly.
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.