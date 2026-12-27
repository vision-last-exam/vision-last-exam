# Authoring & Validation Notes — `trans-sat-airframe-001`

## Solvability Reason

1. **Decisive regions & cues:** Each of the 15 lossless `512 × 512` pan-sharpened Maxar WorldView-3 tiles (`~30 cm/px`) captures a distinct airport apron containing 3–15 complete, unclipped fixed-wing aircraft (`105` aircraft total, `truncated == 0`, `partialDec == 1.0`), accompanied by 4 zoomed morphological reference exemplars illustrating straight wings, swept wings, triangular delta wings, and 4-engine wing-mounted nacelles.
2. **Extraction & derivation chain:** Zoomed multi-scale scanning locates every parked airframe (including `22–35 px` light propeller aircraft beside hangars, shadows, and vehicles) to obtain `aircraft_count`, classifies each planform's leading-edge sweep geometry (`swept` vs `straight` vs triangular `delta`) for `swept_wing_count`, inspects wing leading edges and shadow projections for four discrete wing-mounted nacelles (`has_four_engine`), identifies the smallest-wingspan airframe (`smallest_aircraft_point`), and measures wingtip-to-wingtip pixel spans of the largest and smallest airframes to compute the exact GSD-invariant ratio `wingspan_ratio = max_wingspan_px / min_wingspan_px`.
3. **Uniqueness & tolerance margin:** All 15 tiles contain strictly unclipped airframes verified by human-eye inspection against RarePlanes' expert-annotated physical aviation attributes; `smallest_aircraft_point` accepts any point within `15.0 px` of any aircraft within `max(1.5 m, 12%)` of the minimum wingspan (eliminating tie fragility), and `wingspan_ratio` tolerance `max(0.25, 15% relative error)` exceeds the `~5–8%` (`±2 px`) wingtip measurement error on `30 cm/px` imagery.

## Airgapped Double-Flagship Blind Evaluation (`--network none`, 28 turns, `run_bash` + `view_images`)

| Model | Reasoning Effort | Turns | Elapsed | Reward | Partial Score (`75` checks / `15` tiles) | Failure Attribution |
|---|---:|---:|---:|---:|---|---|
| `GPT-6.3 Astra` | `xhigh` | 28 | 663 s | `0` | `64/75` checks, `7/15` exact tiles (`count 14/15`, `4-eng 15/15`, `smallest 14/15`, `ratio 12/15`, `swept 9/15`) | Clean valid JSON (`err=None`); missed 1 camouflaged small aircraft (`tile_12`), mis-localized smallest snowy-apron aircraft (`tile_14`), mis-measured 3 wingspan ratios, and miscounted swept vs straight/delta wings on 6 dense tiles. |
| `Claude Opus 5.6` | `xhigh` | 28 | 584 s | `0` | `46/75` checks, `1/15` exact tiles (`count 13/15`, `4-eng 13/15`, `smallest 9/15`, `ratio 5/15`, `swept 6/15`) | Clean valid JSON (`err=None`); missed 2 aircraft counts, 2 four-engine nacelle detections, 6 smallest-aircraft localizations, 9 swept-wing counts, and 10 wingspan ratios. |

## Media & Privacy Audit

- All 20 PNG assets (`5.23 MiB` total) are lossless PNGs written via OpenCV with zero EXIF, GPS, GeoTIFF, or tEXt metadata chunks.
- Overhead `30 cm/px` orbital satellite airport tiles contain zero human faces (`face_policy = "strict_zero_face"`).
- All 15 test tiles originate from 15 strictly distinct airport prefixes and are randomized (`tile_01..tile_15`).
