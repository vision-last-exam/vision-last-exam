## Task

Match the motion of a rover wheel to its instrument records.

## Inputs

Each of 30 clips shows the same instrumented wheel driving through loose soil. The camera moves with the carriage. The test rig logged carriage travel with a string potentiometer and wheel rotation with an inertial sensor. The records and clips have been shuffled separately.

`/workspace/input.mp4` contains 360 frames at 6 fps. Clip 1 is frames 0 through 11, clip 2 is frames 12 through 23, and so on. Within each clip, number the frames 0 through 11 in presentation order. The checkpoints span about two to five seconds per clip. Sampling was irregular. Some intermediate images are out of acquisition order. Keep them in the file's presentation order and allow signed motion.

Each row gives cumulative travel (mm) at frames 4, 8 and 11, followed by rotation (degrees) at frame 11, all relative to frame 0. The table uses the UTC milliseconds displayed on the corresponding source images as its sampling convention. All four checkpoints in each clip advance on that clock. The playback rate does not determine elapsed test time.

| Record | Travel at 4 (mm) | Travel at 8 (mm) | Travel at 11 (mm) | Rotation at 11 (deg) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 17.35 | 21.81 | 51.73 | 32.88 |
| 2 | 11.11 | 15.70 | 15.28 | 33.11 |
| 3 | 37.16 | 77.80 | 96.82 | 38.77 |
| 4 | 67.21 | 98.75 | 99.14 | 41.70 |
| 5 | 2.29 | 4.45 | 4.86 | 20.93 |
| 6 | 23.49 | 78.72 | 152.56 | 48.44 |
| 7 | 6.49 | 9.48 | 33.25 | 38.77 |
| 8 | 12.77 | 34.19 | 75.94 | 37.54 |
| 9 | 5.33 | 12.07 | 19.01 | 15.83 |
| 10 | 15.88 | 55.08 | 92.23 | 42.70 |
| 11 | 2.81 | 11.81 | 13.22 | 16.66 |
| 12 | 5.24 | 15.81 | 38.74 | 38.93 |
| 13 | 44.22 | 79.01 | 102.94 | 26.28 |
| 14 | 31.96 | 60.60 | 79.60 | 27.91 |
| 15 | 16.23 | 25.70 | 51.38 | 29.07 |
| 16 | 1.33 | 6.93 | 10.30 | 29.64 |
| 17 | 38.24 | 62.98 | 72.03 | 35.55 |
| 18 | 42.72 | 51.70 | 53.99 | 35.69 |
| 19 | 3.00 | 8.11 | 13.65 | 34.74 |
| 20 | 51.61 | 123.67 | 160.92 | 37.92 |
| 21 | 2.85 | 11.63 | 43.75 | 36.94 |
| 22 | 9.17 | 12.99 | 14.04 | 27.28 |
| 23 | 3.79 | 3.06 | 5.35 | 26.56 |
| 24 | 4.09 | 29.00 | 57.62 | 37.52 |
| 25 | 46.62 | 105.46 | 149.16 | 39.59 |
| 26 | 17.85 | 35.62 | 64.84 | 19.53 |
| 27 | 24.09 | 38.61 | 82.37 | 33.27 |
| 28 | 18.10 | 36.75 | 51.33 | 18.31 |
| 29 | 22.81 | 58.60 | 71.04 | 19.46 |
| 30 | 3.82 | 7.87 | 9.63 | 31.01 |

## Requirements

For these runs, use an effective wheel radius of 260 mm. Slip distance in millimeters is the difference between the distance implied by rolling and the actual carriage travel, `260 × rotation in radians − travel in mm`. The sensors have measurement noise, and soil close to the wheel can move. Several runs have similar total motion but different histories of slipping.

## Output Format

Use only the video and information provided here. Write `/workspace/answer.json` as an object with a single field named `records`. Its value must be a list of 30 integers in clip order. Put the record number for clip 1 first, followed by the record number for clip 2, and so on. Use each integer from 1 through 30 exactly once.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "records": [<int>, <int>, "... (30 integers)"]
}
```

## Scoring

All 30 matches must be correct to pass.
