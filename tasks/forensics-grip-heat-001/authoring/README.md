# Can the warmth on a cup put the fingers back in place?

## What distinguishes a joint center from a surface contact?

Replace each tip in the [isolated prediction](isolated.json) with its nearest 3D sample across the six depth views of the corresponding object. The set stays S23. The projected tips pass both original position limits, but one tip-to-tip distance in the phone grip changes by 20.03 mm relative to the recorded hand. The revised score checks both the measured hand shape and its separation from the object.

| Answer | Max position error (mm) | Position RMS (mm) | Largest pair error (mm) | Smallest grip RMS to surface (mm) | Old → new |
| --- | ---: | ---: | ---: | ---: | ---: |
| Isolated prediction | 8.41 | 4.49 | 0.00135 | 7.26 | 1 → 1 |
| Same centers rounded to mm | 8.44 | 4.54 | 0.93 | 7.29 | 1 → 1 |
| Nearest surface samples | 17.00 | 8.43 | 20.03 | 0 | 1 → 0 |
| Samples rounded to mm | 16.64 | 8.39 | 19.35 | 0.73 | 1 → 0 |

[Regression script](surface_regression.py) · [Results for both saved predictions and the source coordinates](projection.json). The test reconstructs the sample cloud directly from each depth image in the solver and calls the submitted verifier on every answer. Projecting any one of the four grips also fails. The [scoring replay](runs.json) uses the original answers on the unchanged 52 assets. The updated instructions describe the additional checks.

## Calibration

**Position in the object frame.** The target is the set of terminal joint positions estimated by [ContactPose, §3.2](https://arxiv.org/pdf/2007.09545#page=6) across multiple camera frames. We retain the 20 mm maximum and 12 mm RMS limits for absolute placement. To check their scale, [calibration.py](calibration.py) uses the other 32 participants, excluding the target participant. For each tip it multiplies the recorded mean reprojection residual in pixels by the median depth-to-focal-length ratio over valid cameras and frames. Across 640 tips this gives 5.85 mm RMS and a 9.05 mm 95th percentile. These are transverse image residuals. Absolute localization is assessed at roughly centimeter scale against the recorded pose.

**Shape within a grip.** The local skeleton and the target come from the same recorded joints. A rigid transform preserves the ten tip-to-tip distances exactly, including any measurement error in the hand shape. Across 1,320 tip pairs in the 132 source grips the largest storage difference is 0.00115 mm. Rounding each output coordinate to the nearest millimeter moves one point by at most √3/2 mm and changes any pair distance by at most √3 mm. The inclusive 1.75 mm allowance covers both effects.

**Separation from the object.** For each grip the verifier takes the five distances to the nearest sampled surface points and requires their RMS to be at least 1 mm, one pixel pitch. A snapped point stays within 0.87 mm of its sample after whole-millimeter rounding. Of the 640 comparison tips, 15 lie within 1 mm of a sample. For that reason the check applies to the hand as a whole. The lowest RMS among the 128 comparison grips is 2.01 mm. The [calibration results](calibration.json) use the same six views per object as the task. The verifier checks their [depth hashes](../tests/depth_hashes.json) before use.

## Identifying the hand

Fuse the six registered depth and heat views of each object. Rotate and translate the 33 candidate skeletons to put fingers near warm patches with little penetration. The hammer alone ranks S23 fourteenth. Across all four objects S23 leads S03 by 0.129. Omitting the cup moves S23 to second place under the primary settings. The alternate settings still rank it first.

Even with the correct set, coarse alignment has a maximum tip error of 78.78 mm, or 21.84 mm with the alternate settings. After refinement the reference solution gives 14.43 mm maximum error, 8.54 mm RMS and a largest pair error below 0.001 mm. Its smallest per-grip surface RMS is 7.24 mm.

## Source and labels

ContactPose full28_use supplies the measured heat maps and recorded 3D hand joints in each object frame. Labels are the recorded distal joint centers after the published origin change. The registration solver never produces the labels.

Take all 33 sets with valid single right-hand records for these four objects and average reprojection error at most 10 per hand. Retain the within-hand geometry in local axes. The orthographic images have 1 mm pixel pitch, with a separate surface coordinate for each view. Convert the recorded joints at indices 4, 8, 12, 16 and 20 from meters to millimeters and subtract each stored object origin.

[ContactPose](https://github.com/facebookresearch/ContactPose) · `facebookresearch/ContactPose full28_use` · MIT, CC-BY-3.0, CC-BY-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Blind evaluations and replay

The [isolated prediction](isolated.json) selects the recorded set **S23**. All 20 fingertips are within 20 mm of the tracked joint centers. The largest Euclidean error is 8.41 mm for the index finger on the phone and the RMS across all 20 is 4.49 mm (`reward = 1`). The model reconstructed the thermal surfaces, fitted all 33 sets and refined each grip against the contact patches.

| Error (mm) | Thumb | Index | Middle | Ring | Little |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cup | 4.33 | 3.01 | 3.03 | 2.95 | 2.93 |
| Wine glass | 4.37 | 3.89 | 3.53 | 3.68 | 4.29 |
| Phone | 4.26 | 8.41 | 5.71 | 6.56 | 6.54 |
| Hammer | 1.89 | 0.93 | 3.48 | 4.72 | 4.95 |

Run `python authoring/check.py --per-tip` for the 20 errors as CSV. Both saved predictions pass all three checks at full precision.

The rerun used a fresh GPT-6.3 Astra xhigh session in Codex CLI with Python enabled. The agent received `instruction.md` and the released assets. Windows MXC blocked outbound traffic from the shell and its child processes (`sandbox_workspace_write.network_access=false`). Web search was disabled and `approval_policy="never"` prevented escalation.

Before opening the inputs, the first Python command checked `CODEX_SANDBOX_NETWORK_DISABLED=1` and attempted a TCP connection to `1.1.1.1:443`. Windows denied it with `WSAEACCES` (10013). [runs.json](runs.json) records the launch flags, probe output, input manifest and answer hash.

The [original run](visual.json) also selected S23 and passed with a maximum error of 8.83 mm and RMS of 5.39 mm. Only the command that saved the completed answer ran outside the original sandbox. The [prompt-only answer](text.json) scored 0 and still chose the wrong set after restoring the object keys. [iterations.json](iterations.json) lists the five input versions tested during development.

## Reproduce

From the task root with Python 3.11, NumPy, SciPy and OpenCV, run

```sh
python authoring/check.py
python authoring/surface_regression.py
python authoring/diagnostic.py
```

The first command checks the original and current manifests, scoring boundaries and saved predictions. The second prints all projection results. The third reproduces the registration controls in [diagnostic.json](diagnostic.json).

For an independent source check, point `SOURCE` at the directory containing `grasps.zip` and `contact_maps.zip` from ContactPose.

```sh
python authoring/reconcile.py SOURCE
python authoring/calibration.py SOURCE
```

To test the image solver, copy `environment/assets` into an empty workspace, set `VLE_WORKSPACE_DIR` to that directory and run `python solution/compute.py`. Pass the resulting answer to `python authoring/surface_regression.py --oracle PATH_TO_ANSWER` to include it in the same projection checks.
