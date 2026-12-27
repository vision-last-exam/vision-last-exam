# ind-thermography-void-001 authoring notes

- `generate.py` renders the 15 s / 15 fps / 1100x760 silent false-colour IR video
  (mp4v) from the stated flash-thermography diffusion model with four buried
  adiabatic circular gaps (depths 1.5, 2.5, 3.5, 5.0 mm; centres and radii in
  the script). The committed `environment/assets/input.mp4` was losslessly
  re-encoded to H.264 (`libx264 -crf 14 -pix_fmt yuv420p -an`) for portability;
  the recovery check passes on the committed file.
  Colour bar maps linearly 0-10 K; plate rectangle is 840x600 px at 6 px/mm;
  frame f is at t = 0.50 + f/15 s.
- `solvability_check.py` decodes the colour bar, recovers the four anomalies,
  and fits the diffusion model: recovered depths 1.59/2.61/3.61/4.95 mm and
  centres within ~1.5 mm of GT (tolerances 0.5 mm / 3.0 mm). Run:
  `python3 authoring/solvability_check.py`.
- GT: `tests/gt.json`.
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.
