# Solvability & Anti-Shortcut Evidence — `ind-humanoid-handeye-001`

## 1. Objective Cross-Episode Separation (Held-Out Native 7-DOF Joint Telemetry)

All 16 episodes (`[36, 37, 38, 41, 42, 43, 47, 48, 49, 50, 51, 62, 65, 69, 70, 71]`) come from `unitreerobotics/G1_WBT_SMPL_Inspire_Walk_To_Table_Put_Cups_And_Rack_Plates_In_Dishwasher_v0` (HF commit `8d9600ffcecdb5216ecaec00569f9c42646d581b`, `Apache-2.0`). Each clip is aligned to the plate-grasp onset (`[t_grasp - 0.5s, t_grasp + 3.5s]`, `4.0 s`, `40` frames @ `10 fps`) with identical workspace, identical pink plate, and identical right-wrist camera mount.

- Minimum pairwise 7-DOF right-arm joint trajectory RMS separation across all $\binom{16}{2} = 120$ pairs: **`0.113 rad (6.5°)`** (between episodes `41` and `49`), median pairwise separation **`0.253 rad (14.5°)`**.
- Every true `(head_XX, wrist_YY)` pair shares exact frame-synchronized physical kinematics observable in both views: lift-off delay from the sink (`t ≈ 0.5–1.5 s`), elbow rise & wrist roll angle (manifesting as exact kitchen-horizon rotation in the wrist view), lateral transport velocity profile across the countertop (`t ≈ 1.5–3.0 s`), and rack-slot insertion alignment (`t ≈ 3.0–4.0 s`).
- Two independent blind airgapped code-enabled Gemini evaluations (both `reward = 0`) confirm both genuine visual decodability (far above random chance `1 / 16! = 4.78 × 10^-14`) and strong 16-way kinematic difficulty:
  - **Final committed clips (`ep 71` spotless zero-face set, archived verbatim in `authoring/blind_eval/answer.json` and `authoring/blind_eval/report.json`):** **`7 / 16` (`43.75%`, `reward = 0`)**.
  - **Earlier v2 clip revision (prior to replacing distant-face `ep 64` with `ep 71`):** **`12 / 16` (`75.0%`, `reward = 0`)**.

## 2. Wide-Parameter Classical CV Anti-Shortcut Sweep (`authoring/cv_sweep.py`)

To satisfy `TASK_DESIGN.md §2.1 #5`, we evaluated **36 classical CV configurations** spanning 4 distinct families with Hungarian 1-to-1 assignment (`authoring/cv_sweep_results.json`):
- **Farneback dense optical flow speed curves** (full & center ROI × mean/p90 magnitude × Pearson/L2/cosine): 12 configs, best **`6 / 16`** (`reward = 0`).
- **Temporal frame-difference motion energy** (3 thresholds × Pearson/L1/L2): 9 configs, best **`3 / 16`** (`reward = 0`).
- **Pink-plate HSV segmentation trajectory** (3 saturation cutoffs × Pearson/L2/derivative correlation): 9 configs, best **`3 / 16`** (`reward = 0`).
- **SIFT & ORB cross-view keypoint matching** (3 Lowe ratios across 3 synchronized timestamps): 6 configs, best **`3 / 16`** (`reward = 0`).
- **Summary:** **`0 / 36` classical CV configurations pass** (`best = 6 / 16`, `reward = 0`).
