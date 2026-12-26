# Spacecraft attitude from partial event-camera readouts

An optical rendezvous test used three physical spacecraft models on rotating mounts under a directional lamp. Each of the 54 shuffled exposures shows one model in one of six mounting profiles. Identify its profile and locate **all** its body landmarks on the full camera canvas, including landmarks outside the recorded strip or hidden by the body.

## Data and coordinates

`/workspace/000.png` through `/workspace/053.png` are 592 × 144 monochrome event images. Gray level 128 is neutral. Lighter and darker values represent opposite event polarities. Each file contains one contiguous strip of an undistorted 592 × 560 canvas at native resolution. Pixel centers have integer coordinates, starting at (0, 0) in the upper left, with x rightward and y downward.

`/workspace/calibration.json` supplies the following arrays, all indexed from zero.

- `canvas` gives full width and height. Pixel (x, y) of strip i is at (x, y + `top[i]`) on the canvas. `camera` is the 3 × 3 intrinsic matrix for that canvas. Camera axes point right, down and forward.
- Each entry in `models` contains an approximate surface point cloud in `points` and an ordered list of 3D body coordinates in `landmarks`. Both use the same body frame and length unit.
- Each entry in `fixtures` defines a profile. `model` indexes the corresponding body. `depth` is the nominal camera z coordinate of the body origin in model units. `normal` is the approximate direction of camera +z expressed in body coordinates, i.e. the third row of the body-to-camera rotation, averaged over the mounting profile and rounded. Tilt can vary within a profile. Rotation about the optical axis and lateral position vary between exposures.

## Submission

Write a regular, non-symlink UTF-8 JSON file at `/workspace/answer.json`, at most 262144 bytes. Use this structure, repeating the frame object and coordinate pair as required.

```json
{"frames":[{"profile":<int>,"xy":[[<int>,<int>], ...]}, ...]}
```

The `frames` list must contain exactly 54 objects in filename order. `profile` is the fixture index from 0 through 5. `xy` lists full-canvas [x, y] pixel coordinates in the corresponding model's landmark order. Profiles 0 through 3 require 18 pairs each and profiles 4 and 5 require 26. Each x must be in [0, 591] and each y in [0, 559]. Use JSON integers only. Booleans, fractional or exponent notation, duplicate keys, missing or extra fields and nonstandard numeric values are invalid.

## Scoring

The references are the publisher's landmark projections from manually aligned poses, rounded to the nearest pixel with ties to even. For each landmark let d² be the sum of squared x and y errors in pixels. Reward is 1 exactly when the submission is valid and **every** frame has the correct profile, a mean d² of at most 16 (RMS distance at most 4 pixels), and a maximum d² of at most 64 (distance at most 8 pixels). Both limits are inclusive. Otherwise reward is 0.
