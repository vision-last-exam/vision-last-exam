# Airgapped Frontier Blind Evaluation Failure Analysis: `ind-bimanual-wrist-exo-sync-001`

## 1. Observed Run Behavior (Objective Telemetry)

- **Model & Harness:** `Gemini Neon (High)` (`gemini-4-neon-high`), zero-history airgapped multimodal coding agent (`--network=none`, `web_search_calls = 0`, `CUDA_VISIBLE_DEVICES=""`) executing Python/OpenCV/SciPy scripts inside `vle-pinned-cv413:latest` (`python:3.11-slim`, `numpy==2.2.6`, `scipy==1.15.2`, `pillow==11.1.0`, `opencv-python-headless==4.13.0.92`) and visually inspecting rendered frame grids via `read_file`.
- **Execution Effort:** Completed cleanly in **`2539 s` (`42.3 min`)** across **`72` model turns** and **`169` tool calls** (`77` `read_file`, `46` `run_command`, `42` `write_file`, `0` `search_web`, `0` outside-bundle accesses), writing a schema-valid `/workspace/answer.json`.
- **Graded Outcome (`tests/test.sh`):**
  - **Binary Reward:** **`0`** (decisive failure; `9/12` clips failed)
  - **`wrist_to_exo` Exact Bijection Accuracy:** **`3/12` (`25.0%`)** (`wrist_06 -> exo_M`, `wrist_10 -> exo_C`, `wrist_11 -> exo_O`)
  - **`exo_offset_sec` Within `±0.28 s`:** **`4/12` (`33.3%`)** (`wrist_02`, `wrist_06`, `wrist_10`, `wrist_11`)
  - **Joint Exact-Item Pass Rate:** **`3/12` (`25.0%`)**
  - **Distractor Confusion:** Assigned unmatched distractors `exo_H, exo_I` (`wrist_01 -> exo_I`, `wrist_12 -> exo_H`) while omitting true matched episodes `exo_G, exo_N`.

### Per-Item Prediction vs. Ground Truth

| Wrist Snippet | Pred Exo | GT Exo | Link OK | Pred Offset (s) | GT Offset (s) | `|Err|` (s) | Joint |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `wrist_01` | `exo_I` | `exo_G` | NO | `3.28` | `1.92` | `1.36` | **FAIL** |
| `wrist_02` | `exo_L` | `exo_F` | NO | `0.64` | `0.84` | `0.20` | **FAIL** |
| `wrist_03` | `exo_P` | `exo_E` | NO | `1.40` | `0.28` | `1.12` | **FAIL** |
| `wrist_04` | `exo_A` | `exo_P` | NO | `0.36` | `1.36` | `1.00` | **FAIL** |
| `wrist_05` | `exo_E` | `exo_N` | NO | `3.72` | `4.64` | `0.92` | **FAIL** |
| `wrist_06` | `exo_M` | `exo_M` | YES | `5.36` | `5.20` | `0.16` | **PASS** |
| `wrist_07` | `exo_B` | `exo_A` | NO | `5.28` | `6.28` | `1.00` | **FAIL** |
| `wrist_08` | `exo_D` | `exo_B` | NO | `3.20` | `2.48` | `0.72` | **FAIL** |
| `wrist_09` | `exo_F` | `exo_L` | NO | `3.32` | `3.00` | `0.32` | **FAIL** |
| `wrist_10` | `exo_C` | `exo_C` | YES | `3.92` | `4.12` | `0.20` | **PASS** |
| `wrist_11` | `exo_O` | `exo_O` | YES | `6.00` | `5.76` | `0.24` | **PASS** |
| `wrist_12` | `exo_H` | `exo_D` | NO | `2.64` | `3.56` | `0.92` | **FAIL** |

## 2. Hypothesized Visual & Physical Bottleneck

1. **Cross-Episode Workcell Homogeneity Defeats Macro Kinematics:** All 16 overhead and 12 wrist clips capture the exact same bimanual ALOHA cell executing the exact same single AA-battery insertion task (`tasks=1`) with identical matte-black table, white parallel jaws, and battery tray. As the blind agent itself logged, 1D macro kinematic correlation (approach, insertion, 90-degree lift, press-down) reached `r = 0.85–0.98` across *different* episodes, producing near-ties that swapped 9 of 12 episodes.
2. **Severe ~90° Out-of-Plane 6-DoF Perspective Foreshortening:** Because each `1.80 s` wrist snippet translates and pitches continuously in 3D SE(3) close to the workpiece, attempting to invert fine workpiece rail-overhang / latch-tab parallax and partner-arm entry geometry from 2D crops produced systematic mis-associations (`wrist_01 -> exo_I` err `1.36 s`, `wrist_03 -> exo_P` err `1.12 s`, `wrist_04 -> exo_A` err `1.00 s`, `wrist_07 -> exo_B` err `1.00 s`) despite 77 visual frame inspections and 42 custom Python/OpenCV scripts.
3. **Decisive Failure Margin (Not a Boundary Scrape):** On the 9 failed clips, episode identity failed completely (`0/9` links) and temporal offset errors ranged from `0.20 s` to `1.36 s` (`mean = 0.85 s`, `> 3.0x` the `±0.28 s` pass tolerance), leaving wide headroom against stronger frontier models.
