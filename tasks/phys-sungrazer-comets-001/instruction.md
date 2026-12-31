## Task

**Sun-Approaching Comet Tracking in White-Light Coronagraph Sequences**

Your goal is to detect and track **every persistent sun-approaching comet** present throughout each clip and report its pixel position at three temporal anchors:
- `start`: pixel center `[x, y]` at frame `0`
- `mid`: pixel center `[x, y]` at frame `T // 2` (integer floor division of the clip's frame count `T`)
- `end`: pixel center `[x, y]` at frame `T - 1`

## Inputs

You are given **12 silent monochrome astronomical coronagraph video clips** in `/workspace/` (`clip_01.mp4` through `clip_12.mp4`), each captured by the **NASA/ESA SOHO LASCO C3** white-light coronagraph (`768×768`, 8 fps, 20–22 frames per clip, representing ~18–30 hours of real solar observation per sequence).

Each video shows the extended solar corona surrounding a dark central occulting disk and support pylon (in either standard or 180°-rolled spacecraft orientation). Across the field of view:
- **Hundreds of background stars** drift steadily across the frame due to the Sun's apparent motion along the ecliptic.
- **Cosmic-ray hits and solar energetic particle (SEP) proton-storm snow/streaks** flash randomly on individual frames.
- **Solar coronal streamers and Coronal Mass Ejections (CMEs)** expand radially **outward** away from the central occulting disk.
- **Zero, one, or more persistent sun-approaching comets** (sungrazer or sunskirting comets) traverse the coronagraph field on coherent non-sidereal, **inward-approaching** orbital trajectories from frame `0` through frame `T - 1`.

## Requirements

### What to Include and Exclude

- **Include:** Every compact moving non-sidereal comet that moves coherently **inward toward the central occulting disk** across the clip (present from start to end of the sequence, including faint comets embedded in coronal streamers, dense star fields, or heavy cosmic-ray noise).
- **Exclude:**
  - Coherently drifting background stars.
  - Single-frame cosmic-ray hits, hot pixels, and proton-storm snow/streaks.
  - Outward-expanding coronal streamers, plasma knots, and Coronal Mass Ejections (CMEs).
- If a clip contains **no** persistent sun-approaching comet, report an empty list `[]` for that clip.

### Coordinate Convention

- Pixel coordinates `[x, y]` are measured in the decoded `768×768` video frame with `(0.0, 0.0)` at the top-left corner, `+x` rightward (`0 <= x < 768`), and `+y` downward (`0 <= y < 768`).
- Report finite JSON numbers (integers or decimals; `NaN`/`Infinity` are invalid).

## Output Format

Write your final predictions to `/workspace/answer.json` using the exact JSON schema below:

```json
{
  "clips": {
    "clip_01": [
      {
        "start": [510.5, 140.2],
        "mid": [472.0, 215.8],
        "end": [430.4, 290.1]
      }
    ],
    "clip_02": [],
    "clip_03": [
      {
        "start": [180.0, 520.0],
        "mid": [240.0, 470.0],
        "end": [300.0, 420.0]
      }
    ]
  }
}
```

(Include all 12 keys `"clip_01"` through `"clip_12"` in the `"clips"` object.)

- Top-level JSON must be an object containing only the `"clips"` key.
- `"clips"` must contain all 12 keys `"clip_01"` through `"clip_12"`, with no missing, extra, or duplicate keys.
- Tracks within a clip's array may appear in any order.
- Each track object must contain exact keys `"start"`, `"mid"`, and `"end"`, each mapping to a 2-element `[x, y]` numeric array.

## Scoring

Grading is deterministic, offline, and binary (`1` or `0`):
- Every one of the 12 clips must report the **exact number** of persistent sun-approaching comets (including `[]` on zero-comet clips).
- On every positive clip, predicted tracks are matched one-to-one against reference ground truth; a match is valid if and only if the Euclidean distance at **all three anchors (`start`, `mid`, `end`)** is **≤ 15.0 pixels (inclusive)**.
- Final reward is `1` if and only if **all 12 clips pass**; otherwise `0`.
