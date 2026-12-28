# Where was the fixation target?

A single participant followed a series of screen targets. You have 48 grayscale infrared eye images (400 × 260, PNG). The 12 examples in `/workspace/calib/` have target azimuth and elevation labels in `/workspace/calibration.json`. The same file lists the 36 images in `/workspace/queries/` to decode. Angles are in degrees, with the sign convention shown by the calibration labels.

The crop origins were varied deliberately during preparation. A change in absolute eye position within a frame is **not** a measurement of head motion. Estimate the presented target, not a clinical measurement of the participant's instantaneous gaze.

Write `/workspace/answer.json` as a regular UTF-8 JSON file up to 1 MiB. The only top-level key `queries` must map exactly `q_01` through `q_36` to `[azimuth_deg, elevation_deg]`. Both values must be finite numbers, azimuth in [−30,30] and elevation in [−25,25]. No booleans, duplicate or whitespace-colliding keys, or nonstandard JSON constants.

For each query the error is the Euclidean distance between the predicted and reference angle pairs, in degrees. Reward is 1 if every error is at most 2.5° and the mean of all 36 errors is at most 1.25°, inclusive before rounding. Otherwise reward is 0.
