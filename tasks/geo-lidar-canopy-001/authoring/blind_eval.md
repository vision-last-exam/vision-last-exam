# Airgapped Tri-Flagship Blind Evaluation: `geo-lidar-canopy-001`

## Evaluation Protocol

All three frontier multimodal coding agents were evaluated completely blind against the final committed assets of `geo-lidar-canopy-001`:

- **Sandbox**: Strictly airgapped Linux Docker container (`--network=none`, 4 vCPU, 8 GiB RAM) built from `environment/Dockerfile` (`python:3.11-slim`, `numpy`, `opencv-python-headless`, `scipy`, `pillow`).
- **Workspace isolation**: Only `environment/assets/` (`manifest.json`, `optical/opt_01..16.png`, `lidar/lidar_01..16.png`) was mounted at `/workspace`. No internet access, no web search, and zero visibility into `tests/`, `solution/`, or `authoring/`.
- **Agent tools**: `run_python(code)` (90 s timeout per call inside `/workspace`) and `view_image(path)` (direct multimodal visual inspection of original assets or agent-rendered crops, overlays, and montages).
- **Budget**: `max_turns = 28`, `max_wall = 1800 s`, `max_completion_tokens = 16384`.
- **Scoring**: Official `tests/test.sh` (`tests/evaluate.py`) binary reward (`1` iff valid strict JSON + exact 1-to-1 `optical_id` bijection + `16/16` exact chirality `flip` + center error `<= 18.0 px` + circular angle error `<= 15.0 deg`; otherwise `0`).

## Summary Results (`0 / 3 Pass`)

| Model | Reasoning Effort | Turns | Tool Calls (`py` / `img`) | Wall Time | Total Tokens | Valid Submission | ID Bijection | Joint (`id+pos+flip+ang`) | Matched Precision | Reward |
|---|---|---:|---:|---:|---:|:---:|---:|---:|:---:|---:|
| `gpt-6.3-astra` | `xhigh` | 25 / 28 | 10 / 14 | 542.4 s | 501,534 | Yes (`stop`) | 5 / 16 (31.2%) | **4 / 16 (25.0%)** | `<= 11.3 px`, `<= 8.4°` | **0** |
| `claude-opus-5-5` | `xhigh` | 25 / 28 | 24 / 17 | 623.9 s | 676,570 | Yes (`stop`) | 1 / 16 (6.2%) | **0 / 16 (0.0%)** | — | **0** |
| `gemini-4-neon` | `high` | 28 / 28 | 20 / 12 | 1,057.4 s | 1,377,988 | Yes (`stop`) | 2 / 16 (12.5%) | **1 / 16 (6.2%)** | `13.2 px`, `1.6°` | **0** |

## Trajectory & Failure Mode Analysis

1. **`gpt-6.3-astra` (`xhigh`) — `reward = 0`, `joint = 4/16 (25.0%)`**:
   - Combined `14` direct visual inspections (`view_image`) of the NAIP canopy discs and bare-earth LiDAR RRIM sub-ROIs with `10` Python scripts testing terrain-derived directional shading estimation, canopy texture/ridge-valley extraction, and 5-DoF geometric registration + global bipartite matching.
   - Submitted a strictly schema-valid 1-to-1 bijection with balanced reflections (`8` true / `8` false). On the `4/16` items where it successfully locked onto the underlying dendritic stream-and-ridge topology through the summer canopy, its geometric accuracy sat comfortably inside the verifier tolerances (`max_pos_err = 11.26 px <= 18.0 px`, `max_ang_err = 8.40° <= 15.0°`), confirming clean visual solvability and unambiguous convention alignment while failing on the remaining `12/16` densely forested valleys.

2. **`claude-opus-5-5` (`xhigh`) — `reward = 0`, `joint = 0/16 (0.0%)`**:
   - Conducted an extensive `24`-script + `17`-image visual/algorithmic investigation of RRIM color-channel demixing, canopy shading vs. TPI/slope descriptors, multi-angle/flip cross-correlation, and overlay inspection.
   - Confirmed low cross-modal correlation margins across candidate poses (explicitly noting low confidence in the final summary) and wrote a strictly schema-valid 1-to-1 `/workspace/answer.json` achieving `1/16` IDs and `0/16` joint registrations.

3. **`gemini-4-neon` (`high`) — `reward = 0`, `joint = 1/16 (6.2%)`**:
   - Ran `20` Python analysis scripts and `12` multimodal image inspections over `28` turns (`1.38M` total tokens), exploring multi-scale RRIM-to-canopy cross-correlation, shading synthesis, and visual overlay verification before writing a schema-valid 1-to-1 `/workspace/answer.json`.
   - Recovered `2/16` optical disc identities and `1/16` full 5-DoF joint registration (with `13.16 px` center error and `1.62°` angular error on the locked pair), failing on `15/16` items.

## Difficulty Gate Conclusion

- **Pass rate**: **`0 / 3` (`0%`)** across all three frontier multimodal coding agents with full Python/OpenCV/SciPy + `view_image` access.
- **Peak item-level accuracy**: **`25.0%` (`4/16`)** (mean `10.4%` across the three models), with every model cleanly producing schema-valid 1-to-1 submissions and locked matches achieving `1.6°–8.4°` angular and `11.3–13.2 px` spatial precision.
