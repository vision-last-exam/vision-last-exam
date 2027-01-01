# What the engraving adds

At [C070](../environment/assets/C/T070.png), tracking the contact from one frame to the next leaves **13.16°** of error. Using other views of the same grooves brings it down to **2.32°**. On [E059](../environment/assets/E/T059.png), fitting directly to the initial image instead gives 13.23° of error. The joint fit stays below 2.80° throughout run E.

## Controlled comparison

The three 3D estimates use the same seven calibration examples, masks and surface-normal registration. The adjacent fit composes consecutive rotations. The direct fit uses that chain as an initial guess, then registers each patch to frame 000. The joint fit also uses six evenly spaced views with unknown orientations, weighting each registration by its overlap and residual. Frame 000 is the only fixed orientation.

| Estimate | Inside 8° | Peak | Pooled RMS |
| --- | ---: | ---: | ---: |
| Image-plane flow | 177/446 | 35.02° | 13.95° |
| Adjacent 3D registrations | 389/446 | 13.16° | 4.82° |
| Direct 3D fit to start | 435/446 | 13.23° | 3.01° |
| Joint overlap fit | 446/446 | 6.94° | 2.64° |
| Independent GPT-6.3 Astra xhigh | 446/446 | 5.78° | 2.28° |

The groove highlights change with the local tilt of the skin. Converting color and image position into surface slopes makes the out-of-plane rotation observable even when the outline moves very little. The two limits test different errors. A single bad registration can exceed 8°, while a long stretch of drift can exceed 3° RMS. Five, six and seven overlap views all pass. [Tracking results](tracking.json) give each run separately. [Additional controls](controls.json) cover calibration degree, smoothing and noise.

## Measurements

[TactileTracking](https://huggingface.co/datasets/joehjhuang/TactileTracking) provides independent OptiTrack poses of the fingertip mount with the bead fixed to the bench. The seven frame–slope pairs come from bead0 at 15-frame intervals from 0 through 90. A–F contain all 452 frames of bead1–bead6. Each image retains the measured patch and 12 pixels of context.

The rotation blocks of `true_start_T_currs.npy` give 446 noninitial targets in the starting sensor frame of each run. The verifier uses the shorter angular distance between orientations, accounting for the two equivalent quaternion signs. The release revision and source hashes are in [source.json](source.json). The [NOTICE](../NOTICE) includes the MIT license.

## Independent evaluation

The original GPT-6.3 Astra xhigh run used calibrated surface slopes, groove registration and local curvature. It passed in a fresh context with offline instructions (`web_search = 0`). Its largest error was at B090. The prompt-only answer put 82 frames within 8°. A control using only the frame IDs kept the sensor at identity and put 92 within 8°. Both scored 0. The answers and evaluation details are in [runs.json](runs.json), [visual.json](visual.json), [text.json](text.json) and [metadata.json](metadata.json).

## Reproduction

From the task root, use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/tracking.py
python authoring/reconcile.py PATH_TO_NORMALFLOW_DATASET
```

The first command checks the packaged inputs, grading boundaries and three saved answers. The second measures in-plane flow and a diagnostic regression fitted to labeled frames. The third reconstructs all three 3D estimates from the images before reading the pose labels. Only the last command needs the source directory containing bead0 through bead6.
