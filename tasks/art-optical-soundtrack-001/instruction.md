# Measure the string positions on a real African lyre

`/workspace/lyre_strings.png` is a real 1600×1600 lossless crop of a historical Ugandan lyre (wood, reptile skin, pelt, cloth, and natural-fiber strings). The strings are taut light-colored cords running downward from the wrapped crossbar against a dark background.

Consider the horizontal scanline **y = 900** in this 1600×1600 image (origin top-left; y increases downward). Find every visible lyre string that crosses that scanline, excluding the wooden side frames.

Write `/workspace/answer.json`:

```json
{
  "count": <integer>,
  "x_coords": [<x1>, <x2>, ...]
}
```

Rules:

- `count` must equal the number of entries in `x_coords`.
- Each entry is the approximate x-coordinate (pixels) where one string intersects the line y = 900.
- List `x_coords` from left to right (increasing x).
- Include only strings; do not include the wooden side posts/frame, knots, or background.
- Use integers or finite numbers; no extra top-level keys.
- Matching uses a ±18 pixel x-coordinate tolerance; every string must be represented exactly once.
