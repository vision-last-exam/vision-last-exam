# Provenance & Validation Report: `trans-thermal-traffic-kinematics-001`

## Executive Summary

- **Pinned Docker Environment:** `python:3.11-slim`, `numpy==2.2.6`, `scipy==1.15.2`, `pillow==11.1.0`, `opencv-python-headless==4.13.0.92`, `ffmpeg`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`. All GT, validation, and ablation runs executed in this image.
- **Solvability Reason:** Aerial LWIR highway scenes combine oblique perspective drift, opposing traffic, gantry parallax, cool-roofed fast cars, and articulated semi-trailers; calibrated subpixel ego-motion compensation and rigid-body tracking recover exact counts and kinematics.
- **GT & Zero-Shared-Code Audit:** 12 disjoint 6.0 s (`150`-frame, `640x512`, `25 fps`) CC-BY-4.0 `DARTS-thermal` clips (`25.42 MiB`). Independent Strip-NCC/Kymograph/ZNCC (`solve.sh`) vs. Shi-Tomasi/KLT `17/19/21` + Hungarian (`per_vehicle_validation.py`) agree 1-to-1 on all `55/55` vehicles (`0.00 km/h` `45-55%` drift, `>=3.51 km/h` regime margin).
- **Frontier Eval (`Gemini Carbon (High)`, `--network=none`):** Single trial (`51.9 min`, `37` calls, `0` web searches, valid `answer.json`) scored **`reward = 0`** (`30/85` checks, `12/12` clips failed; `12/12` drone, `3/12` count, `0/12` Edie/fastest).

---

## 1. Source Dataset & Media Provenance

All twelve clips are strictly non-overlapping `150`-frame (`6.0 s`, `25.0 fps`, `640x512`) silent LWIR excerpts derived from the **DARTS Thermal Traffic Monitoring Dataset** (`marviiinnn123/DARTS-thermal` on Hugging Face, license **CC-BY-4.0**, Smart Urban Mobility Laboratory, University of South Florida; aerial LWIR recordings over Florida Interstates I-75 and I-275).

### Raw Source Recordings

| Source File | Resolution / FPS | Total Frames | SHA-256 |
|---|---:|---:|---|
| `cong2.mp4` | `640x512 @ 25 fps` | 1,626 | `58dc7fab0390f90c49ea609ed4aa9235c5782d224848a897bd3618c76195570d` |
| `cong3.mp4` | `640x512 @ 25 fps` | 1,701 | `9c8b5f9ba30afed0530eeef642f401a740cd500578293b59951f36097e41554b` |
| `free1.mp4` | `640x512 @ 25 fps` | 851 | `20aca16436e948092ef1cd955208d48fe0a0b8e08a681b2cdb1517c8d2016600` |
| `free2.mp4` | `640x512 @ 25 fps` | 1,026 | `e27cdf05a269b9977e51aa6fca66f9a8ec2722ab398963b5d050ee74b69006c5` |
| `inc1.mp4` | `640x512 @ 25 fps` | 826 | `8c9e1a1b80516c67f40d6caac551dbce865856a63e26770b013a1f8021308391` |

### Sanitized Task Clips (`environment/assets/clips/`, Total `25.42 MiB` < `30.0 MiB`)

Extracted with `ffmpeg -vf "select='between(n,f0,f1)',setpts=PTS-STARTPTS" -vsync 0 -frames:v 150 -c:v libx264 -crf {23|20} -preset slow -pix_fmt yuv420p -an -map_metadata -1 -fflags +bitexact -movflags +faststart` (`0` audio streams, `0` container metadata, `strict_zero_face`):

| Clip ID | Source & Frames | `roadway_roi_xyxy` | `m/px` | Size (MiB) | SHA-256 |
|---|---|---|---:|---:|---|
| `highway_01` | `cong2.mp4` `0..149` | `[20, 186, 560, 292]` | `0.04877` | 2.15 | `5f7de795c8c5642fc12376b864717807d4ebb71d5f886c8239677fa6e9e1d058` |
| `highway_02` | `free2.mp4` `570..719` | `[245, 136, 625, 440]` | `0.04304` | 1.01 | `9bca16321e3d243e2b55b005c1682d3771c4257890aebbc920b78b398c16ad44` |
| `highway_03` | `cong3.mp4` `930..1079` | `[20, 232, 620, 340]` | `0.05487` | 1.68 | `e7ca8c4ca96d2996ea270e9b45d0c11bea3bf7b963f54121ebc53ec39cf517e6` |
| `highway_04` | `inc1.mp4` `570..719` | `[20, 65, 530, 158]` | `0.07035` | 2.98 | `986b655102b11515c5de0f979d5c91b38100be1bcc57a41c5a87f6d27b8822d6` |
| `highway_05` | `free1.mp4` `390..539` | `[100, 100, 620, 400]` | `0.04877` | 0.94 | `16a04393d3b948de8be0017c8f40aeb890c159f004667e1c88201a577f2fea45` |
| `highway_06` | `cong3.mp4` `780..929` | `[20, 232, 460, 340]` | `0.05487` | 3.32 | `5815708db1b8a3661592b37bf73d1e113908f4e69ef79e181102e3a84631f6f2` |
| `highway_07` | `free2.mp4` `385..534` | `[20, 130, 620, 430]` | `0.04304` | 1.05 | `fe6c923f6c87abba12d993e76e93ba1e03bc0eaa1efda2dec772753279fbbefe` |
| `highway_08` | `cong3.mp4` `1260..1409` | `[20, 208, 415, 340]` | `0.05487` | 2.30 | `387f711d137c8cefe7cb3e83247e4a30d379b5747ed7ff07e319911a119c3a13` |
| `highway_09` | `inc1.mp4` `375..524` | `[20, 65, 550, 158]` | `0.07035` | 2.61 | `b715a1ec84753581707d795a3f1d28421ecfefc9e8585a3480e2a2a34d86dc92` |
| `highway_10` | `free2.mp4` `860..1009` | `[120, 152, 620, 440]` | `0.04304` | 1.40 | `b4aa7b2d29b4ddf9eb601ccdd9c4df5fb3366e36ecafeecdde2745f45ce642e9` |
| `highway_11` | `inc1.mp4` `0..149` | `[110, 65, 620, 158]` | `0.07035` | 3.07 | `93aae1a82a3b6cfe2411084d12a0868c9cab211662e34e3c8f057be132e25830` |
| `highway_12` | `inc1.mp4` `210..359` | `[85, 65, 615, 158]` | `0.07035` | 2.90 | `483c015d2db4a20d02d143c3fffb7cb549295aa07cc08bfb5a1dae0634d35b23` |

---

## 2. Zero-Shared-Code Dual Estimator Architecture & Cross-Validation

`solution/solve.sh` and `authoring/per_vehicle_validation.py` share **zero** ego-motion, detection, or tracking code:

- **Method 1 — Reference Solver (`solution/solve.sh`, ZERO KLT code):**
  1. Temporal-median FPN subtraction + horizontal-strip 2D NCC (`cv2.matchTemplate`, `TM_CCOEFF_NORMED`) with parabolic subpixel peak fitting + RANSAC linear perspective fit `dx_bg(y) = a*y + b`.
  2. Vertical-jitter-immune (`+/-1 px` minimum) multi-scale ground-stabilized symmetric difference gated with `|I - FPN|`.
  3. Duration-saturated padded 3D lane-strip kymograph `(t, x)` slant-stack matching pursuit + 3-frame velocity-coherent median silhouette + unclipped rigid-body ZNCC (`cv2.matchTemplate`) + Theil-Sen x-velocity and linear y-trajectory fit.
- **Method 2 — Independent Per-Vehicle Validator (`authoring/per_vehicle_validation.py`, ZERO Strip-NCC/Kymograph/ZNCC code):**
  1. Sparse Shi-Tomasi corners (`cv2.goodFeaturesToTrack`) + bidirectional pyramidal Lucas-Kanade optical flow (`cv2.calcOpticalFlowPyrLK`) outside `roadway_roi_xyxy` with RANSAC perspective fit.
  2. Multi-scale sparse KLT vehicle feature tracking across **all three window sizes `winSize = 17, 19, 21`** + physical-chassis clustering + Scipy Hungarian optimal bipartite assignment (`scipy.optimize.linear_sum_assignment`) + unclipped interior median KLT flow.
  3. Portable zero-remap execution: accepts `--assets-dir` / `--workspace` and automatically probes `environment/assets`, `/workspace`, and CWD.

### Full 12-Clip Reconciliation Table (Measured in Pinned `vle-pinned-cv413` Docker Image)

| Clip | `N` (`Ref == KLT 17/19/21`) | Dir / Regime | Drone GT / KLT (`|d|`) | Edie GT / KLT (`|d|`) | Fast GT / KLT (`|d|`) | Slow GT / KLT (`|d|`) | 1-to-1 Max `dx / dy` (px) | `45-55%` Drift |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `highway_01` | `3 == 3/3/3` | `L->R` / `moderate_flow` | `15.00 / 14.91 (0.09)` | `37.84 / 38.98 (1.14)` | `50.06 / 50.05 (0.01)` | `30.77 / 30.06 (0.71)` | `34.1 / 4.1` | `0.00` |
| `highway_02` | `5 == 5/5/5` | `L->R` / `free_flow` | `13.52 / 13.56 (0.04)` | `88.83 / 88.66 (0.17)` | `102.19 / 101.35 (0.84)` | `82.46 / 82.69 (0.23)` | `39.2* / 5.8` | `0.00` |
| `highway_03` | `2 == 2/2/2` | `L->R` / `queued_jam` | `-17.20 / -17.02 (0.18)` | `16.32 / 15.75 (0.57)` | `18.75 / 18.04 (0.71)` | `14.33 / 14.21 (0.12)` | `14.0 / 5.4` | `0.00` |
| `highway_04` | `4 == 4/4/4` | `R->L` / `free_flow` | `-16.22 / -16.25 (0.03)` | `121.61 / 120.36 (1.25)` | `135.75 / 134.31 (1.44)` | `112.11 / 110.97 (1.14)` | `12.1 / 8.7` | `0.00` |
| `highway_05` | `8 == 8/8/8` | `L->R` / `moderate_flow` | `15.02 / 15.17 (0.15)` | `74.39 / 74.43 (0.04)` | `106.56 / 105.88 (0.68)` | `62.36 / 62.29 (0.07)` | `44.6* / 7.3` | `0.00` |
| `highway_06` | `4 == 4/4/4` | `L->R` / `queued_jam` | `-16.96 / -16.97 (0.01)` | `11.69 / 11.42 (0.27)` | `12.69 / 13.03 (0.34)` | `10.88 / 10.36 (0.52)` | `4.9 / 2.2` | `0.00` |
| `highway_07` | `2 == 2/2/2` | `L->R` / `free_flow` | `13.46 / 13.56 (0.10)` | `84.01 / 84.25 (0.24)` | `87.15 / 87.41 (0.26)` | `81.15 / 81.33 (0.18)` | `6.8 / 7.3` | `0.00` |
| `highway_08` | `4 == 4/4/4` | `L->R` / `queued_jam` | `-17.30 / -17.29 (0.01)` | `13.17 / 13.18 (0.01)` | `13.57 / 13.58 (0.01)` | `12.61 / 12.54 (0.07)` | `12.2 / 4.5` | `0.00` |
| `highway_09` | `3 == 3/3/3` | `R->L` / `free_flow` | `-15.60 / -15.64 (0.04)` | `100.90 / 100.65 (0.25)` | `119.97 / 119.17 (0.80)` | `91.19 / 90.64 (0.55)` | `5.1 / 16.0` | `0.00` |
| `highway_10` | `6 == 6/6/6` | `L->R` / `moderate_flow` | `13.82 / 13.85 (0.03)` | `72.91 / 72.52 (0.39)` | `90.52 / 90.57 (0.05)` | `66.55 / 66.48 (0.07)` | `50.9* / 9.5` | `0.00` |
| `highway_11` | `9 == 9/9/9` | `R->L` / `free_flow` | `-15.13 / -15.48 (0.35)` | `96.01 / 94.93 (1.08)` | `108.03 / 105.71 (2.32)` | `89.47 / 89.55 (0.08)` | `24.9 / 9.8` | `0.00` |
| `highway_12` | `5 == 5/5/5` | `R->L` / `free_flow` | `-15.81 / -15.76 (0.05)` | `90.21 / 89.75 (0.46)` | `94.52 / 93.89 (0.63)` | `83.72 / 82.83 (0.89)` | `8.7 / 4.6` | `0.00` |

*\*Note:* Values marked `*` occur strictly on long articulated tractor-semi-trailers / trucks (`bw = 236..452 px`, `10..19.5 m`), where sparse KLT corners concentrate on the hot tractor cab while ZNCC centroids span the full cab+trailer silhouette (`<= 14%` of vehicle body length). All standard passenger cars reconcile within `2.5 - 34.1 px` horizontally and `0.6 - 16.0 px` vertically. Full per-frame coordinates for all 55 vehicles are archived in `authoring/per_vehicle_tracks.json`.

### Inspectable Per-Vehicle Audit: `highway_05` (Frame 63) & `highway_08` (Frame 60)

- **`highway_05` (`ROI=[100, 100, 620, 400]`, `8/8/8` tracks, `45-55%` drift `0.00 km/h`):**
  - Frame 63 bottom-lane vehicle (`V08`): strictly 1 track (`t=45..90`, `x=108.0->618.5`, `y_med=355.2`, `f63=(312.2, 352.2)`, `box=[253..369]`, `v_ref=65.01`, `v_klt19=65.09 km/h`, `dx=2.5 px`, `dy=3.8 px`).
  - Frame 63 middle-lane vehicle (`V04`): strictly 1 track (`t=29..70`, `f63=(526.6, 298.0)`, `box=[469..579]`, `v_ref=68.67`, `v_klt19=68.77 km/h`, `dx=4.2 px`, `dy=4.6 px`).
- **`highway_08` (`ROI=[20, 208, 415, 340]`, `4/4/4` tracks, `45-55%` drift `0.00 km/h`):**
  - Adjusting `y1: 212 -> 208` eliminates top-edge clipping of the upper Lane 3 vehicle while excluding Lane 2 (`y <= 198`); setting `x2 = 415` removes the previous `50.6%` deadband vehicle (`V4`), yielding zero `[45%, 55%]` boundary sensitivity and identical `4/4/4` counts across KLT `winSize=17/19/21`:
    - `V01`: `t=60..123`, `x=24.2->414.5`, `y=231.3`, `span=0.988/0.977`, `v_ref=13.57`, `v_klt19=13.58 km/h` (`dx=6.0`, `dy=4.2 px`) — entering at frame 60 (`f60_ref=(24.2,226.1)`, `f60_klt=(52.9,220.6)`).
    - `V02`: `t=2..67`, `x=24.5->413.9`, `y=233.5`, `span=0.986/0.886`, `v_ref=12.61`, `v_klt19=12.54 km/h` (`dx=8.0`, `dy=4.5 px`).
    - `V03`: `t=107..148`, `x=24.6->277.7`, `y=238.0`, `span=0.641/0.619`, `v_ref=12.87`, `v_klt19=12.90 km/h` (`dx=4.6`, `dy=0.6 px`).
    - `V04`: `t=32..95`, `x=22.4->410.8`, `y=258.7`, `span=0.983/0.972`, `v_ref=13.53`, `v_klt19=13.55 km/h` (`dx=12.2`, `dy=2.3 px`) — staggered beside `V01`/`V02` at frame 60 (`f60_ref=(195.1,256.6)`, `f60_klt=(285.6,244.5)`).

---

## 3. Completed Airgapped Frontier Model Evaluation (`Gemini Carbon (High)`)

### Objective Logged Metrics (`authoring/frontier_self_eval.json`, `authoring/frontier_self_eval_trace.json`)

- **Isolation:** Fresh subagent running exclusively inside an airgapped `--network=none` container built from the pinned `Dockerfile` (`python:3.11-slim`, `opencv-python-headless==4.13.0.92`, `numpy==2.2.6`, `scipy==1.15.2`, `pillow==11.1.0`) containing only `/workspace/clips/`, `/workspace/roadway_calibration.json`, and `/workspace/instruction.md`. `0` web searches, `0` hints, `0` exposure to `gt.json` / `solve.sh` / `authoring/`.
- **Completion:** Single-trial autonomous run (`08:51:07Z -> 09:43:00Z`, `3,113 s`, `37` tool calls: `24` `run_command`, `9` `read_file`, `4` `manage_task`) wrote schema-valid `/workspace/answer.json` (`3,521` bytes, `valid_format=true`).
- **Exact Verifier Outcome:** **`reward = 0`** (`30 / 85` checks passed, `continuous_score = 0.3529`, `0 / 12` clips passed, **`12 / 12` clips failed**):
  - `drone_speed_kmh`: **`12 / 12`** passed (`|err| = 0.022 .. 1.444 km/h <= 1.6 km/h`)
  - `traffic_direction`: **`10 / 12`** passed (flipped on `highway_03`, `highway_08`)
  - `vehicle_count`: **`3 / 12`** passed (`highway_03=2/2`, `highway_09=3/3`, `highway_12=5/5`; failed `9/12`: `h01:2/3`, `h02:0/5`, `h04:2/4`, `h05:11/8`, `h06:1/4`, `h07:6/2`, `h08:1/4`, `h10:8/6`, `h11:7/9`)
  - `slowest_vehicle_speed_kmh`: **`2 / 12`** passed (`highway_01`, `highway_03`)
  - `regime`: **`3 / 12`** passed (`highway_01`, `highway_05`, `highway_10`)
  - `traffic_ground_speed_kmh`: **`0 / 12`** passed (`|err| = 7.76 .. 181.45 km/h`)
  - `fastest_vehicle_speed_kmh`: **`0 / 12`** passed (`|err| = 3.41 .. 181.05 km/h`)
  - `fastest_clip`: failed (`false`).

### Hypothesized Root Causes of Frontier Failure (Not Directly Proven Beyond Logged Predictions)

1. **Multi-vehicle segmentation and counting under LWIR contrast heterogeneity:** While the model solved perspective-compensated drone ego-motion cleanly on all `12/12` clips, its 1D kymograph/blob tracker over-split hot multi-feature vehicles and semi-trailers (`h05: 11 vs 8`, `h07: 6 vs 2`, `h10: 8 vs 6`) while missing low-contrast cool-roofed or slow queued vehicles (`h02: 0 vs 5`, `h06: 1 vs 4`, `h08: 1 vs 4`, `h11: 7 vs 9`).
2. **Spurious ridge / wrong-direction locks in dense queued traffic:** On slow congested clips (`h03`, `h08`), cross-car slant lines in the kymograph produced opposite-direction high-speed phantom tracks (`181 km/h` error on `h08`), collapsing both Edie space-mean speed and `fastest_clip`.

---

## 4. Verification & Gate Summary

- `authoring/per_vehicle_validation.py` (in pinned Docker): **PASS** (`12/12` clips, `55/55` vehicles 1-to-1 reconciled, `17/19/21` 100% invariant, `0.00 km/h` `45-55%` drift, min regime clearance `3.51 km/h`).
- `authoring/ablation_baselines.py` (in pinned Docker): **PASS** (exact `+-Decimal` inclusive/exclusive boundaries `1.6/2.4/3.0/3.0`, exact integer `vehicle_count`, `1e1000000` exponent overflow, bulk/no-ego shortcuts, frontier replay `reward = 0`).
- `scripts/validate_tasks.py --pr-base upstream/main`: **PASS** (`0 errors, 0 warnings`).
- `scripts/audit_prompt_examples.py`: **PASS** (`0 matching examples, 0 periodic series`).
- `scripts/check_verifier_robustness.py --strict-nan --strict-duplicate-keys --strict-extreme-values` (in pinned Docker): **PASS (`11/11`)**.
- `vle_redteam_torture_test.py`: **PASS (`32/32`, `0 defects`, including `1e1000000`, `NaN/Inf`, duplicate/whitespace keys, oversized ints, surrogates, PII scan)**.
- Native Harbor `0.31.0`: **`--agent oracle` = `1.000`** (`0` exceptions), **`--agent nop` = `0.000`** (`0` exceptions).
