Each of the 10 silent high-frame-rate videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`, `1280×720`, `50–60 fps`) shows a close-up of two hands holding a single coin followed by a hand-to-hand transfer motion. Every clip is truncated strictly before either hand opens to reveal the coin's final location.

For each clip, determine whether the coin physically transferred to the other hand or remained in the starting hand by the final frame:
- `"transferred"`: the coin physically moved from the starting hand into the other hand.
- `"retained"`: the coin physically remained in the starting hand.

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "clips": {
    "clip_01": "<transferred|retained>",
    "clip_02": "<transferred|retained>",
    "clip_03": "<transferred|retained>",
    "clip_04": "<transferred|retained>",
    "clip_05": "<transferred|retained>",
    "clip_06": "<transferred|retained>",
    "clip_07": "<transferred|retained>",
    "clip_08": "<transferred|retained>",
    "clip_09": "<transferred|retained>",
    "clip_10": "<transferred|retained>"
  }
}
```

Grading rules:
- The JSON object must contain `"clips"` mapping the exact key set `clip_01` through `clip_10` (no missing, extra, or duplicate keys) to lowercase string values `"transferred"` or `"retained"`.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clips match ground truth; otherwise `0`.
