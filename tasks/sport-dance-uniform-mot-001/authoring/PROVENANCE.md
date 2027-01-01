# Provenance, Solvability Audit & Frontier Evaluation — `sport-dance-uniform-mot-001`

## 1. Matrix Coverage & Source Dataset
- **Matrix Slot:** `D07 Competitive Sports` × `II. Hyper-Capacity` × `silent_video`
- **Dataset:** DanceTrack (`noahcao/dancetrack`, CVPR 2022)
- **Platform:** Hugging Face Datasets (`https://huggingface.co/datasets/noahcao/dancetrack`)
- **License:** Creative Commons Attribution 4.0 International (`CC-BY-4.0`, attributed in `NOTICE`)
- **Face Policy:** `public_video_exception` — DanceTrack consists of public stage and dance-studio performances released under `CC-BY-4.0` specifically for uniform-appearance multi-object tracking evaluation.

## 2. Selected Excerpts & Anonymized Mapping (`16` Clips, `134` Athletes, `1,601` Frames, `23` Sparse Checkpoints)

Every clip was extracted from a strictly disjoint frame interval of `val/dancetrack*` featuring an ensemble of **6 to 14 identically dressed ("clone-uniform") performers** (including two `14`-performer masked ensembles in `formation_15` and `formation_16`), resized cleanly to `960x540` at `20 fps` H.264 (`-crf 18 -an -map_metadata -1 -fflags +bitexact`, `0` audio streams, total `17.49 MiB`). Fixed 2D broadcast corner graphics (`TASK_DESIGN.md §4.1`) were masked directly on the raw upstream frames prior to H.264 encoding using tight static polygons (`formation_05`, `formation_09`–`formation_11` from `val/dancetrack0047`: lower-left badge `x=39..117, y=433..526` and lower-right watermark `x=843..955, y=475..537`, `2.04%` frame area; `formation_06` from `val/dancetrack0077`: off-stage lower-right logo `x=738..951, y=419..534` below the `y=416` stage edge, `3.59%` frame area), preserving exact `960x540` dimensions, frame counts, and all bounding-box coordinates while confirming zero occlusion of any dancer or crossing trajectory across all `1,601` frames. Bounding boxes were scaled exactly from each sequence's native `seqinfo.ini` resolution (`1920x1080 -> 0.50x`, `1280x720 -> 0.75x`) to `960x540` and verified visually via a `4×4` frame-0 overlay grid across all 16 clips.

| Task Clip ID | Upstream Sequence & Frame Range | Athletes (`k`) | Frames (`20 fps`) | Duration | Sparse Checkpoints (rel. frame) | Net Crossovers | Sanitized MP4 SHA-256 (prefix) | Final L-to-R Order (`A1..Ak`) |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: | :--- | :--- |
| `formation_01` | `val/dancetrack0030` (`886..1053`) | 6 | 168 | 8.40 s | `[15, 147]` | 8 | `d03eba947a3543fb` | `['A3', 'A2', 'A6', 'A4', 'A5', 'A1']` |
| `formation_02` | `val/dancetrack0063` (`481..595`) | 8 | 115 | 5.75 s | `[38, 76]` | 4 | `a393ec9595be38f0` | `['A1', 'A3', 'A5', 'A2', 'A4', 'A7', 'A6', 'A8']` |
| `formation_03` | `val/dancetrack0063` (`801..902`) | 8 | 102 | 5.10 s | `[61]` | 4 | `52d26bff4bed903f` | `['A2', 'A1', 'A4', 'A3', 'A6', 'A5', 'A8', 'A7']` |
| `formation_04` | `val/dancetrack0007` (`281..356`) | 8 | 76 | 3.80 s | `[38]` | 3 | `27b6a956ff17b99e` | `['A1', 'A3', 'A4', 'A2', 'A5', 'A7', 'A6', 'A8']` |
| `formation_05` | `val/dancetrack0047` (`251..311`) | 8 | 61 | 3.05 s | `[]` | 5 | `5d6104205cbab65d` | `['A1', 'A2', 'A4', 'A5', 'A7', 'A6', 'A3', 'A8']` |
| `formation_06` | `val/dancetrack0077` (`820..883`) | 9 | 64 | 3.20 s | `[]` | 2 | `be2cdaf7ab8c3ac0` | `['A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A8', 'A9', 'A7']` |
| `formation_07` | `val/dancetrack0035` (`241..325`) | 8 | 85 | 4.25 s | `[]` | 2 | `fcecaa634e004890` | `['A1', 'A3', 'A2', 'A5', 'A4', 'A6', 'A7', 'A8']` |
| `formation_08` | `val/dancetrack0030` (`1096..1200`) | 6 | 105 | 5.25 s | `[85, 90]` | 10 | `055795a3a8b99341` | `['A4', 'A6', 'A5', 'A1', 'A2', 'A3']` |
| `formation_09` | `val/dancetrack0047` (`315..425`) | 8 | 111 | 5.55 s | `[]` | 3 | `7a80f09e14cd1f39` | `['A2', 'A3', 'A1', 'A4', 'A5', 'A6', 'A8', 'A7']` |
| `formation_10` | `val/dancetrack0047` (`801..905`) | 8 | 105 | 5.25 s | `[]` | 5 | `18d7d657f3cabf11` | `['A1', 'A2', 'A5', 'A4', 'A3', 'A8', 'A6', 'A7']` |
| `formation_11` | `val/dancetrack0047` (`1060..1145`) | 8 | 86 | 4.30 s | `[42, 54, 78]` | 4 | `f50d0cd87f6e7b82` | `['A2', 'A1', 'A3', 'A4', 'A6', 'A8', 'A5', 'A7']` |
| `formation_12` | `val/dancetrack0019` (`521..621`) | 7 | 101 | 5.05 s | `[92, 97]` | 3 | `6287841ffbb0b202` | `['A1', 'A2', 'A4', 'A3', 'A6', 'A7', 'A5']` |
| `formation_13` | `val/dancetrack0019` (`1201..1305`) | 7 | 105 | 5.25 s | `[32, 56, 74]` | 5 | `76d39249e3ea103c` | `['A1', 'A4', 'A5', 'A2', 'A6', 'A3', 'A7']` |
| `formation_14` | `val/dancetrack0019` (`1400..1505`) | 7 | 106 | 5.30 s | `[28, 55, 80]` | 4 | `2c40ff76e20d47d7` | `['A2', 'A3', 'A1', 'A4', 'A7', 'A5', 'A6']` |
| `formation_15` | `val/dancetrack0073` (`321..425`) | 14 | 105 | 5.25 s | `[55]` | 7 | `9cf13956253052e2` | `['A1', 'A3', 'A5', 'A2', 'A8', 'A4', 'A6', 'A7', 'A10', 'A9', 'A11', 'A12', 'A13', 'A14']` |
| `formation_16` | `val/dancetrack0073` (`595..700`) | 14 | 106 | 5.30 s | `[32, 40, 103]` | 10 | `a3d979290b216359` | `['A3', 'A2', 'A5', 'A6', 'A1', 'A7', 'A4', 'A8', 'A10', 'A9', 'A12', 'A11', 'A13', 'A14']` |

## 3. Solvability Reason (`TASK_DESIGN.md §3.2`)

**Solvability Reason:** Every clip provides the exact frame-0 bounding boxes (`A1..Ak`), sparse deranged intermediate checkpoint boxes (zero intermediate checkpoints on `formation_05`, `06`, `07`, `09`, `10`, and `1`–`3` minimal sparse checkpoints on longer multi-stage clips), and deranged final-frame boxes (`B1..Bk`) aligned cleanly to crisp `960x540` `20 fps` H.264 video (`1,601` frames, `0` dropped frames). Although all performers within each clip wear identical uniforms—defeating static color re-identification (`1/16` clips, `0/23` checkpoints)—continuous spatiotemporal motion cues across the `20 fps` intermediate frames (unoccluded foreground/background optical flow gated by `y_bottom` foot-plane depth ordering, kinematic momentum through brief full-body occlusions, and bidirectional trajectory-to-trajectory consensus) uniquely determine every athlete's identity across all `39` keyframe-to-keyframe segments. A deterministic pure-NumPy/OpenCV reference solver (`solution/solve.sh`, zero `scipy`) combining depth-masked forward-backward KLT point-cloud advection with foreground-augmented LAB+Sobel discriminative correlation filters (DCF) and Hungarian global bipartite matching recovers `16/16` clips (`134/134` athletes, `23/23` intermediate checkpoints, `16/16` end orders; verified `reward = 1` in `3m50s` inside an offline `--network=none` container). All ground-truth identities and bounding boxes come directly from DanceTrack's human-verified per-frame MOT annotations with zero synthetic perturbations, ensuring the `1-to-1` bijections and `x + 0.5 * w` left-to-right orders are uniquely and unambiguously defined.

## 4. Anti-Shortcut Ablations (`authoring/ablation_baselines.py`)

| Method / Baseline | Exact Clips | Matched Athletes | Matched Checkpoints | Reward |
| :--- | :---: | :---: | :---: | :---: |
| Missing / malformed / duplicate JSON / non-bijective | `0 / 16` | `0 / 134` | `0 / 23` | `0` |
| No-crossover L-to-R ordering | `0 / 16` | `44 / 134` | `2 / 23` | `0` |
| JSON-only Checkpoint-Nearest Euclidean Hungarian | `1 / 16` | `66 / 134` | `3 / 23` | `0` |
| Static 6-Strip HSV+LAB Appearance Color-ReID | `1 / 16` | `50 / 134` | `0 / 23` | `0` |
| **Airgapped `Gemini Carbon (High)` (Blind Self-Eval)** | **`10 / 16`** | **`122 / 134`** | **`17 / 23`** | **`0`** |
| **Oracle (`solution/solve.sh`, offline `--network=none` Docker)** | **`16 / 16`** | **`134 / 134`** | **`23 / 23`** | **`1`** |

## 5. Frontier Model Self-Evaluation (`TASK_DESIGN.md §2.2`)

- **Model & Environment:** `Gemini Carbon (High)`, strictly airgapped single trial (`web_search = 0`, isolated `/workspace` with zero access to `tests/`, `solution/`, or external network; `290` transcript events, `194` tool invocations, `4,245 s` wall time). Full prediction and verifier report are archived in `authoring/frontier_self_eval.json`, and the complete sanitized tool-call trace is archived in `authoring/frontier_self_eval_trace.json`.
- **Outcome:** **`reward = 0`** (`valid_format = true`, `10 / 16` exact clips, `122 / 134` matched athletes = `91.0%`, `17 / 23` matched checkpoints).
- **Observed Run Behavior (from `authoring/frontier_self_eval_trace.json`):**
  - Inspected `formations.json` and rendered anchor overview images across all 16 clips (steps `1`–`35`), verified horizontal box-center separations (step `35`), and implemented a bidirectional dense `cv2.DISOpticalFlow` + LAB/Sobel ownership-weighted patch tracker with Hungarian assignment (`work/tracker.py`, steps `39`–`47`).
  - Rendered individual per-box disambiguation cards for all `55` anchor frames (`work/render_anchor_cards.py`, steps `49`–`51`) and generated `step=1`/`step=2` magnified crossover strips across all `16` clips (`work/render_strips.py`, steps `77`–`267`), including `4×`–`5×` stabilized zooms on the `14`-dancer masked ensembles (`formation_15`, `formation_16`, steps `238`–`267`).
  - Assembled and validated schema/bijection/ordering invariants (`work/build_and_verify.py`, steps `271`–`275`).
  - Solved `10 / 16` clips completely (including `formation_02`, `03`, `05`, `06`, `07`, `08`, `13`, `14`, and both `14`-dancer clips `formation_15` and `formation_16`), but produced six pairwise identity swaps across `6` clips:
    1. `formation_01` (`132`-frame un-anchored span `f=15..147`): swapped `A2 <-> A6` (`1/2` checkpoints, `4/6` athletes);
    2. `formation_04` (`f=38..75`): swapped `A2 <-> A3` (`6/8` athletes);
    3. `formation_09` (`111`-frame `0`-checkpoint span): swapped `A7 <-> A8` (`6/8` athletes);
    4. `formation_10` (`105`-frame `0`-checkpoint span): swapped `A4 <-> A5` (`6/8` athletes);
    5. `formation_11` (`86`-frame black-dress ensemble): swapped `A7 <-> A8` across all 3 checkpoints (`0/3` checkpoints, `6/8` athletes);
    6. `formation_12` (`92`-frame un-anchored span `f=0..92`): swapped `A5 <-> A6` (`0/2` checkpoints, `5/7` athletes).
- **Hypothesized Causes:** Across long un-anchored spans (`61`–`132` frames without intermediate keyframe resets) among identically costumed dancers (identical black dresses in `formation_09..11`, identical white dresses in `formation_12`, identical all-white studio outfits in `formation_04`, and identical burgundy ballet dresses in `formation_01`), full-body foreground-over-background overlap eliminates static appearance disambiguation and creates competing crossing-limb motion hypotheses; tracking `134` clone-uniform performers simultaneously without an automated depth-masked KLT+DCF consensus model causes pairwise identity swaps to accumulate across tightly overlapping crossing pairs.
