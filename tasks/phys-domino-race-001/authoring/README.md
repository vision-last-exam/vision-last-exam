# Authoring & Provenance Notes (`phys-domino-race-001`)

## 1. Task Positioning & Originality
- **Domain:** `D01 Physical Sciences`
- **Capability:** `III. Super-Decoding`
- **Modality:** `audio_visual` (`audio_removed = false`, `1920x1080 @ 60 fps`, `33.85 s`, `strict_zero_face`)
- **Source & License:** De-identified academic research excerpt from YouTube video `08c7g97Efr8` (`YouTube-Standard-Academic-Research`).
- **De-identification & Media Hygiene:** Removed the opening channel logo (`0.00s–6.45s`), viewer-comment prompt overlay (`19.10s–21.80s`), and all post-truncation footage, finish replays, ranking overlays, and on-camera presenter segments (`43.00s–118.82s`). Re-encoded cleanly (`H.264 yuv420p` + stereo `AAC 44.1 kHz`) with all container metadata and chapter tags stripped (`-map_metadata -1 -map_chapters -1`) and named neutrally as `input.mp4` (`20.12 MiB` <= `30 MiB`).
- **Novelty vs. Existing `D01` Tasks:** Rather than spectral/resonance identification, fluid-volume integration, or static topology, this task couples 3D multi-level track geometry (elevated bridges, ramps, stacked walls, stick chains, and gravity-driven marble chutes) with 60 fps wave-propagation speed calibration in a single truncated real-world recording to predict a globally coupled total order of all five tracks (`1/5! = 0.83%` random guess rate, zero independent `p^N` item stacking).

## 2. Solvability Reason
1. **Decisive Visual & Audio-Visual Cues:** The opening `28.85 s` of `/workspace/input.mp4` (`6.45s–19.10s` + `21.80s–38.00s` of source) presents low-angle 3D overviews of the finish line and elevated ramps, the simultaneous `START!` release disk, and five sequential top-down color-isolated track highlights (`PINK`, `YELLOW`, `GREEN`, `BLUE`, `ORANGE`). The final `5.00 s` (`28.85s–33.85s`, corresponding to `38.00s–43.00s` of source) captures live simultaneous propagation from a locked overhead camera at `60 fps` with original audio marking the simultaneous release onset and toppling/marble-transfer acoustics.
2. **Physical Derivation Chain:** From the color-isolated overhead maps and low-angle 3D overview, a solver traces each track's complete remaining topology from its `33.85 s` wavefront to the checkered finish line, accounts for 3D elevation/perspective foreshortening across bridges and ramps, calibrates real domino wave speeds and early marble-transfer delays over the visible `5.00 s` run, and estimates transition times for downstream mechanisms (elevated staircases, stacked domino wall, stick chain, and curved marble rail) to project total arrival times.
3. **Physical Determinism & Uniqueness:** Unlike truncated sports tasks that suffer from unobservable post-cutoff human actions (e.g., curling sweeping) or chaotic multi-body scatter (e.g., bowling pin-carry), zero human intervention occurs after `START!`, every downstream structure is fixed and completely visible prior to cutoff, and every consecutive rank in the ground-truth finish is separated by at least `1.21 s` (`10.30 s`, `11.51 s`, `13.26 s`, `14.86 s`, `17.00 s`). Furthermore, in frontier self-evaluation, pure 3D geometric and physical modeling already recovered `9/10` pairwise orderings without memorization, confirming the physical ordering is well-posed rather than random guesswork while remaining beyond current end-to-end accuracy (`reward = 0`).

## 3. Ground Truth Provenance
Ground truth is objectively verified from the un-truncated original recording (`08c7g97Efr8`) via three independent visual checkpoints documented in `authoring/gt_verification_sheet.jpg` (zero human faces):
1. Continuous locked overhead finish crossings (`48.50s–55.20s` of source);
2. Uncropped finish-line close-up ranking reveal (`74.0s–79.5s` of source);
3. Official stopwatch timing sheet (`92.0s` of source, cropped strictly to the paper sheet).

| Rank | Track Color | Official Elapsed Time | Gap to Next Rank |
|---:|---|---:|---:|
| 1 | `pink` | `10.30 s` | `+1.21 s` |
| 2 | `blue` | `11.51 s` | `+1.75 s` |
| 3 | `yellow` | `13.26 s` | `+1.60 s` |
| 4 | `orange` | `14.86 s` | `+2.14 s` |
| 5 | `green` | `17.00 s` | — |

## 4. Shortcut & Non-Visual Baseline Audit
- **Blind Text-Only / Metadata-Only Baseline (`reward = 0`):** Output space is all `5! = 120` permutations (`0.83%` uniform random chance < `5%` threshold). Prompt example uses placeholders (`<1st>`..`<5th>`), input filename is neutral (`input.mp4`), and container tags are stripped.
- **Audio-Only Shortcut Audit (`reward = 0`):** Original stereo audio is preserved (`modality = "audio_visual"`, `audio_removed = false`) to retain authentic release-onset and impact/clatter timing cues. Because all five tracks' toppling sounds overlap in one mix and the clip stops `5.5 s` before the first track finishes, audio-only or AAC packet-size analysis cannot identify color-to-rank order.
- **Naive 2D Path-Length Heuristic (`reward = 0`):** Ordering tracks solely by remaining 2D overhead spline pixel length at cutoff (`green ~3222 px < yellow ~3248 px < pink ~3414 px < blue ~3864 px < orange ~4705 px`) yields `["green", "yellow", "pink", "blue", "orange"]` (`0/5` exact position matches, `reward = 0`), confirming that 3D elevation, per-track wave speed differences, and non-uniform mechanism delays are indispensable.

## 5. Frontier Model Self-Evaluation
- **Model & Harness:** `openai/gpt-6.3-astra` (`reasoning_effort = high`, `web_search = disabled`) in a Harbor `0.31.0` Codex Docker sandbox (`2` CPU, `4 GB` RAM) with Python, OpenCV, SciPy, Pillow, and FFmpeg code execution enabled.
- **Evaluated Clip:** Evaluated on the pre-splice `36.55 s` cut (`6.45s–43.00s` of source, containing identical course geometry, 5-color highlights, and `5.00 s` live run; removing the `2.70 s` viewer-comment prompt card `19.10s–21.80s` for the final `33.85 s` packaged clip adds zero visual or physical information).
- **Result:** **`reward = 0.0`** (`Exceptions = 0`, `17m 26s` total wall time / `~12.5m` net solving time, `43` commands).
  - Predicted ranking: `["pink", "yellow", "blue", "orange", "green"]` (`3/5` exact positions, `Top-1 = True`, `9/10` pairwise concordant).
  - Trajectory audit: Zero evidence of pretraining memorization or web lookup. The agent measured per-track spline arc lengths, calibrated falling speeds over the visible `5.00 s` run, estimated 3D bridge elevations via inverse pinhole camera geometry, and ran 2D rigid-body simulations (`pymunk`) of the staircases and stacked domino wall—yet still overestimated the delay of `blue`'s stacked wall relative to `yellow`'s bridge/staircase and swapped 2nd and 3rd place despite a `1.75 s` real gap.
