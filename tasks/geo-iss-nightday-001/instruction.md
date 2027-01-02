# Cross-Modal ISS Nighttime-to-Sentinel-2 Daytime Landmark Grounding

## Overview

In `/workspace`, you are given **3 independent metropolitan scenes** (`scene_01`, `scene_02`, `scene_03`). Each scene directory contains two orbital images of the **same metropolitan area** captured in completely different illumination modalities and viewing geometries:

- `scene_XX/night_query.jpg` (`960 x 768` px): an interior crop of a real **oblique nighttime astronaut photograph** taken from the International Space Station (~400 km altitude), illuminated solely by artificial city lighting. Three distinct physical urban infrastructure junctions (major highway cloverleaf interchanges, river bridge midspans, or iconic arterial hubs) are marked with hollow cyan reticles labeled `P1`, `P2`, and `P3` (leaving the central junction pixels unobstructed).
- `scene_XX/day_map.jpg` (`1400 x 1400` px): a wider **daytime nadir true-color Sentinel-2 satellite map** (`22.0 m/px`, covering `30.8 km x 30.8 km`) of the surrounding metropolitan area, rotated to an **unknown arbitrary heading** (`0` to `360` degrees, NOT north-up) and shifted by an unknown translation relative to `night_query.jpg`.

Because the ISS nighttime photograph is captured at an arbitrary camera roll, oblique viewing angle, focal length, and year (several years apart from the daytime Sentinel-2 acquisition), the nighttime query and daytime satellite map differ by an unknown rotation, scale, oblique projective distortion, translation, and severe radiometric domain shift (artificial street-light emission vs. daytime solar reflectance). The 3 scenes come from completely different cities with independent transformations.

## Marked Query Coordinates

The exact centers `[x, y]` (in pixels, origin `(0, 0)` at top-left, `+x` right, `+y` down) of the hollow cyan reticles in each `night_query.jpg` (`960 x 768`) are:

- `scene_01/night_query.jpg`: `P1 = [775, 108]`, `P2 = [185, 660]`, `P3 = [491, 210]`
- `scene_02/night_query.jpg`: `P1 = [246, 180]`, `P2 = [713, 154]`, `P3 = [469, 615]`
- `scene_03/night_query.jpg`: `P1 = [377, 387]`, `P2 = [374, 561]`, `P3 = [598, 208]`

## Task

For every scene (`scene_01`, `scene_02`, `scene_03`) and every marked junction (`P1`, `P2`, `P3`), determine the exact pixel coordinates `[x, y]` of that **same physical junction** in the corresponding `scene_XX/day_map.jpg` (`1400 x 1400` px; `0.0 <= x <= 1400.0`, `0.0 <= y <= 1400.0`, origin `(0, 0)` at top-left, `+x` right, `+y` down). All 9 ground-truth locations lie strictly inside their respective `day_map.jpg` images.

## Output Format

Write a single UTF-8 JSON file to `/workspace/answer.json` with exact structure (placeholder numbers shown below):

```json
{
  "landmarks": {
    "scene_01": {
      "P1": [100.0, 200.0],
      "P2": [300.0, 400.0],
      "P3": [500.0, 600.0]
    },
    "scene_02": {
      "P1": [150.0, 250.0],
      "P2": [350.0, 450.0],
      "P3": [550.0, 650.0]
    },
    "scene_03": {
      "P1": [200.0, 300.0],
      "P2": [400.0, 500.0],
      "P3": [600.0, 700.0]
    }
  }
}
```

### Schema & Grading Rules

- The root JSON object must have the sole key `"landmarks"`, containing exact keys `"scene_01"`, `"scene_02"`, and `"scene_03"`.
- Each scene object must have exact keys `"P1"`, `"P2"`, and `"P3"`, each mapped to a 2-element JSON array `[x, y]` of finite numbers within `[0.0, 1400.0]`.
- No extra keys, duplicate keys, booleans, `null`, `NaN`, or `Infinity` are permitted.
- **Pass Criterion (Binary `{0, 1}`):** Reward is `1` if and only if **all 9 landmarks** have Euclidean pixel error `<= 25.0 px` (inclusive) AND the **mean Euclidean error across all 9 landmarks** is `<= 15.0 px` (inclusive); otherwise reward is `0`.
