## Task

For each of the 6 frames, find the highest and lowest water levels among the 8 gauges in the wave tank and calculate **the difference in millimeters (highest minus lowest)**. Select the frame with the **largest difference**. Choose the earliest frame in a tie. Report the frame number, both gauge IDs (highest first), and the calculated difference.

## Inputs

Use only `/workspace/frames/frame_00.tiff` through `frame_05.tiff` (6 consecutive raw polarization images, 2448×2048, 8-bit, 32 fps) and `/workspace/calibration.json` (geometry, channels, reference angles and sampling).

In the horizontal plane of the tank, x measures position along the wave propagation axis and R measures position perpendicular to that axis, both in centimeters. Assume equal water levels at fixed x. Each row gives the gap to the next gauge and the two endpoints of the observation line in pixels (u right, v down from top left).

| Gauge | x (cm) | Gap (cm) | R = 120 cm | R = 158 cm |
|---:|---:|---:|---:|---:|
| 1 | 286.35 | 9.50 | (694.6, 403.7) | (1104.8, 421.9) |
| 2 | 276.85 | 13.15 | (657.5, 461.4) | (1075.7, 482.2) |
| 3 | 263.70 | 11.75 | (603.4, 545.6) | (1033.2, 570.2) |
| 4 | 251.95 | 12.00 | (552.2, 625.4) | (992.8, 653.8) |
| 5 | 239.95 | 12.40 | (496.7, 711.8) | (948.9, 744.5) |
| 6 | 227.55 | 11.70 | (435.8, 806.8) | (900.7, 844.5) |
| 7 | 215.85 | 12.30 | (374.5, 902.1) | (852.0, 945.1) |
| 8 | 203.55 | — | (305.9, 1009.0) | (797.4, 1058.3) |

## Requirements

Brightness alone is unreliable. Keep the four channels in each 2×2 mosaic cell separate. For small slopes, `atan2(q-r, s-p)` above its reference indicates rising water toward increasing x.

## Output Format

Write a single UTF-8 JSON object to `/workspace/answer.json` as a regular file of at most 16 KiB. Use each key exactly once, include no other keys, and give distinct IDs for the highest and lowest gauges.

```json
{
  "frame": <integer 0-5>,
  "highest_point": <integer 1-8>,
  "lowest_point": <integer 1-8>,
  "height_difference_mm": <finite nonnegative number>
}
```

## Scoring

Each gauge level is the mean of four readings per frame. To pass, identify the highest and lowest gauges in the winning frame in the correct order. The frame number must be **exact**, and the absolute error in that frame's water level difference must not exceed **1.00 mm**.
