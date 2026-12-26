# Relay-wall occupancy

Adapted from [NLOS-Track, version 1](https://www.kaggle.com/datasets/againstentropy1/nlos-track) by AgainstEntropy1, the dataset for [Propagate And Calibrate](https://againstentropy.github.io/NLOS-Track/) (CVPR 2023). The adapted video and derived labels are shared under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) for noncommercial use only.

## Input

The five real-shot windows numbered 0000 through 0004 come from the same recording. Each contains 250 wall frames in `video_128.npy`. The first 130 frames and positions of each subsequent window match the previous window's last 130 exactly. Keeping the first window and the last 120 frames of each remaining window gives 730 distinct frames. The silent, lossless RGB video plays at 25 fps. Its bottom 16 rows show a position gauge through frame 250 and are constant thereafter.

## Ground truth

Use the first column of `route` in the corresponding overhead-camera `route.mat` files. Remove overlaps in the same way as for the images. The first 250 values drive the calibration marker. For the remaining 480 values, count positions greater than or equal to 0.5 in eight consecutive groups of 60. Moving the threshold to 0.49 or 0.51 changes any count by at most two. The verifier allows an error of five frames per group.

## Reference solution

The reference solution computes the occupancy counts from the held-out overhead coordinates in `solution/overhead_u.json`. These coordinates are excluded from the solver image. A separate attempt to infer the counts from the wall alone is included in `authoring/wall_baseline.py`. It did not meet the five-frame tolerance in all windows. Recoverability at that precision remains an open question.
