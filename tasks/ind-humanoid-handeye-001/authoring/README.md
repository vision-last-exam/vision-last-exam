# Authoring Notes: `ind-humanoid-handeye-001`

## Ground Truth Provenance
- **Source Dataset:** [`unitreerobotics/G1_WBT_SMPL_Inspire_Walk_To_Table_Put_Cups_And_Rack_Plates_In_Dishwasher_v0`](https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Inspire_Walk_To_Table_Put_Cups_And_Rack_Plates_In_Dishwasher_v0) (Hugging Face commit `8d9600ffcecdb5216ecaec00569f9c42646d581b`, license `Apache-2.0`).
- **Objective Ground Truth:** Every episode is a real-world teleoperated Unitree G1 humanoid robot execution recorded with hardware-synchronized cameras (`observation.images.head_stereo_left` and `observation.images.wrist_right`, 30 Hz native) and joint/finger telemetry (`observation.state.robot_q_current`, `observation.state.hand_state`). The ground-truth bijection is the native hardware episode pairing between simultaneously recorded camera streams.
- **Episode Selection & Alignment (Zero Reverse-Filtering):** Selected 16 single-lift episodes (`[36, 37, 38, 41, 42, 43, 47, 48, 49, 50, 51, 62, 65, 69, 70, 71]`) from a single identical wrist-camera mount configuration passing strict dual-camera full-clip zero-face visual inspection. To eliminate coarse arrival-time and post-release shortcuts, every clip is aligned to the plate-grasp onset (`[t_grasp - 0.5s, t_grasp + 3.5s]`, exact `4.0 s` = `40` frames at `10 fps`, `480×360`, silent H.264, `-map_metadata -1`) and independently shuffled with `random.Random(2026122902)` (recorded in `provenance.json`).

## Solvability Reason
Because all 16 clips are aligned to the plate-grasp onset (`t ≈ 0.5 s`) in the identical workspace with the identical pink plate and wrist-camera mount, coarse phase, appearance, and mount-angle shortcuts are eliminated. Across `t = 0.0–4.0 s`, the head camera observes the continuous 3D right-arm kinematics (lift-off timing, elbow elevation, wrist roll/pitch tilt, transfer velocity profile, and entry trajectory into the dishwasher rack), while the wrist camera simultaneously observes the matching ego-view horizon roll, finger-to-rim grip geometry, sink departure angle, countertop traversal timing, and dishwasher rack entry alignment. Independent verification against the held-out native 7-DOF right-arm joint telemetry confirms all 16 trajectories are well separated (minimum pairwise 7-DOF RMS joint difference `0.113 rad / 6.5°` between episodes 41 and 49, median `0.253 rad / 14.5°`), ensuring a unique 1-to-1 bijection across all 16 pairs.

## Anti-Shortcut & Classical CV Baselines (`cv_baselines.py` & `cv_sweep.py`)
Random guessing has pass probability $1 / 16! \approx 4.78 \times 10^{-14} \ll 5\%$, and no sidecar metadata files are shipped in `/workspace/`. Four generic untuned classical CV baselines (`cv_baselines.py`) and a **36-configuration wide-parameter sweep (`cv_sweep.py`, full results in `cv_sweep_results.json`)** using Hungarian assignment all fail (`0 / 36` pass, `reward = 0`):
- HSV Color Histogram cosine similarity: `2 / 16` (`reward = 0`, diag `0.500` vs off-diag `0.502`)
- Pink-plate HSV mask area temporal cross-correlation (9 configs): best `3 / 16` (`reward = 0`)
- Frame-difference motion energy temporal cross-correlation (9 configs): best `3 / 16` (`reward = 0`)
- SIFT / ORB cross-view keypoint matching (6 configs): best `3 / 16` (`reward = 0`)
- Farneback dense optical-flow speed curves (12 configs: full/center ROI × mean/p90 × Pearson/L2/cos): best `6 / 16` (`reward = 0`)

Detailed 7-DOF trajectory separation and solvability evidence are documented in `authoring/evidence.md`.

## Frontier Model Self-Evaluation (`authoring/blind_eval/`)
- **Archived Outputs (exact final 16-episode assets):** `authoring/blind_eval/answer.json` and `authoring/blind_eval/report.json`.
- **Model & Protocol:** Gemini (multimodal + coding agent, fresh isolated context, `web_search = 0`, strictly airgapped sandbox containing only `instruction.md`, `head/head_01..16.mp4`, and `wrist/wrist_01..16.mp4`, Python/OpenCV/SciPy/ffmpeg + image inspection enabled).
- **Two Independent Blind Trials (both `reward = 0`):**
  1. **Final committed assets (`ep 71` spotless zero-face set, archived in `authoring/blind_eval/`):** **`reward = 0`** (`7 / 16` matched, `continuous_score = 0.4375`, `valid_format = true`, ~30 min). Even after cleanly partitioning the 16 clips into 6 vs. 10 room-background subsets and combining Lucas-Kanade/Farneback ego-motion velocity correlation, ring-brightness curves, and 40-frame side-by-side audits, the model suffered pervasive fine-grained cross-pair swaps across temporally aligned identical-plate lifts.
  2. **Earlier v2 trial (prior to replacing distant-face `ep 64` with `ep 71`):** **`reward = 0`** (`12 / 16` matched, `continuous_score = 0.75`, ~52 min custom homography + contrast-normalized optical speed + frame zooms). Together, the two runs confirm both strong decodable visual solvability (well above random chance `1/16!`) and a genuine high-capacity 3D hand-eye bottleneck (`0/2` frontier passes).
