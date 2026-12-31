# Authoring & Provenance Notes: `phys-mirror-chamber-001` (v2)

## 1. Task Positioning & Distinction from Existing VLE Tasks

- **Domain:** `D01 Physical Sciences`
- **Capability:** `II. Hyper-Capacity` (coupled 8-body continuous identity tracking across continuously articulating, non-Abelian convex curved-mirror multi-bounce optical chambers)
- **Modality:** `silent_video` (`960x540`, `24 fps`, `15.0 s`, `0` audio streams, `strict_zero_face`)
- **Originality vs. `v0.1` and `v0.2`:**
  - Distinct from `game-polyhedra-tumble-001` (direct 0-bounce 3D `SO(3)` rigid-body tumbling without mirrors), `phys-silk-circle-001` (direct 0-bounce cloth deformation), and `phys-wall-occupancy-001` (diffuse NLOS wall radiometry).
  - Introduces **four non-orthogonal convex circular-cylinder mirrors** (`M_L`, `M_BL`, `M_BR`, `M_R`) that **continuously articulate on motorized `z = 0` floor hinges** (`±3.2°–4.3°` non-periodic C2 tilt waves), paired with an opaque flush L-shaped hood (`0%` direct view once closed) and a **neutral warm-grey speckled terrazzo floor** whose stone chips bracket the reflectance of eight identical matte warm-stone ceramic pucks.
  - **v1 -> v2 Hardening Provenance:** During internal pre-submission stress testing, an earlier static planar-mirror 6-puck prototype (`v1`) was solved blind by a frontier coding VLM (`Gemini Carbon High`) via static temporal-median subtraction (`bg50`), planar Householder reflection bundle adjustment, and a single static `960x540` pixel-to-floor lookup table (`LUT`). `v2` systematically eliminates every one of those static shortcuts while remaining 100% strictly solvable from video pixels alone: (i) replacing all four flat mirrors with convex circular cylinders breaks planar virtual-camera BA, (ii) continuous per-frame mirror articulation destroys both static `bg50` subtraction and any static pixel-to-floor LUT, (iii) matching speckled terrazzo + matte ceramic pucks defeats brightness/chroma foreground segmentation and forces dynamic optical floor-texture cancellation, and (iv) scaling to 8 tightly braided pucks with rear 2nd/3rd-order-only rest zones forces continuous multi-bounce curved raytracing.

## 2. Solvability Reason (Closed Physical & Geometric Derivation Chain)

1. **Decisive Information Sources:**
   - **Open calibration (`t = 0.00–1.40 s`):** All four curved mirrors are stationary at their base tilts. Twenty-four permanent `2x2` black-and-white bowtie crosshairs on `z = 0` and four graduated brass vertical posts (`z = 4, 8, 12 cm`) are directly visible, while all four convex cylindrical mirrors simultaneously reflect 10–16 floor bowties in 1st-order curved reflection. The speckled terrazzo floor texture `T_floor(x, y)` and all eight stationary pucks (temporarily marked with cobalt underlined numerals `1..8`) are directly observable.
   - **Closed articulated motion & final rest (`t = 2.25–15.00 s`):** Once the L-hood settles (`y = 2.5 cm` shutter, `z = 18.2 cm` top deck), eight permanent `2x2` bowtie crosshairs on top of the stationary hood roof (`z = 18.2 cm`) plus unobstructed perimeter floor bowties remain continuously reflected inside all four moving curved mirrors (`4–14` bowties per mirror on every frame), uniquely determining every mirror's instantaneous hinge tilt angle `tilt_m(t)`. Meanwhile, all eight identical blank pucks maintain `100%` observability (`leaks = 0`, `zero_obs = 0` across all closed frames) through overlapping 1st-, 2nd-, and 3rd-order curved reflections, with pucks `"4"` and `"8"` finishing strictly in 2nd/3rd-order-only pockets (`[2, 3]`).
2. **Pure Video-Only Extraction & Derivation Chain (`solution/solve.py`, zero hidden parameters):**
   - **Stage 1 (Camera Calibration):** Negative-Hessian-determinant bowtie saddle detection (immune to speckled terrazzo clutter) + non-degenerate Zhang equal-scale homography initialization + foreground brass post top-cap detection (`15` floor + `2` post points) -> `f = 764.29 px`, `C = (+0.01, -57.69, +31.93) cm`, `floor RMSE = 0.200 px`.
   - **Stage 2 (Blind Curved-Cylinder Mirror Discovery):** Wide-gate physical-chamber Hough voting + exact 1D vectorized Fermat cylindrical reflection Levenberg-Marquardt refinement blindly recovers all four convex cylinder axes, offsets, base tilts, and radii of curvature directly from Frame 0 reflected bowties (`M_L: R = 81.80 vs 82.0 cm, 0.443 px`; `M_BL: R = 96.40 vs 96.0 cm, 0.215 px`; `M_BR: R = 89.53 vs 88.0 cm, 0.324 px`; `M_R: R = 76.05 vs 76.0 cm, 0.273 px`).
   - **Stage 3 (Initial IDs & Floor Texture Rectification):** Cobalt chrominance (`B - R`) detection + perspective-rectified template matching identifies all `8/8` initial pucks (`1..8`), samples the neutral ceramic top color `C_puck`, and rectifies `T_floor(x, y)` onto a 10 px/cm metric grid.
   - **Stage 4a (Per-Frame Articulating Mirror Pose Tracking):** Tracks each mirror's 1-DOF rigid floor-hinge tilt across the closed motion window from moving reflected hood-roof & perimeter bowties + Savitzky-Golay smoothing (max tilt error across all 306 closed frames: `0.070°–0.386°`).
   - **Stage 4b (Per-Frame Vectorized Curved Raytracing, Terrazzo Cancellation & Coupled 8-Puck Tracking):** Calibrates closed-hood per-depth reflectance gains across settled frames, raytraces upper-frame pixels through the instantaneous curved cylinders up to depth 3 on every frame, cancels the moving reflected terrazzo background against `T_floor`, convolves with an exact `r = 1.35 cm` circular matched filter, and tracks all 8 tightly braided pucks with physical non-overlap exclusion (`>= 3.05 cm`).
3. **Uniqueness & Tolerance Justification:** All eight pucks maintain physical center-to-center separation `>= 3.75 cm` (`> 1.25x` puck diameter `3.00 cm`) and continuous C2 motion, guaranteeing a unique identity assignment in unfolded 3D curved-optics floor space. The pure video-only reference solver (`solution/solve.py`) recovers all 8 final resting coordinates with per-puck Euclidean errors `0.035–0.412 cm` (mean `0.145 cm`, max `0.412 cm`) — `3.6x` inside the `1.5 cm` binary grading tolerance.

## 3. Reproducibility & Objective Ground Truth

- **Physically-Based Rendering Engine:** Rendered with EPFL's `Mitsuba 3` (`llvm_ad_rgb` path tracer, `max_depth = 8`, 64-segment smooth-normal curved cylindrical mirrors updating both `.positions` and `.normals` in-place per articulated frame, silvered-glass reflectance `[0.87, 0.93, 0.90]`, procedural neutral speckled terrazzo floor, machined anodized aluminum bezels and L-hood, recessed interior hood LED diffuser, and overhead studio area lights).
- **Full Reproducibility:** Run `python3 authoring/generate_task.py --full` (or chunked via `--frames-dir`, `--start-frame`, `--end-frame`, `--no-encode`) to deterministically regenerate `environment/assets/mirror_chamber.mp4` (`11.00 MiB`, silent H.264 `yuv420p`, metadata stripped) and `tests/gt.json`.
- **Objective Ground Truth:** `tests/gt.json` stores the exact simulated physical final puck center coordinates `(x_cm, y_cm)` on `z = 0` at `t = 14.00–15.00 s` for pucks `"1"` through `"8"`.

## 4. Anti-Shortcut Verification & Local CI Gates

- **Anti-shortcut & ablation suite** (`python3 authoring/test_shortcuts.py`, saved in `authoring/ablation_results.json`):
  - `blind_arena_center`: `0/8` matched (max err `15.728 cm`, `reward = 0`)
  - `blind_initial_positions`: `0/8` matched (max err `29.585 cm`, `reward = 0`)
  - `classical_bg50_2d_hungarian` (temporal median `bg50` + 2D screen Hungarian): `0/8` matched (max err `29.585 cm`, `reward = 0`)
  - `planar_mirror_assumption` (fitting flat planar mirrors `kappa = 0` + static LUT): `0/8` matched (max err `29.940 cm`, `reward = 0`)
  - `static_curved_mirror_assumption` (exact calibrated curved mirrors frozen at `tilt0` + static LUT): `1/8` matched (max err `22.933 cm`, `reward = 0`)
  - `dynamic_curved_depth1_only` (exact dynamic articulating curved mirrors + terrazzo cancellation, 1st-order reflections only): `0/8` matched (max err `26.948 cm`, `reward = 0`)
  - `full_video_only_dynamic_curved_multi_order` (pure video-only dynamic curved mirrors, depths `1+2+3`): `8/8` matched (max err `0.413 cm`, `reward = 1`)
- **Random-guess probability:** Area of a `1.5 cm` acceptance disk over the `33 cm x 23 cm` arena is `~0.93%` per puck; across 8 pucks jointly, random-guess pass probability is `< 1e-16` (`<< 5%`).
- **Local CI gates verified:**
  - `python3 scripts/validate_tasks.py tasks/phys-mirror-chamber-001` -> PASSED (`0` warnings)
  - `python3 scripts/prescreen_media.py tasks/phys-mirror-chamber-001` -> PASSED (`0` prompt leaks, `0` audio streams, `11.00 MiB`, `motion=10.16/255`)
  - `python3 scripts/check_verifier_robustness.py` -> ALL `10/10` adversarial probes PASSED
  - `harbor run -p tasks/phys-mirror-chamber-001 --agent oracle` -> `Mean: 1.000` (`0` exceptions)
  - `harbor run -p tasks/phys-mirror-chamber-001 --agent nop` -> `Mean: 0.000` (`0` exceptions)
- **Frontier model self-evaluation:** Airgapped code-enabled blind test (`mirror_chamber.mp4` + `instruction.md` only, Python/NumPy/SciPy/OpenCV available, `web_search = 0`, no repo access) on **Gemini Carbon (High)**: solved `8/8` (`reward = 1`, `max_error = 0.5887 cm`, per-puck errors `0.216–0.589 cm`), requiring ~55 consecutive tool turns (~30+ custom Python scripts: sheared-bowtie subpixel detector, 90-landmark curved-cylinder BA, 360-frame hinge-tilt tracking, multi-bounce inverse-rendered terrazzo background reconstruction, and bidirectional collision-aware Kalman-Hungarian bijection verification). *(Public frontier model run, e.g. Astra 6.3 High / Claude Opus / Gemini 3.1 Pro, may be appended before marking Ready.)*
