# The folding rule's missing channels

A person lifts, turns and folds a three-section ruler. The white plate is fixed to the middle section. One outer section carries a clear box and the other carries a black bracket. The middle section's pose log survived. Reconstruct **both missing hinge-angle histories** from seven separate recordings.

Use only the files in `/workspace/`. Work offline. The two quantities are signed rotations of the outer sections **relative to the moving middle section**. An angle measured on the image plane is generally different.

## Files and coordinates

- `R01.mp4` through `R07.mp4` are silent 640 × 368 color clips in recorded frame order. Frame numbers and pixel coordinates start at zero. Frames play at 30 fps. Use the original millisecond times in `takes.json` for timing.
- Each `Rxx_depth.png` is a 16-bit single-channel stack of depth images, one per color frame. Block `i` is rows `92*i` through `92*i+91`, width 160. At block row `r`, column `c`, the value is camera-axis depth Z in millimeters at color pixel `(u,v)=(4*c+1,4*r+1)`. Zero means no return. Each block is the nearest depth exposure to its color frame. The upper left corner is masked.
- In `takes.json`, each recording has `rgb_ms` and `depth_ms` relative to its first color frame. The 3 × 4 matrix `M[i]=[R|t]` is the middle-section pose at the depth exposure, with `X_camera = R X_middle + t` for column vectors in millimeters. Camera axes point right, down and forward. The camera and the ruler can move with respect to each other.
- `rig.json` specifies nominal pinhole intrinsics `K` for the cropped frames. Add `registration_offset_px` to the principal point for the approximate registration between the pose log and the images. Calibration has small residual errors. The middle plate's reflector positions and the two outer marker sets are in millimeters in the middle-section frame.
- For each joint, `origin_mm` lies on the axis and `axis` is the positive right-hand rotation axis. At angle zero, the four outer marker centers are at `marker_zero_mm`. At angle q, a marker with zero position p is at `origin + Rot(axis,q) (p - origin)` in the nominal rigid model. The axes already account for the different mounting directions. Markers may disappear behind a hand, move out of frame or have invalid depth. The tool has some flex. Both angles stay in the interval [−150°, 150°] with no wrapping.

## Which readings to restore

Use each take's `query_frames` list in the order given. For each index `f`, report the mean clear-box hinge angle and the mean black-bracket hinge angle, in degrees. For each hinge the reference is the arithmetic mean of five signed readings at the original **color** timestamps for frames `f-2, f-1, f, f+1, f+2`. These readings are interpolated from separately recorded motion-capture measurements. The seven lists together contain 218 queries. No answer is requested for frames outside the lists.

## Submission

Write one UTF-8 JSON object to `/workspace/answer.json` with exactly the keys `R01` through `R07`. Each value is an array with one two-number array per requested frame, in this order:

```text
[<clear_angle_deg>, <black_angle_deg>]
```

Use finite JSON numbers in [−150,150]. Use ordinary decimal notation with at most 12 places after the decimal point for nonzero values, counting places after expanding any exponent. Duplicate keys, extra or missing entries, strings and booleans fail. Keys are literal and case-sensitive.

Each recording and each hinge are graded separately, giving 14 signals. Within **each** signal, the maximum absolute error must be at most **10°** and the arithmetic mean absolute error must be at most **3.5°**. Differences are ordinary signed-angle differences without circular wrap. Both limits include equality. The reference means are stored to six decimals. No errors are rounded before comparison. All conditions must hold for reward 1. Otherwise the reward is 0.
