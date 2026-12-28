# `trans-swir-drones-001` — Authoring Notes & Provenance

## Ground-Truth Provenance
- **Source dataset:** AMIST2026 IR Multi-Drone Dataset (Zenodo DOI `10.5281/zenodo.23544070`, `https://zenodo.org/records/23544070`), published 2026 under **CC-BY-4.0**.
- **Modality & Privacy:** Raw monochrome short-wave infrared (SWIR, 0.9–1.7 μm) recordings from stationary ground-based cameras (`strict_zero_face`, zero watermarks, zero OSD text, zero audio tracks).
- **Exact transform (`authoring/build.py`):** 12 non-overlapping excerpts spanning Locations A.1, C, and D across morning, afternoon, and night captures. Each source PNG (`1920x1080` with uniform pillarbox margins outside `x in [284, 1635]`) is cropped strictly inside the active sensor aperture (`x in [292, 1628)`, `y in [4, 1076)`), area-resized to `960x768`, anonymized into non-periodic order `clip_01.mp4` .. `clip_12.mp4`, and encoded with `libx264` CRF 22 (`-an -map_metadata -1 -fflags +bitexact`, `23.51 MiB` total across 971 frames / `64.73 s` at 15.0 fps). Ground-truth bounding-box centers from AMIST2026's official MOT `gt/gt.txt` (`class == 1` multirotor drone) are transformed analytically by the exact crop/scale affine map into `tests/ground_truth.json`.

## Roster Summary (`27` persistent drones, `3` full-span airplanes, `6` birds, `2` zero-drone negatives)

| Anon ID | Source Seq | Frames | Drones | Distractors / Imaging Regime | Oracle Max Err (px) |
|---|---|---:|---:|---|---:|
| `clip_01` | `415` (`1..100`) | 100 | 2 | Tiny bright drones, `2.0 px` full overlap + 2 birds + clouds | `2.67` |
| `clip_02` | `072` (`21..62`) | 42 | 0 | True negative #1: 1 full-span bright airliner (`str=1.000`) | `0.00` |
| `clip_03` | `833` (`11..77`) | 67 | 5 | Dark morning drones (`ΔI=4..6` sky) + blazing airplane passing 17 px from D1 | `6.12` |
| `clip_04` | `669` (`50..94`) | 45 | 2 | Large dark drones weaving across 95% bright swaying SWIR tree canopy | `8.37` |
| `clip_05` | `098` (`25..135`) | 111 | 3 | Night SWIR mixed-polarity fast drones (up to `109 px/frame`, IoU=0) | `5.67` |
| `clip_06` | `416` (`1..61`) | 61 | 2 | Bright afternoon drones (1 hovering `0.6 px/f`) + swooping bird + clouds | `3.04` |
| `clip_07` | `421` (`1..76`) | 76 | 2 | Night SWIR high-ISO grain, 2 faint dark drones crossing at `4.6 px` | `5.48` |
| `clip_08` | `667` (`1..45`) | 45 | 0 | True negative #2: 98% wind-swayed bright SWIR trees only | `0.00` |
| `clip_09` | `413` (`11..153`) | 143 | 2 | Fast crossing bright drones (`10.7 px`, `49 px/f`) + drone-sized cruising plane | `3.97` |
| `clip_10` | `410` (`50..138`) | 89 | 2 | Tiny bright drones crossing at `7.6 px` in drifting clouds | `4.05` |
| `clip_11` | `834` (`21..131`) | 111 | 5 | 5 dark morning drones (`D3`/`D4` swap vertical order twice) | `8.95` |
| `clip_12` | `417` (`1..81`) | 81 | 2 | 2 ultra-hovering bright drones (`0.4–0.5 px/f`) + 3 birds + drifting clouds | `1.64` |

## Non-Triviality vs. Classical CV Baselines
All four standard default OpenCV/SciPy tracking pipelines score **`0 / 12` clips (`0%`)** under the exact `20.0 px` grading rule:

| Pipeline | Clips Passed | Exact Count Clips | Primary Failure Modes |
|---|---:|---:|---|
| OpenCV `MOG2` + Hungarian | `0 / 12` | `1 / 12` | Absorbs hovering drones (`clip_06`, `clip_12`), explodes on clouds/swaying trees, retains airplanes |
| Temporal Median-BG + Hungarian | `0 / 12` | `0 / 12` | Erases hovering drones, misses `ΔI=4..6` dark sky drones, merges crossing tracks, retains airplanes |
| Spatial DoG + Hungarian | `0 / 12` | `1 / 12` | Opposite-polarity halo duplicates, explodes on cranes/trees (`clip_03`, `clip_04`, `clip_08`, `clip_11`) |
| Temporal Median-BG + IoU SORT | `0 / 12` | `0 / 12` | Zero overlap (`IoU = 0`) on fast `49–109 px/frame` jumps (`clip_04`, `clip_05`, `clip_09`) |
| **Blind Non-ML SWIR Oracle (`solution/solve.py`)** | **`12 / 12`** | **`12 / 12`** | **`27 / 27` TP, `0` FP, `0` FN, worst anchor error `8.95 px` (`2.23x` inside `20.0 px` gate)** |

## Tolerance Justification & Uniqueness
- Every qualifying drone is present across `100%` of its clip frames (`0 .. T - 1`).
- Across all 12 clips, minimum drone-to-drone pairwise separation at any individual anchor frame (`start`, `mid`, `end`) is **`29.9 px`** (`clip_11` start, where `mid = 304.9 px`, `end = 149.9 px`; on all other 11 clips every anchor pair is `>= 46.2 px`), and swapping any two crossing drones incurs `205–687 px` error.
- The **`20.0 px` inclusive** Euclidean tolerance (`Decimal` exact squared-distance comparison, zero floating-point drift) exceeds the blind non-ML oracle's worst error (`8.95 px`) by `2.23x` while cleanly rejecting foliage-shadow drift (`26 px` on `clip_04`), rotor-tip splits, and identity swaps.
