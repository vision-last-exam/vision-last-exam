## Task

For each of the 10 clips below, identify the exact **scientific pitch notation** (12-TET chromatic pitch with octave, `A4 = 440 Hz`, e.g., `A4`, `F#3`, `Bb4`; enharmonic equivalents such as `A#4`/`Bb4` are accepted) or `"REST"` (if the target player is silent/resting) played by the specified **target panel** at the two query timestamps (`t1` and `t2`, given both relative to the clip start and in absolute video time):

| Clip | Clip Window in `input.mp4` | Target Panel | `t1` (rel / abs) | `t2` (rel / abs) |
| :---: | :---: | :---: | :---: | :---: |
| `1` | `0.500s – 5.305s` | **B** (top-right) | `1.40s` / `1.900s` | `3.20s` / `3.700s` |
| `2` | `5.806s – 10.611s` | **C** (bottom-left) | `0.90s` / `6.706s` | `4.20s` / `10.006s` |
| `3` | `11.111s – 15.916s` | **A** (top-left) | `1.10s` / `12.211s` | `2.90s` / `14.011s` |
| `4` | `16.416s – 21.221s` | **D** (bottom-right) | `2.25s` / `18.666s` | `3.30s` / `19.716s` |
| `5` | `21.722s – 26.526s` | **A** (top-left) | `2.00s` / `23.722s` | `3.70s` / `25.422s` |
| `6` | `27.027s – 31.832s` | **B** (top-right) | `0.80s` / `27.827s` | `3.90s` / `30.927s` |
| `7` | `32.332s – 37.137s` | **C** (bottom-left) | `1.70s` / `34.032s` | `3.50s` / `35.832s` |
| `8` | `37.638s – 42.442s` | **D** (bottom-right) | `1.00s` / `38.638s` | `2.90s` / `40.538s` |
| `9` | `42.943s – 47.748s` | **A** (top-left) | `1.40s` / `44.343s` | `3.20s` / `46.143s` |
| `10` | `48.248s – 53.053s` | **B** (top-right) | `1.10s` / `49.348s` | `2.70s` / `50.948s` |

## Inputs

You are given a synchronized audio-visual video at `/workspace/input.mp4` (`1280×720`, `29.97 fps`, `53.05 s`, native `48,000 Hz` **mono** audio).

The video contains **10 string-quartet performance excerpts** (`Clip 1` through `Clip 10`), each `4.80 s` long preceded by a `0.50 s` silent dark title card. In every clip, four musicians (two violins, one viola, one cello) play simultaneously in a single **mono** mix, shown chin-down in a **`2×2` grid** whose panel assignments are **independently randomized per clip**:
- `A` = top-left quadrant
- `B` = top-right quadrant
- `C` = bottom-left quadrant
- `D` = bottom-right quadrant

## Requirements

Use scientific pitch notation for each clip.

## Output Format

Write your final answer to `/workspace/answer.json` in the exact JSON structure below:

```json
{
  "predictions": {
    "1": {"t1": "A4", "t2": "A4"},
    "2": {"t1": "C4", "t2": "REST"},
    "3": {"t1": "A4", "t2": "A4"},
    "4": {"t1": "A4", "t2": "A4"},
    "5": {"t1": "A4", "t2": "A4"},
    "6": {"t1": "A4", "t2": "A4"},
    "7": {"t1": "A4", "t2": "A4"},
    "8": {"t1": "A4", "t2": "A4"},
    "9": {"t1": "A4", "t2": "A4"},
    "10": {"t1": "A4", "t2": "A4"}
  }
}
```

*(Example pitches shown above are illustrative formatting only.)*

## Scoring

- Binary pass/fail (`1` or `0`): reward is `1` if and only if **all 20 out of 20** query instants match the exact isolated-stem ground-truth chromatic pitch (exact octave, enharmonic-normalized) or `"REST"`.
- Detailed accuracy and per-query diagnostics are written to `/logs/verifier/report.json`.
