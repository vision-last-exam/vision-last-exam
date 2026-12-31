# Outline the ground that drains to each gauge

The five aerial photographs in `/workspace/`, `A.jpg` through `E.jpg`, show bare, dissected hills. Each is 2500 × 2500 px at 1 m per pixel and has been rotated by an unknown angle.

## Task

The table gives the locations of eight virtual stream gauges. The letter identifies the photo.

| Gauge | Position (x, y) |
|---|---|
| A1 | (51, 499) |
| A2 | (663, 171) |
| B1 | (473, 438) |
| B2 | (2213, 656) |
| C1 | (2338, 345) |
| C2 | (323, 758) |
| D1 | (1908, 2078) |
| E1 | (1613, 1885) |

Pixel coordinates start at (0, 0) at the centre of the top-left pixel. The x-axis points right and the y-axis points down.

Outline the land whose surface runoff passes each gauge. Water entering the channel downstream of a gauge misses it. Channels may be dry. Treat small depressions as filled and roads as no barrier to flow. Each catchment lies within its photo. Catchments in the same photo may share a divide but drain to different gauges.

## Answer

Write a single UTF-8 JSON object to `/workspace/answer.json` (at most 1,000,000 bytes). Use each of the eight gauge names exactly once, with no other keys. Each value is an outline of 3 to 1000 points `[x, y]` in boundary order. Both coordinates must be finite JSON numbers in [0, 2500). The last point connects to the first.

```text
{
  "A1": [[<x>, <y>], [<x>, <y>], ...],
  "A2": [...],
  ...
}
```

## Scoring

The reference uses a 2 m elevation grid. Among cells intersecting a 12 m radius around each gauge, the cell with the largest upstream area is the outlet.

Compare the submitted and reference outlines on a 5 m grid (2, 7, …, 2497 on each axis). A sample is wrong if it lies inside exactly one outline. A sample is inside if an odd number of edges cross its row strictly to its right. Count the lower y value of an edge but exclude the higher one.

Centre a 60 m radius disc on each grid point. Of the 441 grid points in or on each disc, at most 220 may be wrong. Points beyond the photo count as correct.

Score 1 if all eight outlines pass, otherwise 0.
