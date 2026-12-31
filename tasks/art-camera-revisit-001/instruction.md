## Task

A handheld camera passes a desk twice. Audit how closely the two passes covered the same **camera positions** in `/workspace/input.mp4`. The camera can point in different directions when passing the same spot.

## Inputs

`/workspace/input.mp4`

The counter uses one-based frame numbers throughout the video. For each anchor in the table, search every frame of the opposite pass. Treat anchors independently.

| Anchor frames | Search frames, inclusive |
| --- | --- |
| 10, 25, 40, 55, 73 | 101–180 |
| 124, 142, 154, 163, 172 | 1–100 |

## Requirements

For each anchor, report three values.

- `frame` is the frame in the opposite pass whose camera center comes closest to the anchor camera center in three dimensions.
- `covered` is `true` if **any** frame in the opposite pass comes within 18 cm of the anchor camera center, including exactly 18 cm. Otherwise use `false`.
- `offset_cm` is the displacement **from the anchor camera center to the camera center at your chosen frame** in centimeters. Use the anchor camera’s axes in the order [right, down, forward]. Forward points along the viewing direction at the anchor. Report the displacement even for an uncovered anchor.

For scale, the camera centers at frames 13 and 88 are 90.49 cm apart in a straight line. The scene occupies the top 528 × 480 pixels, and the strip below the scene is a frame counter. No camera intrinsics (focal length or principal point) or depth maps are provided.

## Output Format

Write a single JSON object to `/workspace/answer.json`. Under `visits`, use the ten anchor frame numbers as decimal string keys without leading zeros. Each entry must contain exactly the fields shown in this format example. The example uses a fictitious anchor.

```json
{
  "visits": {
    "30": {"frame": 120, "covered": false, "offset_cm": [4.5, -18, 10]}
  }
}
```

Use integer frame numbers, JSON booleans and finite numeric components between −1000 and 1000 cm. Submit all ten anchors and no other keys.

## Scoring

To pass, all ten coverage decisions must be correct. At every anchor the actual separation at your chosen frame may exceed the minimum separation by at most 1.5 cm. Your displacement vector must be within 5 cm by Euclidean distance of the measured displacement to **that chosen frame**.
