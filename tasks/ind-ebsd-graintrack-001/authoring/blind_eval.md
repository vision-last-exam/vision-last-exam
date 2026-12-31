# Airgapped Dual-Flagship Blind Evaluation: `ind-ebsd-graintrack-001`

## Evaluation Protocol

Both frontier multimodal coding agents were evaluated completely blind against the final committed assets of `ind-ebsd-graintrack-001`:

- **Sandbox**: Strictly airgapped Linux Docker container (`--network=none`, 2 vCPU, 4 GiB RAM, `pids-limit=256`) built from `environment/Dockerfile` (`python:3.11-slim`, `numpy`, `opencv-python-headless`, `scipy`, `pillow`).
- **Workspace isolation**: Only `environment/assets/` (`manifest.json`, `ebsd_ipfz/`, `ebsd_labeled/`, `bse/`) was mounted at `/workspace`. No internet access, no web search, and zero visibility into `tests/`, `solution/`, or `authoring/`.
- **Agent tools**: `run_python(code)` (90 s timeout per call inside `/workspace`) and `view_image(path)` (direct multimodal visual inspection of original assets or agent-rendered crops/montages).
- **Budget**: `max_turns = 24`, `max_wall = 1200 s`, `max_completion_tokens = 16384`.
- **Scoring**: Official `tests/test.sh` (`tests/evaluate.py`) binary reward (`1` iff valid strict JSON + exact 1-to-1 `ebsd_id` bijection + `16/16` exact `(ebsd_id, grain_id)` matches; otherwise `0`).

## Summary Results (`0 / 2 Pass`)

| Model | Reasoning Effort | Turns | Wall Time | Total Tokens | Valid Submission | EBSD Bijection | Joint (`ebsd` + `grain`) | Reward |
|---|---|---:|---:|---:|:---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | 21 / 24 | 461.1 s | 322,809 | Yes (`stop`) | 9 / 16 (56.3%) | **2 / 16 (12.5%)** | **0** |
| `gemini-4-neon` | `high` | 24 / 24 | 939.2 s | 804,751 | No (`max_turns`) | 0 / 16 (0.0%) | **0 / 16 (0.0%)** | **0** |

## Trajectory & Failure Mode Analysis

1. **`gpt-6.3-astra` (`xhigh`) — `reward = 0`, `joint = 2/16 (12.5%)`**:
   - Rendered visual montages of both the SEM-BSE discs and EBSD labeled maps, detected all `24/24` white-bordered dark-pill candidate badge boxes per EBSD map via `cv2.filter2D`, and built a custom 9,600-pose multiscale cross-modal boundary-orientation matcher (`3` scales x `2` chirality flips x rotations x local shift offsets across all `384` candidate grain poles) followed by `logsumexp` aggregation and global Hungarian bijection optimization.
   - Confirmed zero spectral or metadata shortcuts on the hardened assets (`|nlap|` variance-modulation FFT sits below the white-noise floor; PNG size correlation `r = +0.0198`).
   - While macro boundary-orientation statistics recovered `9/16` EBSD maps under global bipartite matching and localized `2/16` distinctive high-contrast twin constellations to the exact `1/384` target crystal grain, the `Delta z = 9.0 um` real 3D grain-boundary migration across serial polishing caused `14/16` grain-level predictions to miss the true 3D continuation grain (low score margins, `joint = 2/16 = 12.5%`).

2. **`gemini-4-neon` (`high`) — `reward = 0`, `joint = 0/16 (0.0%)`**:
   - Visually inspected BSE and EBSD assets (`view_image`), built and self-verified a multi-channel color-gradient NCC and oriented-edge complex-field correlation pipeline (`sigma = 2.5, 4.0, 7.0`) against synthetic self-matches (recovering synthetic 5-DoF poses to `< 1 deg`, `0 px`), then extracted all `384` candidate grain boxes (`G01`..`G24` via border template matching + OCR) and ran 384-pole dense 5-DoF boundary correlation with global Hungarian assignment.
   - Visual spot checks of top algorithmic candidates (`diag_bse01_ebsd12.png`, `diag_bse01_top3.png`, `diag_sigma7_top.png`) repeatedly confirmed false-positive 2D boundary matches caused by real 3D boundary drift and non-invertible SEM-BSE electron-channeling contrast. After its 384-pole dense matcher yielded flat near-noise score gaps (`z ~ 3.5–4.2`), a final last-turn feature-matching script errored at turn 24 before writing `/workspace/answer.json`.

## Difficulty Gate Conclusion

- **Pass rate**: **`0 / 2` (`0%`)** across both frontier multimodal coding agents with full Python/OpenCV/SciPy + `view_image` tool access.
- **Peak item-level accuracy**: **`12.5%` (`2/16`)**, well below the benchmark ceiling while confirming clean physical solvability on distinctive twin constellations and zero format/verifier friction.
