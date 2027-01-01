# Video-only odometry solvability audit

## Finding

**The missing solvability evidence is not established.** This audit implements an actual image-to-planar-path-to-map pipeline. It does not recover the correct joint assignment. Positive separation of the original measured source trajectory from distractors remains a map-construction sanity check, not evidence that the distributed monocular video permits sufficiently accurate recovery. Failure of this particular estimator also does **not** prove that the task is intrinsically unsolvable.

## Inputs and independence

The solver reads only extracted images and the eight distributed map PNGs. No source poses, GNSS, CAN, IMU, GT paths, answer keys, or external media enter its estimation or scoring code. The auditor read the authoring description and GT mapping for validation; this is consequently an independent computational reconstruction, **not a blind human/model trial**. `summarize.py` contains the GT map IDs solely to compare completed outputs. It is not called by the estimator.

The input is decoded sequentially with OpenCV. All 3,660 frames decode; every fourth frame is saved, yielding 915 images at 5 Hz. This avoids approximate keyframe seek behavior entirely. Drive ranges derive from the one-second title cards and sixty-second segments: starts 1, 62, 123 seconds. The final estimator transition is 0.2 seconds short of each segment end because the extraction cadence is 0.2 seconds.

## Implemented inference

`solve_video.py` detects SIFT correspondences between adjacent samples in the lower road region (56–85% image height, 8–92% width). A pinhole inverse ground projection maps matched pixels to a plane in camera-height units; a robust partial affine fit selects putative ground correspondences, followed by an SO(2) rigid fit. Camera displacement and yaw are integrated in a fixed two-dimensional coordinate frame. Failed/rejected fits hold position, so their presence is explicitly counted rather than concealed.

The planar trace is uniformly resampled by arc length, centered, and scaled to unit RMS radius. Map pixels are converted from image `(x,y)` to Cartesian `(x,-y)`, likewise centered and scaled. Rotation-only bidirectional nearest-neighbor Chamfer distance selects a map; reflection is prohibited. Eight-permute-three enumeration additionally enforces distinct map IDs.

Camera focal length and horizon are **not supplied in the task**. The dense experiment fixes focal length at 1.1 image widths and tests horizon at 0.40, 0.44, 0.48 image heights. Flat ground, fixed camera pitch, static features, and constant camera height are modeling assumptions, not verified input facts. A similarity fit used for inlier selection can admit non-ground correspondences; many fits passing its internal threshold do not establish calibrated physical accuracy.

## Measured results

The dense estimates have high transition coverage but incorrect geometry. Out of 299 adjacent pairs per drive, accepted fits range 281–288 for Drive 1, 296–297 for Drive 2, and 271–273 for Drive 3. At the central horizon assumption (0.44), individual best maps are 03, 05, 05, with normalized Chamfer margins 0.0814, 0.0452, 0.0881 respectively. The actual maps 07, 08, 06 have costs 0.1815, 0.1665, 0.3646 and do not win.

| Assumed horizon / height | Best distinct assignment, Drives 1/2/3 | Cost | Runner-up | Joint margin |
|---|---|---:|---|---:|
| 0.40 | 03 / 08 / 05 | 0.4183 | 03 / 05 / 08 | 0.00646 |
| 0.44 | 03 / 08 / 05 | 0.3655 | 03 / 05 / 08 | 0.04283 |
| 0.48 | 03 / 05 / 08 | 0.4235 | 03 / 08 / 05 | 0.00119 |

Thus even the discrete output changes under plausible uncalibrated horizon settings. These are **sensitivity ranges, not statistical confidence intervals**. Neither observed residuals nor arbitrary score gaps bound real trajectory error; no justified uncertainty ball around a correct video-derived path, smaller than candidate separation, was obtained. The preliminary 1 Hz experiment accepted only roughly half its transitions and is retained as a failed sparse-sampling diagnostic.

## Reproduction and files

Use Python with NumPy, Pillow, and OpenCV (audit used OpenCV 5.1.0). SciPy is optional; the script includes a NumPy nearest-neighbor fallback. From the repository workspace:

```sh
PY=python3
D=tasks/trans-odometry-track-001/authoring/solvability
A=tasks/trans-odometry-track-001/environment/assets
$PY "$D/extract_dense.py" "$A/input.mp4" "$D/dense"
$PY "$D/solve_video.py" --frames "$D/dense" --assets "$A" --hz 5 --tag rerun_
```

`dense_results_corrected.json` is the authoritative stored dense result; `assignment_summary.json` records joint assignment costs. The current solver has the image-to-Cartesian coordinate correction applied directly and uses the same 100 path points and approximately 240 map pixels as the stored corrected result. Earlier uncorrected diagnostics and raw JPEG caches are omitted from this submission. `extract_dense.py` regenerates the JPEGs from the distributed video. Running with `--tag rerun_` writes `rerun_results.json`; use `python3 "$D/summarize.py" rerun_results.json` to recompute joint assignments. The summarizer reads GT IDs only to validate completed estimates and is not called by the solver.

The experiment supplies reproducible failure evidence and identifies missing calibration/error-control work. It does not justify upgrading the task's draft solvability argument to a verified unique inverse. A successful future audit must reconstruct the three paths from the video, validate a physical error bound, and show that every competing distinct map assignment lies outside that bound.
