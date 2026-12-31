# Find the same points on the return trip

A walking robot photographed four rock piles on the way out and back along a mountain path. Eight points are marked on stones in the outbound photos. Find the same points in the return photos.

- `/workspace/P1.jpg` to `/workspace/P4.jpg` were taken on the way out.
- `/workspace/B1.jpg` to `/workspace/B4.jpg` were taken on the way back. B1 shows the same pile as P1, B2 the same pile as P2, and so on.

The stones stayed in place. Piles 1 and 2 were on the robot's left on the way out and on its right on the way back. Piles 3 and 4 were on its right, then on its left. The camera positions in each pair are about 6 m apart. The optical axes differ by about 106–113°. The stone surface at every marked point is visible in both photos.

All photos are 1200 × 800 px and come from the same camera. Lens distortion has been removed. The crops are off-centre, so the principal point varies across the photos.

| Target | Photo | Marked point (x, y) | Find it in |
|---|---|---|---|
| T01 | P1 | (1126, 404) | B1 |
| T02 | P1 | (1117, 491) | B1 |
| T03 | P2 | (770, 548) | B2 |
| T04 | P2 | (840, 474) | B2 |
| T05 | P3 | (388, 464) | B3 |
| T06 | P3 | (548, 404) | B3 |
| T07 | P4 | (202, 616) | B4 |
| T08 | P4 | (318, 598) | B4 |

## Answer

Write one JSON object to `/workspace/answer.json` (UTF-8, at most 200,000 bytes). Use the keys `T01` through `T08`, once each. Each entry follows this pattern.

```text
"T01": {"x": <number>, "y": <number>}
```

Give the position of the marked surface point in the B photo. The top-left pixel centre is (0, 0). The x-axis points right and the y-axis down. Both coordinates must be finite numbers, with 0 ≤ x < 1200 and 0 ≤ y < 800. No extra or duplicate keys.

## Scoring

A point counts if it lies within 5 cm of the marked surface point. Distances are measured in the B photo and converted at the depth of that point, so 5 cm is about 18 to 47 px.

Score 1 if all eight points count, otherwise 0.
