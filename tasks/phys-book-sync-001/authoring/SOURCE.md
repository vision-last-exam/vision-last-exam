# Acquisition and review notes

[HO-Cap](https://irvlutd.github.io/HOCap/) subject 6, sequence
`20231025_111357`, object `G06_1`. See [NOTICE](../NOTICE) for attribution
and CC BY 4.0 licensing. The participant's face is outside the crops. The
illustrations on the book cover are part of the scene.

## Source timeline

Each output frame k, indexed from zero, comes from source frame start + 3k
for k in 0 through 9. HO-Cap uses synchronized cameras at 30 fps. These
are fixed crops of actual colour frames. The two cameras use the same
time base. No overlay, artificial tracker, audio or source timestamps were
added. Each clip has its own zero-based MP4 timeline.

| Camera | Serial | Crop origin (x, y) | Clip 1 start | Clip 2 start | Clip 3 start |
|---|---|---|---:|---:|---:|
| A | 105322251564 | (129, 54) | 2198 | 1972 | 2054 |
| B | 108222250342 | (105, 24) | 2240 | 2054 | 2276 |

Only A3 and B2 share a start. Both run from frame 2054 through 2081.
The ground truth comes from these source indices, independently of any
motion estimate or hand-labelled feature.

- [Images, fixed revision](https://huggingface.co/datasets/pablovela5620/hocap-original/tree/d9a562638bc4eda48451ce1211385371bbd17be0). Read
  `subject_6/20231025_111357/<serial>/color_<frame>.jpg` in `subject_6.zip`,
  with six digits per frame number. Check the archive CRC, decode BGR with
  OpenCV, crop 448 by 360 pixels, and encode the ten frames at 10 fps with
  FFmpeg 7.1, libx264, CRF 14, fast preset, two threads, yuv420p,
  `-map_metadata -1 -an -movflags +faststart`.
- [Calibration, fixed revision](https://huggingface.co/datasets/JWRoboticsVision/HO-Cap-Dataset/tree/2b24836d5e51ad39e56ed4db3fc0c166e755332e).
  Use the colour intrinsics from `calibration.tar`, subtract the crop
  origin from the principal point, then multiply K by the first three
  rows of `inverse(T_camera) @ T_tag_1` from `extrinsics_20231014.yaml`.
  Multiply each resulting projection matrix by one million and round
  to integers. Both matrices are supplied to the solver.

## Independent geometric check

Run `python3 authoring/verify.py` from the task directory. This reviewer
check uses manually read pixel locations from frames 1, 5 and 10, numbered
from one. The centres refer to the approximate physical middle of the
book, including when it is nearly edge-on. For the spine, use the two
ends of the narrow printed strip and allow both endpoint assignments.

Given an observed pixel (u, v) and a projection matrix with rows p, q, r,
a compatible homogeneous world point lies in the null space of the two
rows p − ur and q − vr. Stack those rows from both cameras. The resulting
4 by 4 determinant must vanish. It is affine separately in each of the
four pixel coordinates. If the determinant has the same strict sign at
all 16 corners of the two pixel boxes, no point can satisfy both views.

With a tolerance of ±12 pixels per axis, these are example contradictions.

| Pair | Frame | Feature |
|---|---:|---|
| A1+B1 | 10 | Spine, either endpoint order |
| A1+B2 | 10 | Spine, either endpoint order |
| A1+B3 | 10 | Centre |
| A2+B1 | 1 | Centre |
| A2+B2 | 1 | Centre |
| A2+B3 | 10 | Centre |
| A3+B1 | 1 | Spine, either endpoint order |
| A3+B3 | 10 | Centre |

For example, the tip near (349, 55) in A1 at frame 10 is incompatible
with both tips near (291, 61) and (277, 168) in B2. The centre alone
does not eliminate this alternative at that tolerance.

This is conditional evidence. The tolerance is an authoring assumption
covering manual localization and projection errors. A post-hoc check
against the reconstructed object poses gave maximum per-axis residuals
below 8 pixels for the centres and 5 pixels for the spine endpoints in
these observations. The pose estimates are not independent physical
measurements. The weakest rejection, A2+B3, fails the centre test if the
tolerance is increased to 13 pixels. Passing a necessary epipolar test
does not establish synchronization on its own.

## Reference solution and limitations

The executable oracle uses the clips and camera matrices only. It computes
dense optical flow and compares the distributions of motion over epipolar
planes across the nine transitions. This ranking works on these assets.
It is a heuristic, sensitive to the flow parameters. The selected clips
were screened against simpler baselines during development. The answer
space has nine choices, so chance success is 1/9. No frontier-agent
difficulty claim is made.

Run `python3 authoring/regression.py` with the environment dependencies on
PATH to exercise both shell entry points in a temporary workspace, including
the missing answer, all nine choices, malformed JSON, duplicate keys, size
limits and a permutation of the input filenames.
