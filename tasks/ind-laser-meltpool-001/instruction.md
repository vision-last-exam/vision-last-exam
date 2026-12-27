# SWIR Thermal Melt-Pool Defect Diagnosis in Laser Wire Deposition

## Workspace

In `/workspace/`, you are given silent high-speed Short-Wave Infrared (SWIR) thermal recordings (`320x384`, `32` frames each, fixed monotonic radiometric grayscale mapping across all files) captured during industrial coaxial laser wire directed-energy deposition (L-DED):

- `reference/`: **6 labeled reference videos**, one independent laser deposition run for each of the six process regimes:
  - `reference/stable_deposition.mp4` — nominal stable melt-pool deposition (`stable_deposition`)
  - `reference/spot_overheating.mp4` — excessive laser power overheating a compact spot (`spot_overheating`)
  - `reference/lateral_collision.mp4` — lateral collision with an adjacent previously deposited bead (`lateral_collision`)
  - `reference/lack_of_fusion.mp4` — insufficient fusion under low laser power (`lack_of_fusion`)
  - `reference/wire_misalignment.mp4` — misaligned wire-feeder position relative to the laser melt pool (`wire_misalignment`)
  - `reference/low_power_high_spot.mp4` — low laser power combined with an elevated high laser spot (`low_power_high_spot`)
- `clips/`: **24 held-out test videos** (`clips/run_01.mp4` through `clips/run_24.mp4`), each captured from an independent deposition run that does not overlap with any reference video or with any other test video.

## Task

Classify every held-out video (`run_01` through `run_24`) into its exact industrial process regime from the six allowed labels:

`"stable_deposition"`, `"spot_overheating"`, `"lateral_collision"`, `"lack_of_fusion"`, `"wire_misalignment"`, `"low_power_high_spot"`.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"clips"`, mapping every clip ID (`"run_01"` through `"run_24"`) to its exact string regime label. Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "clips": {
    "run_01": "stable_deposition",
    "run_02": "lack_of_fusion"
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Exact label match is required on **all 24** held-out clips (`24/24`, `100%` accuracy). Any misclassified clip, missing or extra key, invalid label, or malformed JSON yields reward `0`.
