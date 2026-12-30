# Where did the surveyor stand?

The eight photos in `/workspace/` were taken at eye level at different sites in rural Spain. The folder also contains twenty aerial images.

| File | Content |
| :--- | :--- |
| `P01.jpg` … `P08.jpg` | ground photos, 1600 × 1120 px |
| `A01.jpg` … `A20.jpg` | aerial images seen straight from above, 2000 × 2000 px, 0.25 m per pixel (500 m × 500 m) |

Every photo was taken inside the area of exactly one of the aerial images, and no two photos belong to the same one.
The aerial images are in random order, and some of them show none of the eight places.
Each aerial image has been turned by its own random angle, so "up" is not north.
The surveyor stood at least 400 px (100 m) from every edge of the aerial image.
The photos and aerial images were taken years apart. Grass and crops may change with the seasons, while trees, rocks, walls and tracks mostly stay in place.

The camera was held about 1.5 m above the ground, without sideways tilt, and pointed slightly downwards.
For an object near the horizon in column `c`, the angle from the viewing direction is about `atan((c - 800) / 1300)` radians, positive to the right. The horizontal field of view is about 63°.
The ground is not flat, so the row of an object does not give its distance.

## Task

For each photo, identify the aerial image, the camera position and the viewing direction.

- `aerial`: name of the aerial image, `"A01"` … `"A20"`.
- `x`, `y`: camera position in that aerial image, in pixels. The origin is the top-left corner, `x` grows to the right and `y` grows downwards; both lie in [0, 2000).
- `heading`: direction of the middle column of the photo, in degrees clockwise from the "up" direction of the aerial image (0 = up, 90 = right, 180 = down, 270 = left), in [0, 360).

Write `/workspace/answer.json` (UTF-8, at most 200,000 bytes) as one JSON object with exactly the eight keys `"P01"` … `"P08"`. Use this format for each entry.

```text
"P01": {"aerial": "<name>", "x": <number>, "y": <number>, "heading": <number>}
```

Each entry must contain exactly those four keys. Use finite JSON numbers for `x`, `y` and `heading`. Duplicate keys invalidate the answer.

## Scoring

The reference position is the surveyor's GPS location. The reference heading is the survey's nominal direction adjusted for the rotation of the aerial image.

For each photo, the aerial image must be correct, the straight-line position error at most 64 px (16 m) and the heading error at most 12° along the shorter arc. Score 1 if all eight photos pass, otherwise 0.
