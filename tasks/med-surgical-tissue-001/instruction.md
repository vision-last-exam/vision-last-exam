# Robotic Endoscopic Non-Rigid Surface Landmark Tracking

## Background and Workspace Files

`/workspace/` contains seven silent visible-light endoscopic videos (`1280x1024` at `25 fps`, `46` to `114` frames each) recorded during robotic manipulation of deformable biological surfaces:

- `/workspace/clips/clip_01.mp4` through `/workspace/clips/clip_07.mp4`: Seven visible-light recordings showing non-rigid pulling, stretching, rotation, specular reflections, camera motion, and moving robotic instruments.
- `/workspace/seeds.json`: A JSON object mapping each clip ID (`"clip_01"` through `"clip_07"`) to a dictionary of landmark IDs (`"P01"`, `"P02"`, ...) and their `[x, y]` pixel coordinates (`x` rightward in `[0, 1279]`, `y` downward in `[0, 1023]`) on **frame `0`** of that clip (`37` landmarks total across the 7 clips).

The landmarks were physically marked with near-infrared fluorescent dye (invisible under visible RGB illumination) and measured independently on the first and final frames by a co-registered near-infrared camera. Because the dye is invisible in `/workspace/clips/*.mp4`, each landmark must be tracked continuously from frame `0` to the final frame (`frame N - 1`) using the surrounding visible surface texture while avoiding drift onto moving metallic instruments or specular highlights.

## Task

For every clip (`"clip_01"` through `"clip_07"`) and every seeded landmark ID in `/workspace/seeds.json`, track that surface point continuously from frame `0` to the final frame (`frame N - 1`) and report its final `[x, y]` pixel position.

## Output Format

Write a single UTF-8 JSON file to `/workspace/answer.json`:

```json
{
  "clips": {
    "clip_01": {
      "P01": [123.4, 456.7],
      "P02": [234.5, 567.8]
    },
    "clip_02": {
      "P01": [345.6, 678.9]
    }
  }
}
```

### Schema and Grading Rules

- Top-level JSON must contain only the key `"clips"`, mapping exact keys `"clip_01"` through `"clip_07"`.
- Each clip object must contain the exact set of landmark IDs present for that clip in `/workspace/seeds.json` (no missing, extra, or duplicate keys).
- Each landmark value must be a 2-element JSON list `[x, y]` of finite numbers within image bounds (`0 <= x < 1280`, `0 <= y < 1024`; no booleans, strings, `NaN`, or `Infinity`).
- **Exact binary reward (`1` or `0`):** Every one of the 37 landmarks across all 7 clips must land within **`20.0` pixels** Euclidean distance (`hypot(pred_x - ref_x, pred_y - ref_y) <= 20.0`, inclusive) of its infrared-verified final-frame position.
- Any missing clip or landmark, out-of-tolerance prediction, or malformed JSON scores `0`.
