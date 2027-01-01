# Draw two walks hidden from the camera

In each silent recording, one person moves outside the camera's field of view. Recover their path from the wall recording and the four overhead fixes. Submit one drawing per walk.

| Recording | Drawing |
|---|---|
| `/workspace/walk_a.mp4` | `/workspace/walk_a.png` |
| `/workspace/walk_b.mp4` | `/workspace/walk_b.png` |

The first 250 frames show the walk at 25 fps. A large mint dot marks a known position at frames 0, 83, 166 and 249. Smaller gray dots retain earlier fixes. The last six seconds show the color legend. Use the 1.60 m square on the right as the full drawing area, with the same orientation. Its center is the origin, right and down are positive. A fix at image pixel (u,v) has coordinates ((u−930)/320, (v−368)/320) in meters.

## Drawing

Use a single 1024 × 1024 RGB PNG per walk (at most 8 MiB each). Use a white background without margins. Connect the four fixes and nine estimated positions in chronological order with a thin gray polyline. Draw the colored dots last, one filled circle of radius 7 pixels per whole second from 1 to 9. Keep all circles distinct and fully inside the image. Use these RGB colors in time order.

```
(254,146,39)  (253,253,40)  (145,253,37)
(39,254,38)   (39,253,147)  (39,253,254)
(38,145,253)  (40,39,253)   (147,38,253)
```

Only the dot centers are scored. The polyline is for viewing. Pixels with channel range above 30 must match one legend color within 20 levels per channel. For each color the grader takes the mean column and row of its pixels. It accepts 120–220 pixels, all within 10 pixels of their mean. A center (x,y) maps to ((x/1023−0.5)×1.60, (y/1023−0.5)×1.60) meters. The top left pixel is (0,0).

## Scoring

Each walk has three legs. The four fixes at frames 0, 83, 166 and 249 are the boundaries. Within each leg use the start fix, three unknown positions in time order (seconds 1–3, 4–6 or 7–9), and the end fix. These five points define four steps and three turns. Use the same known fixes for prediction P, overhead measurements G and straight baseline B. B interpolates linearly in time between fixes using the actual frame times at 25 fps.

Each leg must meet all three conditions.

1. Shape. Form a vector of the ten Euclidean distances between all pairs of the five points in chronological pair order. The Euclidean distance from the vector for P to that for G must be strictly smaller than the distance from B to G.
2. Direction. For each of the four steps, the unsigned angle between predicted and measured displacements must be strictly less than 45 degrees. Equivalently their dot product must exceed the absolute 2D cross product. Zero steps fail.
3. Turns. Compute each signed change in heading from consecutive steps using atan2(y,x), wrapping differences to [−π,π]. For each turn take the absolute wrapped difference between predicted and measured turns. Add the two adjacent predicted steps' angular uncertainty bounds and cap the sum at π. For a predicted step of length L meters the bound is asin(r/L) if L > r and π otherwise, where r is the number of non-fix endpoints of the step times sqrt(2) × 0.8/1023 meters (half a pixel per axis). The sum of squares of the three resulting errors must be strictly smaller than the sum of squares of the three measured turns, the error of a zero-turn baseline.

No rounding before comparison. Ties fail. All six legs must pass for reward 1. Otherwise reward is 0, including missing or invalid drawings.
