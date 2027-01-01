# Recover the mouse path behind a first-person view

Reconstruct the player's two-dimensional mouse displacement over time in four silent first-person clips. Each player also has a separate demonstration with recorded input. Looking left or right, strafing past nearby objects, recoil and a moving weapon can produce different motion in different parts of the image. The reticle can stay near the image center even during large mouse movements.

## Inputs

Read `/workspace/manifest.json`. Each entry in `pairs` groups one calibration stem with the test stems for the **same player**. Files are in `/workspace/`. Every stem has a silent MP4. Only calibration stems have a CSV. No network access is needed.

- Each video is a central 860 × 430 crop played at 30 fps. A calibration video has 120 frames and a test video has 240. Frames are numbered from zero. The two players can have different sensitivities. Use the same conversion for a given player across their clips.
- In a calibration CSV, each row is a game command. `source_s` and `frame_pts_s` are the original aligned command and nearest video frame times in seconds relative to the first command. `frame` is that frame's index. Multiple commands can share a frame. The original frame intervals vary slightly.
- `x` and `y` are cumulative mouse counts, relative to the first command. Right and down are positive. Estimate the same quantities at each requested test frame, relative to that test clip's own first frame. The reference uses the command nearest the original presentation time of each requested frame. No within-frame motion is requested.

## Submission

Write one regular UTF-8 JSON file, `/workspace/answer.json`, at most 262144 bytes. Its object keys must be exactly the four test stems in the manifest, without extensions. No duplicate keys, additional fields or calibration tracks. Each value must be a list of 40 pairs in the exact order of `frames` (frame 0, then every sixth frame through 234). Each pair is `[<x>, <y>]`, with two finite JSON numbers of absolute value at most 1000000. Booleans and strings do not count. The first pair in each list must equal `[0, 0]`.

## Scoring

For predictions P and reference Q, flatten all coordinate pairs of a single clip and compute agreement

`S(P,Q) = 2 sum(P_i Q_i) / (sum(P_i²) + sum(Q_i²))`.

When the denominator is zero, use 1. Compute a position score on all 40 pairs, then a motion score by applying the same formula to the 39 successive vector differences. No time shift, offset or scale is fitted by the grader. Each clip has equal weight.

Horizontal turns can dominate the two-dimensional scores. Also compute the same two scores on the y coordinates alone for each clip, then average each over clips.

The reward is 1 when all of the following conditions hold.

- Every clip has strictly positive two-dimensional position agreement.
- Mean two-dimensional position agreement is at least 0.80 and mean two-dimensional motion agreement is at least 0.65.
- Mean vertical position agreement and mean vertical motion agreement are both strictly positive.

Otherwise the reward is 0. Scores are compared without rounding. Missing or invalid submissions earn 0.
