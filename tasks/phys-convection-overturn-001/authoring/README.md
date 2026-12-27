# Authoring Notes: `phys-convection-overturn-001`

## Source Provenance

- **Dataset:** Stratified double-diffusive thermal convection & boiling mixing laboratory experiments (*Journal of Fluid Mechanics*, 2025), [Zenodo 15192184](https://doi.org/10.5281/zenodo.15192184), CC BY 4.0.
- **Included experiments (13):** `F3_S5`, `F4`, `F5` (heating power sweep), `S1`, `S2`, `S3`, `S4`, `S7` (initial syrup density sweep), `T1`, `T4_S6`, `T5`, `ST1_T6`, `ST3` (initial layer thickness & combined sweep), deterministically shuffled into `beakers/run_01.mp4 .. run_13.mp4`.

## Ground Truth & Anti-Shortcut Design

- Each silent video samples exact 5.0-second laboratory intervals (`0` audio streams, metadata stripped, total `14.10 MiB` in Git).
- `overturn_s` comes strictly from the independent immersed 1 Hz bottom thermocouple (`1ch`) sudden thermal plunge (`argmin 20s dT_1/dt`, `-7.9` to `-42.4 C`).
- `initial_ml` and `terrace_ml` convert the published *JFM* `ss=1,2,3,5.mat` interface heights (`h0_record`, `h1_record`) directly onto each beaker's visually verified printed `200–1000 mL` glass graduation scale.
- Withholding all thermocouple logs and varying camera framing (`366x296` to `636x532`), initial depths (`68–505 mL`), overturn times (`338–1377 s`), and terrace regimes (`terrace_formed = false` for `S1`, `true` for 12 runs) prevents fixed-pixel heuristics and sensor-bijection shortcuts.
