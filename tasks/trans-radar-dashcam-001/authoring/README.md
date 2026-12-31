# Authoring Notes & Verification Report: `trans-radar-dashcam-001`

## 1. Task Concept & Distinction

`trans-radar-dashcam-001` evaluates **cross-view & cross-modal 3D spatial inversion** in real-world autonomous driving: matching `N = 12` shuffled forward-facing perspective RGB dashcam frames (`cam_01..cam_12.png`, `960x696`, horizontal FOV `80.72°`) in a strict 1-to-1 bijection against `N = 12` shuffled, unoriented 360° Bird's-Eye-View (BEV) 77 GHz FMCW millimeter-wave radar scans (`radar_01..radar_12.png`, `512x512`, `R = 75.0 m`, ego vehicle at exact image center `(255.5, 255.5)`), while simultaneously recovering each vehicle's continuous forward camera viewing azimuth `heading_deg` in `[0.0, 360.0)` (clockwise from image UP = `0°`, tolerance `<= 12.0°` inclusive).

Unlike planar nadir-to-nadir sub-ROI registration tasks, every dashcam image is a **ground-level 3D perspective projection** where vertical facades, trees, poles, curbs, parked vehicles, and oncoming traffic project under depth-dependent foreshortening and mutual occlusion, whereas the paired Navtech radar BEV encodes **horizontal range–azimuth 77 GHz microwave backscatter** (specular building walls, metallic vehicles, curb edges, radar shadow behind obstacles, and dark open asphalt corridors). Solving all 12 items jointly requires reconstructing the 3D metric street topology (turns, curves, T-junctions, 4-way intersections, multi-story facades, parked/moving vehicle layouts, and parking-lot geometry) and projecting that 3D layout onto the top-down circular radar coordinate frame without mirror flip.

## 2. Data Provenance, Licensing & Privacy

- **Dataset:** Boreas Autonomous Driving Dataset (University of Toronto, Autonomous Space Robotics Lab — ASRL; Burnett et al., *IJRR* 2023), publicly hosted on AWS Open Data (`https://boreas.s3.amazonaws.com/`).
- **License:** Creative Commons Attribution 4.0 International (**CC-BY-4.0**). Full attribution and modification record in `NOTICE`.
- **Single-Sequence Consistency:** All 12 scenes come from one dry, diffuse-overcast daytime drive (`boreas-2021-03-30-14-23`, leaf-off early spring with zero lens raindrops and zero directional sun-shadow cues), eliminating cross-sequence exposure, weather, or radar-resolution clustering leaks.
- **Strict Non-Overlap:** All 12 locations are separated by at least **`187.6 m`** pairwise Euclidean distance (`> 2 × 75.0 m = 150.0 m`, `>= 37.6 m` safety clearance), guaranteeing zero shared radar coverage across scenes.
- **Privacy & Hygiene (`strict_zero_face`):**
  - Every camera frame was visually inspected at full `960x696` resolution to confirm **zero pedestrians and zero human faces** anywhere in frame.
  - Boreas officially anonymizes (blurs) all vehicle license plates prior to public release; inspected 1:1 pixel crops confirm zero legible plates and zero street-name signs.
  - All 24 PNG assets are lossless and verified free of ancillary metadata chunks (`0` `tEXt`/`zTXt`/`iTXt`/`eXIf`/`tIME` chunks). Total asset size is **`10.30 MiB`** (`<= 30 MiB` cap).

## 3. Hardware-Calibrated Ground Truth & Anti-Leak Pipeline (`authoring/build.py`)

Ground truth requires **zero human annotation** and is derived directly from Boreas factory calibration and RTK-GNSS/INS navigation files:

1. **Rigid Roof-Mount Extrinsics:** `T_radar_camera = T_radar_lidar @ inv(T_camera_lidar)` yields the exact camera optical axis inside the radar frame (`cam_az_in_radar = +0.145°`) and pinhole intrinsics `P_camera` (`fx = 1440.16`, `2448 px` native width -> exact `HFOV = 80.72°`).
2. **Continuous 3-Scan Seam-Free Radar Stream:** Raw Navtech CIR204-H 4 Hz radar files split each rotation at `az = 0°`, creating a `0.25 s` motion/speckle discontinuity aligned with vehicle forward heading. To eliminate this leak physically without synthetic editing, `build.py` concatenates three consecutive rotations (`scan[idx-1]`, `scan[idx]`, `scan[idx+1]`), extracts a contiguous 360° physical sweep starting at an independent uniform random azimuth `phi_seam_deg` with a 4-ray (`3.6°`) linear overlap cross-fade, and retains continuous `0.625 ms` ray spacing straight across camera forward (`az = 0°`).
3. **Exact SE(2) Motion Deskewing:** Every pixel in the output radar BEV is deskewed to the exact camera shutter timestamp `t_cam` via 3 fixed-point ray-timestamp iterations against 4 Hz Applanix POS LV RTK-GNSS/INS poses (`applanix/radar_poses.csv`, Z-vertical frame with verified zero gimbal lock).
4. **Native Polar-Space Random Rotation:** The target random azimuth `heading_deg` (stratified-uniform over `[0°, 360°)` with independent camera/radar filename permutations and zero fixed points) is applied natively in polar ray coordinates *prior* to Cartesian bilinear `cv2.remap`, preventing post-Cartesian rotation grid / cyclostationary FFT orientation leakage.

## 4. Red-Team Classical CV, IPM & Forensic Spectral Audit (`authoring/check.py`)

Evaluated directly on the built lossless PNGs in `environment/assets/{cam,radar}/` (`N = 12`, heading tolerance `<= 12.0°`, exact `seed = 20261231`):

| Audit / Attack Family | Protocol | Result (Built PNGs) | Reference / Target |
|---|---|---|---|
| **0. Mandatory Same-Modality Self-Check (`Radar <-> Radar` 80.7° wedge)** | Unrotated 80.7° radar wedge vs rotated 360° radar BEVs | **`ID = 12/12`, `FULL = 12/12`, `max_err = 0.56°`** | Proves exact coordinate & heading math |
| **META. Stripped PNG Metadata Audit** | Scan all 24 PNGs for `tEXt/zTXt/iTXt/eXIf/tIME` | **`0` forbidden chunks** | `0` required |
| **F1. Sweep-Seam Discontinuity Attack** | Max polar angular gradient (oracle ID) | **`2/12`** (independent seam hits `0/12`) | Chance `0.8/12` |
| **F2. Dark-Corridor Road-Axis Heuristic** | Smoothed min-intensity azimuth (oracle ID, 3 radial bands) | **`mod360 = 4/12`, `mod180 = 6/12`** | Insufficient for blind ID+heading |
| **F3. Flat-Ground IPM 360° Polar NCC + Hungarian** | **108 configs** (3 heights × 3 pitches × 2 range bands × 6 features) | **PEAK `FULL = 4/12`, `ID = 5/12`** (`oracleID = 7/12`) | Far below 12/12 even across 108-config sweep |
| **F4. 1D Azimuthal Skyline / Edge / Openness Sweep** | **36 configs** (6 camera profiles × 6 radar radial reductions) | **PEAK `FULL = 1/12`, `ID = 2/12`** (`oracleID = 3/12`) | Near chance |
| **F5. SIFT / ORB Keypoints (IPM <-> Radar)** | Ratio-test keypoint matching + Hungarian | **SIFT `0/12`, ORB `0/12`** | Chance `1/12` |
| **F6. Global Clutter / Openness Descriptor** | 4D standardized global stats + Hungarian | **`ID = 1/12`** | Chance `1/12` |
| **FFT. 2D FFT Orientation Audit (Built `N=12`)** | `HF_cyclo` (`0.30..0.46 cyc/px`) & `PSD` (`0.04..0.18 cyc/px`) mod 90° | **`HF_cyclo_err90 = 22.96°` (`3/12`)**, **`PSD_err90 = 21.66°` (`3/12`)** | Exact random baseline `22.50°` |
| **FFT. 5-Seed 60-Image Spectral Batch Audit** | 5 independent random rotation/seam seeds (`60` scans) | **`HF_cyclo_err90 = 23.72 ± 1.84°`**, **`PSD_err90 = 20.35 ± 1.89°`** | Consistent with `22.50°` uniform random |

## 5. Local Harness & Verifier Verification

- `scripts/validate_tasks.py tasks/trans-radar-dashcam-001`: **PASSED (`0` errors, `0` warnings)**.
- `scripts/audit_prompt_examples.py --task trans-radar-dashcam-001`: **`0` matching examples, `0` periodic series**.
- `authoring/test_verifier_regressions.py`: **`21/21` PASSED** (exact oracle, `11.999°` pass, `12.001°` fail, wrap-around, swaps, bijection violations, duplicate keys, `NaN`/`Infinity`, booleans, negative heading, `10**400` overflow, unpaired surrogate `"\ud800"`, missing/empty/truncated/wrong-root inputs).
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan --strict-extreme-values`: **`11/11` PASSED**.
- Harbor Docker `oracle` validation: **PASSED (`reward = 1.0`, `0` exceptions, `31 s`)**.
- Harbor Docker `nop` validation: **PASSED (`reward = 0.0`, `0` exceptions, `28 s`)**.

## 6. Frontier Model Blind Evaluations (`0 / 2` Pass)

Airgapped Docker evaluations (`--network=none`, `web_search = 0`, full Python/OpenCV/SciPy + `view_image`, 24-turn cap; full per-item table and trajectory notes in `authoring/blind_eval.md`):

- **`gpt-6.3-astra (xhigh)`**: **`reward = 0`**, valid schema & 1-to-1 bijection (`stop = stop`, `21 turns`, `784.4 s`, `257,275 tokens`, `6 run_python / 14 view_image`), **`ID = 5/12 (41.7%)`**, **`joint (<= 12.0°) = 3/12 (25.0%)`** (`cam_06` `6.69°`, `cam_08` `3.44°`, `cam_11` `1.61°`; plus `177.32°` forward/reverse flip on `cam_04` and `95.44°` T-junction arm swap on `cam_12`).
- **`gemini-4-neon (high)`**: **`reward = 0`**, `stop = max_turns` (`24 turns`, `856.3 s`, `891,067 tokens`, `14 run_python / 34 view_image`; visually solved `cam_03 -> radar_11 @ 318°` [`2.28°` error] and `cam_11 -> radar_09` via 3D object triangulation, but failed to scale automated BEV/IPM matching across the remaining 10 scenes before hitting the turn limit).
