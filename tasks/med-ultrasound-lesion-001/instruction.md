## Task

For each of the 4 cases, track the uterine fibroid lesion(s) across the dynamic ultrasound sweep and predict the tight axis-aligned bounding box `[x1, y1, x2, y2]` (`0 <= x1 < x2 < 768`, `0 <= y1 < y2 < 576`, origin at top-left, enclosing all fibroid lesion tissue visible in that frame) at three temporal checkpoints:
- `f05` (frame `05`)
- `f25` (frame `25`)
- `f45` (frame `45`)

## Inputs

The clinical video `/workspace/input.mp4` (`768×576`, `10 fps`, `23.2 s`, silent) contains 4 consecutive real hospital pelvic ultrasound video sweeps (`Case 1` through `Case 4`), each depicting a patient with one or more uterine fibroid (myoma) lesions imaged dynamically across `50` consecutive frames (`f=00` through `f=49`, `5.0 s` per case, preceded by a `0.8 s` title card):
- `case_1`: `0.8 s – 5.8 s` (`f=00`..`f=49`)
- `case_2`: `6.6 s – 11.6 s` (`f=00`..`f=49`)
- `case_3`: `12.4 s – 17.4 s` (`f=00`..`f=49`)
- `case_4`: `18.2 s – 23.2 s` (`f=00`..`f=49`)

- Input video: `/workspace/input.mp4`

## Requirements

Every ultrasound frame carries a subtle top-left corner label `Case k | f=XX` outside the imaging sector so you can identify exact frame indices unambiguously.

## Output Format

- Output file: `/workspace/answer.json`

Write `/workspace/answer.json` with this exact JSON schema (`12` bounding boxes total):

```json
{
  "cases": {
    "case_1": {"f05": [x1, y1, x2, y2], "f25": [x1, y1, x2, y2], "f45": [x1, y1, x2, y2]},
    "case_2": {"f05": [x1, y1, x2, y2], "f25": [x1, y1, x2, y2], "f45": [x1, y1, x2, y2]},
    "case_3": {"f05": [x1, y1, x2, y2], "f25": [x1, y1, x2, y2], "f45": [x1, y1, x2, y2]},
    "case_4": {"f05": [x1, y1, x2, y2], "f25": [x1, y1, x2, y2], "f45": [x1, y1, x2, y2]}
  }
}
```

## Scoring

All 12 boxes must pass individually. Each must have intersection over union (IoU) of at least 0.50 with its reference box. Compute areas using side lengths `x2 - x1` and `y2 - y1`, without adding one pixel.
