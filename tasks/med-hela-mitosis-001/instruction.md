# Unseeded Mitotic Division Detection in Label-Free DIC Cancer Microscopy

## Workspace

In `/workspace/`, you are given two silent label-free Differential Interference Contrast (DIC) live-cell microscopy recordings of proliferating human HeLa cells on glass:

- `clips/seq_01.mp4`: `84` frames (`0` through `83`, `512x512`, `10 fps`).
- `clips/seq_02.mp4`: `84` frames (`0` through `83`, `512x512`, `10 fps`).

No fluorescent dyes, segmentation masks, or initial cell seeds are provided.

## Task

For each sequence (`seq_01` and `seq_02`), detect **every complete in-frame mitotic cell division** whose mitotic center `[x, y]` lies strictly inside the interior region **`24 <= x <= 488` and `24 <= y <= 488`**, in which a mother cell undergoes cytokinesis into **two distinct daughter cells that both appear inside the image frame** before the recording ends. Exclude border-region events outside `[24, 488] x [24, 488]` and exclude cells that merely round up near the end of the movie without completing separation into two daughters.

For each qualifying mitotic division event, report:

- `frame`: the integer frame index (`1` to `83`) at which the two separated daughter cells first appear as distinct cells;
- `center`: `[x, y]` pixel coordinates (`24 <= x <= 488`, `24 <= y <= 488`, `x` rightward, `y` downward) of the mitotic division center (midpoint between the newly formed daughter cells / mother cell center at cytokinesis).

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"sequences"`, mapping `"seq_01"` and `"seq_02"` to lists of division event objects. Each event object must contain **only** `"frame"` (strict JSON integer, not float or boolean) and `"center"` (two-element list `[x, y]` of finite numbers within `[24, 488]`). Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "sequences": {
    "seq_01": [
      {"frame": 15, "center": [120.5, 240.0]},
      {"frame": 42, "center": [310.0, 185.5]}
    ],
    "seq_02": [
      {"frame": 28, "center": [200.0, 300.0]}
    ]
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- In each sequence, submitted events are matched one-to-one against the ground-truth complete in-frame mitotic divisions.
- A submitted event matches a reference division iff `abs(frame_pred - frame_gt) <= 3` frames (inclusive) AND `hypot(x_pred - x_gt, y_pred - y_gt) <= 36.0` pixels (exact unrounded inclusive threshold).
- Exact one-to-one bijection is required in both sequences (`0` false positives and `0` false negatives). Any missed division, false positive, extra/missing key, or invalid JSON yields reward `0`.
