# Follow the old shorelines

The four aerial photographs in `/workspace/`, `A.jpg` through `D.jpg`, show the bare banks of reservoirs at low water. A and D are 3200 × 3200 px at 0.5 m per pixel. B and C are 2667 × 2667 px at 0.6 m per pixel. North is not always up.

While the water fell, its edge paused many times. Each pause left a faint line on the ground: a small step, a row of shrubs or a change of tone. Still water is level, so an old shoreline keeps one height wherever it goes, in and out of every side valley and round every spur. Gullies, slides and sand interrupt the lines. Roads, animal tracks and rock layers are not shorelines.

## Task

Each row gives a point P and the two ends of a straight segment in the indicated photo.

| Shoreline | Point P | Line, low end | Line, high end |
|---|---|---|---|
| A1 | (1272, 1783) | (2377, 1266) | (2294, 1501) |
| A2 | (2532, 1087) | (1398, 373) | (1470, 590) |
| B1 | (275, 1851) | (1143, 2063) | (1294, 1959) |
| C1 | (1276, 1326) | (22, 837) | (393, 878) |
| D1 | (2886, 339) | (2761, 1289) | (2917, 1469) |
| D2 | (2404, 1248) | (1417, 925) | (1448, 1120) |
| D3 | (2937, 808) | (2674, 1565) | (2859, 1699) |

Pixel coordinates start at (0, 0) at the centre of the top-left pixel. The x-axis points right and the y-axis points down.

For each row, find where the shoreline at the elevation of P crosses the segment. The ground generally rises from the low end to the high end. Each segment has one crossing, and the shoreline from P to that crossing stays within the photo. Treat each row separately.

Work from the photographs alone.

## Answer

Write a single UTF-8 JSON object to `/workspace/answer.json` (at most 100,000 bytes). Use each of the seven names exactly once, with no other keys. Each value is a point `[x, y]` in pixels of its photo. Both coordinates must be finite JSON numbers with absolute value below 100,000. Decimals are allowed.

```text
{
  "A1": [<x>, <y>],
  "A2": [<x>, <y>],
  ...
}
```

## Scoring

A point must be at most 10 px from its segment. Its nearest point on the segment must fall in the accepted interval, endpoints included.

The interval comes from an airborne laser survey. The ground is sampled every 0.25 px from the low end, and the interval runs from the first to the last sample within 1.5 m of the elevation of P. Its ends are rounded to 0.1 px.

Score 1 if all seven points are right, otherwise 0.
