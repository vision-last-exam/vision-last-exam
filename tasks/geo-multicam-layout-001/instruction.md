## Task

Determine the exact **1-to-1 bijective correspondence** between the 6 DSLR photographs (`photo_01` .. `photo_06`) and the 6 camera station pins (`P1` .. `P6`).

## Inputs

You are given **6 uncalibrated real-world indoor DSLR photographs** taken inside a single office room, together with an **unlabeled orthographic 2D architectural floor plan** derived from a terrestrial laser scan of the same room:

- Floor plan with 6 marked camera stations and viewing-direction arrows (`P1` through `P6`):
  - `/workspace/floorplan.png`
- 6 shuffled undistorted DSLR photographs:
  - `/workspace/photos/photo_01.jpg`
  - `/workspace/photos/photo_02.jpg`
  - `/workspace/photos/photo_03.jpg`
  - `/workspace/photos/photo_04.jpg`
  - `/workspace/photos/photo_05.jpg`
  - `/workspace/photos/photo_06.jpg`

On `/workspace/floorplan.png`, dark charcoal lines denote vertical walls/partitions and structural boundaries, medium gray regions denote desks/tables/seating and mid-height furniture, and light gray denotes open walkable floor area. Each red circle (`P1`..`P6`) marks the exact 2D floor-plan position of one camera station, and the red arrow emanating from that circle indicates the camera's horizontal optical viewing axis (forward direction).

## Requirements

- `"mapping"` must be a JSON object with exact keys `photo_01` .. `photo_06`.
- The values must be a **bijection** (exact permutation) of `P1` .. `P6` (each pin assigned to exactly one photo, with no duplicates or omissions).

## Output Format

Write your final answer to `/workspace/answer.json` in the following JSON format:

```json
{
  "mapping": {
    "photo_01": "P1",
    "photo_02": "P2",
    "photo_03": "P3",
    "photo_04": "P4",
    "photo_05": "P5",
    "photo_06": "P6"
  }
}
```

## Scoring

Reward is strict binary `{0, 1}`:
- `1` if and only if `"mapping"` is a valid bijection and **all 6/6** photo-to-pin assignments match the laser-calibrated ground-truth camera extrinsics (random permutation probability $= 1 / 6! = 0.139\%$).
- `0` otherwise.
