## Task

For each clip, trace the 3D over/under crossings and loop passes of the cord to determine its topological outcome if the two free ends are pulled apart in opposite directions immediately after the final frame:
- `"knot"`: pulling the two free ends apart cinches into a persistent, non-trivial knot that remains tied on the cord.
- `"unknot"`: pulling the two free ends apart causes the entire tangle to completely unravel into a straight, unknotted cord with no knot remaining.

## Inputs

Each of the 10 silent videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`, `1280x720`, `23.98–30 fps`) shows two hands tying a single continuous cord into a multi-crossing configuration. Every clip is truncated strictly before the two free ends of the cord are pulled apart taut.

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`

## Requirements

Report one outcome per clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "clips": {
    "clip_01": "<knot|unknot>",
    "clip_02": "<knot|unknot>",
    "clip_03": "<knot|unknot>",
    "clip_04": "<knot|unknot>",
    "clip_05": "<knot|unknot>",
    "clip_06": "<knot|unknot>",
    "clip_07": "<knot|unknot>",
    "clip_08": "<knot|unknot>",
    "clip_09": "<knot|unknot>",
    "clip_10": "<knot|unknot>"
  }
}
```

## Scoring

- The top-level JSON object must contain only the key `"clips"`, mapping the exact key set `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact lowercase string values `"knot"` or `"unknot"`.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`) and non-string values are rejected.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clips match ground truth; otherwise `0`.
