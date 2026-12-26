You are performing forensic image tampering localization on 9 high-resolution (`1024×1024`) overhead satellite/aerial photographs stored in `/workspace/images/`:
- `/workspace/images/scene_01.jpg` through `/workspace/images/scene_09.jpg`

Each image contains **exactly one digitally spliced (forged) region** — such as an inserted building, industrial structure, or highway segment — occupying between `1.5%` and `7.2%` of the image area. The spliced region may exhibit subtle forensic cues including shadow direction/softness mismatch, illumination or color-balance inconsistency, boundary blending seams, road/terrain discontinuity, or sensor-noise / compression discrepancies.

For each of the 9 scenes, localize the tampered region by reporting a single pixel coordinate `[x, y]` (`0 <= x < 1024`, `0 <= y < 1024`, origin at top-left, `x` rightward, `y` downward) that falls **inside** the spliced forgery region.

Write `/workspace/answer.json` with this exact JSON schema:

```json
{
  "scenes": {
    "scene_01": [x, y],
    "scene_02": [x, y],
    "scene_03": [x, y],
    "scene_04": [x, y],
    "scene_05": [x, y],
    "scene_06": [x, y],
    "scene_07": [x, y],
    "scene_08": [x, y],
    "scene_09": [x, y]
  }
}
```

## Scoring

All nine scenes must pass. Each coordinate is rounded to the nearest integer (ties to even). The resulting pixel must be in bounds and within 12 pixels, by Euclidean distance, of a pixel in that scene's splice mask.
