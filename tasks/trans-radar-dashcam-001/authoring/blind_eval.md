# Airgapped Frontier Model Blind Evaluations: `trans-radar-dashcam-001`

## Protocol

- **Environment:** Airgapped Docker container (`--network=none`, `web_search = 0`, 2 CPUs, 4 GiB RAM) built directly from `environment/Dockerfile` (`python:3.11-slim` with `numpy`, `opencv-python-headless`, `scipy`, `pillow`).
- **Workspace Visibility:** Only `/workspace/cam/cam_01..12.png`, `/workspace/radar/radar_01..12.png`, and `instruction.md`. Zero access to host files, `tests/`, `solution/`, or `authoring/`.
- **Agent Tools:** `run_python` (90 s timeout per call inside airgapped container) and `view_image` (inspecting original assets or agent-rendered crops/montages/overlays inside `/workspace`).
- **Budget:** Up to `24` turns, `max_completion_tokens = 16384`.
- **Grading:** Executed offline after termination via `tests/test.sh` -> `tests/evaluate.py` against `tests/gt.json` (binary `{0, 1}` reward: 1 iff valid 1-to-1 bijection over all 12 pairs AND every `heading_deg` within `<= 12.0°` circular error).

## Summary Results (`0 / 2` Pass)

| Model | Effort | Stop Reason | Turns | Wall (s) | Tools (`py` / `img`) | Total Tokens | Valid JSON & Bijection | ID Match | Joint Pass (`<= 12.0°`) | Matched Heading Err (Mean / Max) | Binary Reward |
|---|---|---|---|---:|---:|---:|---|---:|---:|---|---:|
| **`gpt-6.3-astra`** | `xhigh` | `stop` (voluntary) | 21 | 784.4 | 6 / 14 | 257,275 | Yes / Yes | **5 / 12** (41.7%) | **3 / 12** (25.0%) | `56.90°` / `177.32°` | **0** |
| **`gemini-4-neon`** | `high` | `max_turns` | 24 | 856.3 | 14 / 34 | 891,067 | No (`answer.json` unwritten) | **0 / 12** (0.0%) | **0 / 12** (0.0%) | N/A | **0** |

## Detailed Per-Item Breakdown (`gpt-6.3-astra`, `xhigh`)

| Camera | Predicted Match | Ground Truth | ID Match | Heading Err (`deg`) | Joint Pass (`<= 12.0°`) | Failure Mode |
|---|---|---|---:|---:|---:|---|
| `cam_01` | `radar_05 @ 83.00°` | `radar_02 @ 16.78°` | No | — | No | Confused multi-lane left turn with diagonal T-intersection |
| `cam_02` | `radar_07 @ 2.00°` | `radar_01 @ 247.54°` | No | — | No | Confused 4-way crosswalk intersection with sharp residential curve |
| `cam_03` | `radar_02 @ 235.00°` | `radar_11 @ 315.72°` | No | — | No | Missed L-shaped 6-story building + dual-sedan signature |
| `cam_04` | `radar_12 @ 355.00°` | `radar_12 @ 172.32°` | **Yes** | `177.32°` | No | **180° forward/reverse road-axis flip** (ignored left-vs-right facade & parked-car handedness) |
| `cam_05` | `radar_01 @ 71.00°` | `radar_07 @ 184.92°` | No | — | No | Confused curved road with 4-way intersection |
| `cam_06` | `radar_04 @ 97.00°` | `radar_04 @ 103.69°` | **Yes** | **`6.69°`** | **Yes** | Solved cleanly |
| `cam_07` | `radar_10 @ 76.00°` | `radar_05 @ 68.40°` | No | — | No | Confused wide diagonal T-intersection with diagonal parking plaza |
| `cam_08` | `radar_06 @ 135.00°` | `radar_06 @ 138.44°` | **Yes** | **`3.44°`** | **Yes** | Solved cleanly |
| `cam_09` | `radar_08 @ 153.00°` | `radar_10 @ 339.51°` | No | — | No | Confused parking plaza with horseshoe residential turn |
| `cam_10` | `radar_11 @ 79.00°` | `radar_08 @ 55.49°` | No | — | No | Confused tight horseshoe turn with 4-way intersection |
| `cam_11` | `radar_09 @ 239.00°` | `radar_09 @ 237.39°` | **Yes** | **`1.61°`** | **Yes** | Solved cleanly |
| `cam_12` | `radar_03 @ 193.00°` | `radar_03 @ 288.44°` | **Yes** | `95.44°` | No | **90° orthogonal T-junction arm confusion** (picked cross-street axis instead of side-street stem) |

## Qualitative Trajectory Analysis & Solvability Confirmation

1. **`gpt-6.3-astra (xhigh)` (`reward = 0`, `5/12` ID, `3/12` Joint):**
   - Built visual contact sheets of all 12 dashcams and 12 radars (`T01–T04`), analyzed radar intensity percentiles and radial dark-corridor directions (`T05–T13`), inspected individual dashcams at full resolution (`T14–T19`), and voluntarily wrote and schema-validated a complete 1-to-1 `/workspace/answer.json` (`T20–T21`, `0` errors).
   - Where it correctly recognized the 3D scene structure (`cam_06`, `cam_08`, `cam_11`), its continuous heading predictions were accurate to **`1.61°`**, **`3.44°`**, and **`6.69°`**, directly confirming that the coordinate convention (`heading_deg` CW from UP, no mirror flip, `80.7°` FOV) is unambiguous and physically solvable well inside the `12.0°` tolerance.
   - Its two ID-matched heading failures expose the exact visual reasoning bottleneck: a **`177.32°` forward-vs-reverse corridor flip** on `cam_04` (curved townhouse avenue) and a **`95.44°` orthogonal T-junction arm swap** on `cam_12` — both caused by over-relying on low-level dark-corridor directions instead of verifying asymmetric 3D landmark handedness (which side holds the continuous building wall vs parked vehicles / cross-street).

2. **`gemini-4-neon (high)` (`reward = 0`, `0/12` submitted, `stop = max_turns`):**
   - Explicitly unit-tested our clockwise-from-UP and right-handedness conventions with synthetic dot projections (`T05`), confirming zero convention ambiguity.
   - Using manual 3D object azimuth/range triangulation on `cam_03` (identifying the foreground VW at `-2° / 9 m`, left Civic at `-22° / 13 m`, right sedan at `+33° / 22 m`, and right L-shaped brick building at `+20..+35° / 45–65 m`), it independently recovered **`cam_03 -> radar_11 @ 318°`** (`2.28°` from true `315.72°`!) in `T14`, and also isolated `cam_11 -> radar_09` via vehicle range/azimuth projection in `T16–T18`.
   - However, when it attempted to scale to all 12 pairs via automated dark-corridor extraction (`T07`) and flat-ground BEV/IPM correlation (`T19`, `T24`), the automated scores misfired across most curved and intersection scenes (`cam_10 -> radar_05`, `cam_03 -> radar_06`, `cam_04 -> radar_01`), exhausting its 24-turn budget (`891k` tokens, `34` image views) before finalizing `/workspace/answer.json`.
