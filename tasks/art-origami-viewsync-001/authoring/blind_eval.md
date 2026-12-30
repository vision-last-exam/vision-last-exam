# Airgapped Blind Evaluation Report — `art-origami-viewsync-001`

## Evaluation Protocol

- **Bundle:** Airgapped Docker workspace (`--network=none`) containing only `/workspace/heads/head_A.mp4`..`head_F.mp4`, `/workspace/wrists/wrist_01.mp4`..`wrist_12.mp4`, `/workspace/manifest.json`, and `instruction.md` (zero `tests/`, zero `solution/`, zero `authoring/`, zero provenance metadata).
- **Network / Search:** Strictly disabled (`--network=none`, `web_search = 0`).
- **Tools:** Local Python execution (`run_python` inside container with `opencv`, `numpy`, `scipy`, `ffmpeg`) and image inspection (`view_image`).
- **Scoring:** Pure-stdlib `tests/evaluate.py` under `python3 -I` (binary `1` iff all 12 wrist snippets form a strict 1-to-1 bijection onto the 12 `(head_A..head_F, left/right)` slots with exact `head_id`, exact `wrist`, and `|start_frame - gt_start_frame| <= 10` frames inclusive).

## Flagship Multimodal Agent Results (Final Hardened v3 — 6 Disjoint Sessions, 1.5 s Wrist Snippets)

| Model | Effort | Reward | Valid Bijection | `wrist` (L/R) | `head_id` | Full 3-Field Joint Match | `max_abs_err` (matched) | Turns | Wall Time | Total Tokens | `run_python` / `view_image` | Stop Reason |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `gpt-6.3-astra` | `xhigh` | **0** | `true` | 12 / 12 | 6 / 12 | **4 / 12** (33.3%) | 1 frame (`0, 0, 1, 1`) | 21 | 461.6 s | 304,629 | 4 / 16 | `stop` |
| `gemini-4-neon` | `high` | **0** | `false` (no file) | 0 / 12 | 0 / 12 | **0 / 12** (0.0%) | — | 24 | 698.6 s | 768,204 | 11 / 53 | `max_turns` |

- **Frontier Pass Rate:** **0 / 2 (`0%`)**.
- **Solvability & Calibration Signal:** `gpt-6.3-astra (xhigh)` wrote custom Python frame-montage extraction scripts and inspected 16 rendered contact sheets, producing a 100% schema-valid bijection (`wrist_correct = 12/12`) and locking **4 / 12** clips (`wrist_01`, `wrist_03`, `wrist_06`, `wrist_08`) to `abs_frame_err <= 1` frame (`0, 0, 1, 1`) — independently confirming sub-frame hardware TimeSync accuracy and clear human-perceptible solvability — while failing **8 / 12** clips (`wrist_09` err `55` frames, `wrist_12` err `40` frames, and 6 wrong overhead sessions). `gemini-4-neon (high)` ran 11 Python analysis scripts and inspected 53 contact-sheet images across 24 turns before exhausting its turn budget (`max_turns`) without resolving the cross-view 3D geometric bijection.
- **Adversarial Red-Teaming History (v1 → v2 → v3 Hardening):**
  - *v1 → v2:* Eliminated reused source episodes and bimodal early/late `start_frame` priors by selecting 6 strictly disjoint consecutive sessions (`09-51-37` through `09-55-17`, captured within 4 minutes on single rig `5b36bf78449afe26`, identical square cream paper) with staggered session offsets (`t0` in `2.0..9.0 s`) and uniform `start_frame` coverage across `[7..136]`.
  - *v2 → v3:* An exhaustive 560-config kinematic sweep on the v2 draft (`4.0 s` / `40`-frame wrist clips) revealed that correlating 1D scalar overhead hand-ROI Farneback flow speed against wrist background optical flow achieved `joint = 8/12` (and `9/12` with a Top-2 ensemble + non-overlap). Shortening wrist snippets to `1.5 s` (`15` frames @ `10 fps`) collapses 1D temporal speed-profile SNR below the noise floor across all `6 × 146 = 876` candidate windows while preserving unmistakable 3D bimanual fold choreography.

## Classical CV & Kinematic Red-Team Baselines (All Given ORACLE Left/Right Side)

| Baseline Family | Configs Tested | Max `head_id` | Max Full Joint Match | Solved (`12/12`) | Reward |
|---|---:|---:|---:|---:|---:|
| NOP (empty workspace) | 1 | 0 / 12 | 0 / 12 | 0 | 0 |
| Standard CV & anti-shortcut suite (`authoring/check.py`: absdiff, Farneback, MOG2, YCrCb skin speed, paper area, HSV hist, LAB chroma, ORB, SIFT, file-size, lexicographic) | 14 | 3 / 12 | 1 / 12 | 0 / 14 | 0 |
| Exhaustive 1D/2D ego-motion & kinematic grid (7 overhead hand-velocity channels × 10 wrist ego-motion channels × 4 smoothing windows × Pearson/Spearman) | 560 | 6 / 12 | 4 / 12 | 0 / 560 (`0/560 >= 5/12`) | 0 |
| Top-K kinematic ensembles (`K = 2, 3, 5, 8, 12`) + strict non-overlap (`|t_L - t_R| >= 15`) | 5 | 5 / 12 | 3 / 12 | 0 / 5 | 0 |
| Multi-frame local features + rotation + RANSAC (`ORB` & `SIFT` × `0°/180°/90°cw` × ratio `0.75/0.85` × raw/RANSAC homography) | 24 | 4 / 12 | 2 / 12 | 0 / 24 | 0 |
| Oracle (`solution/solve.sh`) | 1 | 12 / 12 | 12 / 12 | 1 / 1 | **1** |
