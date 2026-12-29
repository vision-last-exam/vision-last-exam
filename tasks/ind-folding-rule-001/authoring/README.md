# The folding rule's missing channels

## Task and comparison

**Industrial engineering · Super-Decoding · silent RGB-D video.** Restore the time history of a hand-operated linkage from an oblique camera and the pose of the middle section. The observer must separate the folding of each hinge from the translation, rotation and lifting of the tool. The measurements are signed joint states relative to the tool, including during reversals. A stationary middle link can coexist with moving outer sections.

The frozen suite includes pulley rotation, fixed-base shake-table tests and marble trajectories. These recordings involve two coupled moving joints, changing projection, a moving local coordinate system, hand occlusion, changing illumination and missing depth samples. A repository search at authoring time found no earlier folding-rule task or other submission citing this dataset. This is a comparison with visible submissions, not a guarantee of novelty.

## Source and processing

[Martín-Martín, Eppner and Brock, The RBO Dataset of Articulated Objects and Interactions](https://doi.org/10.5281/zenodo.1036660), CC BY 4.0. The [dataset page](https://tu-rbo.github.io/articulated-objects/) and [measurement paper](https://arxiv.org/abs/1806.06465) describe the RGB-D camera, rig calibration and optical motion capture. Credits and license are in [NOTICE](../NOTICE).

- The source table is [sources.json](sources.json). All seven scored takes retain all 1,563 RGB frame times. IDs are randomized and the files contain no original time codes, source IDs, audio, labels, operator names or URL tags. Native 640 × 480 images lose their top 112 rows. An additional 80 × 80 area at the upper left of the output is covered in both modalities for privacy. H.264 is encoded at CRF 16 with no resizing or interpolated frames.
- Each color frame is paired with the closest registered depth exposure, at most 17 ms away using source filename timestamps. Store camera Z in integer millimeters by taking every fourth pixel from cropped coordinates (1,1). Each 160 × 92 block is stored losslessly in a 16-bit PNG stack. No-return and masked values are zero. Playback is nominally 30 fps, while the pose and label construction use the recorded timestamps.
- A separate take, number 07 in the source archive, establishes the static reflector geometry using its first ten marker samples. The original URDF provides the two joint axes and link transforms. The supplied middle-link matrices come from interpolating the central rigid body's poses at the depth timestamps and composing with the camera extrinsics. No time-varying outer pose, endpoint or hinge reading is provided. The pinhole matrix comes from the camera projection with the crop applied. A shared approximate (5.5, 4.5) pixel registration correction was estimated during development. Residuals and flex remain.
- Positive rotation for the proximal outer arm uses the reversed first joint axis in the middle frame. Positive rotation for the distal arm uses the second axis. This accounts for the change of parent frame. Marker positions at zero define the angular conventions. The visible yellow strips and black housing are offset from the axes and marker clusters. The reference method approximates the yellow material zero bearings by +1° and −8°, and the black housing by −3° about the projected middle-frame longitudinal rays. These are common, approximate construction offsets, not per-clip corrections.

## Reference and clock audit

For each hinge, align the raw **three rigid poses by timestamp**, convert the child origin to the parent coordinate frame, subtract the joint origin and project onto the plane perpendicular to the joint axis. Take the signed angle from the reference radius using the right-hand convention, then interpolate the resulting 100 Hz signal at the original RGB timestamps. The ground truth averages the five readings at frame f−2 through f+2 inclusive and stores the means to six decimal places. The RGB-D solver does not participate in label construction. The middle pose and the outer measurements share a motion-capture system. The independent source for the missing angles is the withheld outer-body tracking.

[Source checks](source_check.json) and [clock checks](clock_check.json) include all takes. On six takes the derived and supplied joint tables agree at all scored positions within 0.000003°. Source take 09 (R07) has two missing black-body poses near 1.69 s and 1.70 s. Over 406 consecutive paired records from 1.72–5.78 s, the black joint in the supplied table agrees with a pose reconstruction two samples later within 0.000001°, while the same-index discrepancy reaches 9.185°. The largest change in a scored five-frame mean is 1.282°. The uniform timestamp reconstruction is used for every take. This diagnostic describes a discrepancy, without assigning its cause to a particular acquisition or export step.

## Selection and limits

[selection.json](selection.json) stores the source mapping, all query frames, the exact omitted grid locations and the development notes. Take 01 was reserved. We inspected source takes 02–10 for both channels spanning at least 30° and no jumps above 10° per 100 Hz step. After discovering incomplete rows we explicitly checked record completeness as well. Take 06 had a 43-row incomplete tail. Its apparent 91.7° jump in the preliminary analysis came from parsing the wrong column. Take 07 had only 5.03° of travel on one channel. Reviewing the incomplete rows did not change the seven selected videos.

A regular grid starts at frame 7, advances by 6 and stops before the last 7 frames. A center qualifies if every marker on each of the three sections has finite measurements throughout ±200 ms. This quality gate was designed **after** inspecting pilot tracking problems and visually hidden intervals. It uses the same sensor criterion throughout, without checking the prediction error of an individual candidate, and was frozen before the blind trial. It retains 218 of 246 centers. This is an exploratory choice, not prospective validation. R07 frames 55 and 61 were visibly obscured in the pilot. A motion-capture flag alone cannot establish optical visibility. Contact sheets of every retained center were also inspected during construction. Portions of some arms are still partly covered or outside the image.

Repeating the final reference fit on the entire unfiltered grid gives one center above the 10° limit, R07 frame 61 (18.44°). The preliminary table-based pilot had two such centers. Both the omissions and the full-grid result are disclosed to avoid treating the reference pass as an unbiased estimate of performance on arbitrary video.

## Solvability and precision

The registered color and depth measurements put the exposed ruler paint, reflective mounts and brackets in 3D relative to the white central plate. Each hinge has one rotational degree of freedom, and the known zero geometry and asymmetric end assemblies fix its sign and direction. The reference solver votes in angular coordinates using those observed surfaces, penalizes off-surface returns near the operator's wrist, and finds a temporally consistent path for each arm. All 436 readings pass the motion-capture tolerances, including in twelve one-factor perturbations.

At a working distance around 0.8–1.0 m and a focal length of about 530 pixels, a four-pixel depth step is about 6–8 mm. A 100–180 mm lever arm resolves a few degrees per such step. The five-frame mean reduces exposure jitter. Shifting the color clock by ±1 ms changes the most sensitive requested mean by less than 0.30°, and ±10 ms changes it by less than 2.94°. The rule allows up to 10° pointwise and 3.5° mean absolute error separately for every channel in every take. These limits were fixed during development after the pilot, before testing the final encoded inputs. They were not chosen from a frontier model's errors.

## Diagnostics

- [Numerical checks](validation.json) give an overall mean absolute error of 1.349°, maximum 5.786° and worst per-channel mean 2.129°. Varying temporal penalties, smoothing, clutter rejection, angular blur and image registration (±1 pixel in each direction) separately preserves all fourteen signals. The worst perturbed single reading differs by less than 6.4°.
- In the fixed reference pipeline, removing temporal inference passes 12 of 14 signals, omitting the wrist rejection term passes 13, holding depth fixed passes 5, holding RGB fixed passes 1, and holding the middle pose fixed passes none. A constant zero answer and a one-query shift both fail. No one constant per signal can fit the observed range of any of the 14 signals. These controls do not rule out every other possible shortcut.
- [Path diagnostics](path_margin.json) use a forward and backward dynamic program. Constrain the unsmoothed optimal angle at one frame to differ by at least 20° and recompute the best total path score. The smallest loss at any queried center is 1.66 in internal score units. This is a margin for one defined energy model, not a proof of uniqueness for unrestricted continuous trajectories.
- Local Harbor 0.31.0, Docker arm64, 2 cores, 3 GiB. Oracle 1, nop 0. The repository validation and nine malformed-answer probes passed. The additional tests cover both signs of the equality thresholds, every single reading changed by 11°, swaps, rotations, wrong types, duplicate keys and precision. Ten positive and 647 negative controls passed.

## Rebuild

Use Python 3.11 with NumPy, SciPy, Pillow and OpenCV. FFmpeg with libx264 and curl are required to rebuild. Run the following commands from the task directory. Only the first invocation of the first command needs the network for about 959 MB of public archives. Reuse a populated cache by omitting `--fetch`. The target directory must be empty.

```bash
python3 -B authoring/rebuild.py /tmp/rbo-cache /tmp/rbo-rebuild --fetch
diff -qr environment/assets /tmp/rbo-rebuild/environment/assets
cmp tests/gt.json /tmp/rbo-rebuild/tests/gt.json
python3 -B authoring/test_scoring.py
python3 -B authoring/clock_check.py /tmp/rbo-cache
python3 -B authoring/validate.py --workers 2
python3 -B authoring/path_margin.py
```

All media, calibration files, query lists and reference labels were rebuilt byte for byte in the development environment (FFmpeg 8.0.1, NumPy 2.4.6, SciPy 1.17.1, Pillow 13.0.0). Video bytes and low-order floating-point digits may vary across library versions. The distributed assets are canonical.

### Privacy screen

The final masked frames were examined in contact sheets at the requested centers. [YuNet from OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) also returned zero detections at confidence 0.6 across 1,563 frames. A negative detector run does not rule out small or partial faces. The optional command `python3 -B authoring/privacy.py /path/to/face_detection_yunet_2026may.onnx` verifies the model hash locally and recreates [privacy.json](privacy.json). Model weights are not part of any task package.

### Further diagnostics

[Channel limits](channels.csv) show at least 40.97° of motion in every requested signal. Even the best constant prediction therefore has a maximum error above 20°. [Pose-only controls](pose_baselines.json) retrieve angles from held-out takes using nearby middle-link poses. They are deliberately privileged with other takes' labels. None of the fourteen signals passes for 1, 5 or 12 neighbors. Even linear interpolation of the true first and last answers fails all channels. Run authoring/pose_baselines.py to repeat the checks.

[Additional recordings](transfer-results.json) were tested after freezing the reference program and before obtaining the blind model grade. The [selection plan](transfer-plan.json) specifies the first two qualifying recordings in the separate range 13–20. Take 13 lacked enough motion in one channel. The same solver and nominal calibration pass take 14 (63 pairs, pooled MAE 1.324°, peak 3.541°) but fail take 15 (45 pairs, pooled MAE 49.108°, clear-arm MAE 96.469°, black-arm MAE 1.747°). This is a substantial counterexample to transfer, even within this acquisition setting. Neither take is part of the seven scored clips. No substitute takes were tried. To reproduce, add foldingrule14_o.tar.gz and foldingrule15_o.tar.gz from the same Zenodo record to the cache and run `python3 -B authoring/holdout.py /tmp/rbo-cache`. The output includes the source hashes.

[GPT-6.3 Astra High blind trial](astra-high/README.md) produced one valid submission, reward 0. It missed two per-channel means, while an alternative fit in the saved solver would pass. The available evidence is consistent with a sensitive choice of calibration. It is not evidence of robust model failure.

The original [Harbor results and file fingerprints](local_checks.json), [constant-error bounds](channels.csv) and [privileged control script](pose_baselines.py) are included for inspection. No holdout outcomes were used to modify the evaluation set or the fitted solver.
