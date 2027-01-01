# Authoring & Verification Notes — `trans-mars-opposed-views-001`

## 1. Response to Reviewer Feedback (`M20_traverse.json` Audit & Expansion to 18 Pairs)

Following `@YihDu`'s review on PR #588:
1. **Direct `M20_traverse.json` verification of every drive segment**:
   - Replaced all previously detoured, reversed, or weak-overlap v1 segments (`51_1348→51_1590`, `4_136→4_218`, `52_2750→52_2824`, and `86_700→87_0`).
   - All **18** segments in the current revision are direct `fromRMC → toRMC` forward traverses verified on NASA/JPL's official `M20_traverse.json`:
     - Traverse path length: `3.16–17.87 m` (endpoint chord `3.13–16.92 m`).
     - Straightness ratio (`traverse_path_m / end_dist_m`): **`1.000–1.273`** (median **`1.032`**).
     - Reverse backing (`max_backstep_m`): **`0.00–0.29 m`** across all 18 segments (zero backing maneuvers; all well under one rover wheel diameter `0.525 m`).
     - Camera FOV alignment: `|bearing| <= 44°` in both Front and Rear Left Hazcam frames (well inside Perseverance's `±60°` horizontal Hazcam FOV).
     - Pairwise geographic separation: **`>= 28.3 m`** across all 18 segments; zero robotic arm occlusion.
2. **Annotated visual evidence**:
   - Side-by-side Front/Rear comparison sheets with numbered `L1–L3` landmark/zone markers and top-down `M20_traverse.json` path plots are committed in `authoring/landmark_evidence/annotated_pairs_{01_06,07_12,13_18}.jpg` and tabulated in `authoring/evidence.md`.
3. **Eliminating macro terrain-bucketing shortcuts (12 → 18 pairs)**:
   - On an intermediate 12-pair straight-drive revision (v2), a strict blind airgapped frontier VLM self-evaluation scored `12/12` (`reward = 1`) by partitioning the 12 geologically distinct sites into tiny 1×1 and 2×2 buckets using macro terrain archetypes and solar glare before running local BEV matching.
   - To eliminate that shortcut while keeping every segment straight and visually verifiable on `M20_traverse.json`, we expanded the task to **18** straight-drive opposed-view pairs spanning repeated look-alike Jezero Crater terrain archetypes (smooth sand slopes, fractured rock slabs, dusty track domes, and rocky regolith corridors; random baseline `1 / 18! = 1.56 × 10^-16`).

## 2. Anti-Shortcut Classical CV Sweep (`authoring/cv_sweep.py`)

- **36 wide-parameter classical CV configurations tested** (BGR/HSV/LAB 32-bin histograms × 3 crops × cosine/chi2; SIFT & ORB with direct/hflip/rot180 × Lowe ratios `0.75/0.85`; gray & Sobel template NCC × direct/hflip/rot180, all decoded via Hungarian linear sum assignment).
- **Result**: **`0 / 36` passed (`reward = 0`)**; best classical config achieved **`6 / 18`** (`hist_HSV:mid_ground_cosine`). Full per-config log archived in `authoring/cv_sweep_results.json`.

## 3. Strict Blind Airgapped Frontier Model Self-Evaluation (`authoring/blind_eval/`)

- **Setup**: Isolated workspace containing only `instruction.md`, `front/front_01..18.jpg`, and `rear/rear_01..18.jpg` (zero access to repository, ground truth, provenance, or web search; Python + OpenCV/SciPy/PIL enabled).
- **Solver approach**: Independent frontier Gemini evaluator calibrated a fisheye-to-BEV inverse perspective transform (`f=345 px`, `pitch_front=29°`, `pitch_rear=45°`, 180°-rotated rear BEV), ran masked FFT-NCC yaw/offset sweeps with 50/50 BEV blends, and visually inspected all 36 native `800×600` frames and `ROT180` views.
- **Outcome**: **`10 / 18` matched (`55.56%`, strict `reward = 0`)** — demonstrating strong genuine visual solvability on straight-drive landmarks while failing strict 18-to-18 exact bijection across confusable Jezero Crater look-alike corridors. Archived verbatim in `authoring/blind_eval/answer.json` and `authoring/blind_eval/report.json`.

## 4. Automated Validation Checklist

- `scripts/validate_tasks.py tasks/trans-mars-opposed-views-001`: **PASSED (`0 warnings`)**.
- `scripts/prescreen_media.py tasks/trans-mars-opposed-views-001`: **OK** (`36 images, 2.53 MiB`, 0 videos, 0 audio, 0 prompt leaks, EXIF-stripped).
- `scripts/check_verifier_robustness.py`: **10 / 10 probes PASS**.
- Docker `nop` agent: **`reward = 0`**; Docker `oracle` (`solution/solve.sh`): **`reward = 1` (`18/18`)**.
