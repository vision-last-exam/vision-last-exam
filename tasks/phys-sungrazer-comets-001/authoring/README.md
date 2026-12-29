# Authoring Notes: `phys-sungrazer-comets-001`

## Source Provenance & License
- **Imagery:** NASA/ESA Solar and Heliospheric Observatory (SOHO) LASCO C3 white-light coronagraph calibrated `1024×1024` JPEG2000 frames retrieved via the NASA/ESA Helioviewer Project API (`https://api.helioviewer.org/v2/getJP2Image/`, `sourceId=5`). Each source JP2 embeds the original NASA/NRL LASCO FITS WCS header (`DATE_OBS`, `TIME_OBS`, `CRPIX1`, `CRPIX2`, `CDELT1`, `CDELT2`, `CROTA1`).
- **License:** Public Domain (U.S. Government / NASA-ESA SOHO Open Scientific Data Policy).
- **Privacy / Media Hygiene:** Strictly non-human astronomical coronagraph observations (`face_policy = "strict_zero_face"`, `audio_removed = true`). All 12 clips were visually inspected via contact sheets (`0` faces, `0` timestamps/watermarks/logos, `0` missing-block dropouts).

## Independent Authoritative Ground Truth (Zero Circularity)
- Every comet's ground-truth pixel positions (`start` = frame `0`, `mid` = frame `T // 2`, `end` = frame `T - 1`) are projected directly from **NASA JPL Horizons spacecraft-centric ephemerides** (`https://ssd.jpl.nasa.gov/api/horizons.api`, observer `CENTER='500@-21'` = SOHO spacecraft) and Sun RA/Dec + Solar North Pole angle (`COMMAND='10', QUANTITIES='1,17'`) through each frame's embedded FITS WCS calibration (`CRPIX1, CRPIX2, CDELT1, CDELT2`), scaled by `0.75` to the `768×768` video grid.
- **Completeness & Planet Isolation Audit:** Using the full NASA JPL Small-Body Database catalog (`q < 0.35 AU`, 1,231 comets across `2000–2026`), every positive clip was audited to have **zero other cataloged comets within `±2 days`**, every negative clip was audited to have **zero cataloged comets within `±5 days`**, and every clip was audited via JPL Horizons (`199, 299, 499, 599, 699`) to have **zero bright planets inside the LASCO C3 field of view (`< 8.5°`)**.
- Empirical cross-check against raw star-subtracted pixels confirms `0.0–4.0 px` alignment across all 9 comets before packaging.

## Clip Diversity (`12` clips, `261` frames, `32.6 s` at `8 fps`, `~19.0 MiB`)
- **Cardinality:** `9` single-comet positive clips + `3` zero-comet negative clips (`clip_02`, `clip_07`, `clip_11`).
- **Orbital Families & Directions:** Kreutz sungrazers (`i ≈ 142–145°`), Meyer/non-Kreutz sungrazer (`C/2015 D1`, `i = 69.6°`, plunging down-left), and periodic sunskirter `96P/Machholz 1` (`i = 58.1°`, 2012 & 2023 apparitions crossing above the solar equator from opposite sides).
- **Spacecraft Roll Balance:** Exact `50/50` split (`6` clips at `~0°` roll with occulter pylon lower-left; `6` clips at `~180°` roll with occulter pylon upper-right).
- **Astrophysical Distractors:** `300+` coherently drifting background stars per clip, `200–700+` single-frame cosmic-ray / SEP proton-storm hits per frame (including the March 7, 2012 X5.4 proton-storm snow blizzard on `clip_02`), and massive erupting solar Coronal Mass Ejections (CMEs) sweeping directly across comet paths (`clip_01`, `clip_04`, `clip_09`, `clip_12`, `clip_07`).

## Oracle & Classical CV Verification
- **Blind Non-ML Astrophysics Oracle (`solution/solve.py`):** Temporal-median + spatial DoG coronal suppression -> SEP-storm-immune phase-correlation star-field drift estimation & template subtraction -> local spatial MAD normalization -> exhaustive 3D velocity-space trimmed shift-and-stack (KBMOD) -> two-stage IRLS linear/quadratic Keplerian refinement + split-half temporal consistency + time-shifted counterfactual null subtraction.
- **Classical CV Baselines (zero domain star-field registration / KBMOD):** Verified against `MOG2+Hungarian`, `Median-BG+Hungarian`, `Spatial-DoG+Hungarian`, and `Median-BG+IoU-SORT` — all four score `reward = 0` (`0/9` on positive comet clips) because drifting background stars and cosmic-ray snow swamp naive foreground/blob trackers.
- See `authoring/blind_eval.md` for full local validator, baseline, and airgapped flagship blind-eval results.
