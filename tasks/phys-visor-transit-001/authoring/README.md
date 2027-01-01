# Audit of hidden visor transits

## Physical question

A person sweeps a short wand of colored blocks past a bright robot visor. The retained crop contains a moving shoulder and a strip of the chassis. The wand, hand and illuminated rim are absent in the query view. The objective is to estimate the original camera's two blue-contrast traces as well as direction and crossing time. The units describe the recorded image, with no claim of absolute radiometry or metric 3D pose.

This is D01 Physical Sciences, III. Super-Decoding. The nearest frozen examples are `phys-photoelastic-stress-001` (material stress from fringes) and `phys-focus-distance-001` (depth from focus). The related proposal [#92](https://github.com/vision-last-exam/vision-last-exam/pull/92) asks for flash onsets. Here one external occluder sweeps across two parts of a continuously lit source. A pulse detector alone cannot recover which part dimmed first or the two amplitudes.

## Solvability Reason

In the retained crop, compare the short red-minus-blue excursions on the dark chassis with the moving dark reflection on the silver shoulder. The four paired calibration passes show that a shoulder minimum following the color pulse indicates motion down the image, with the reverse order for upward motion. Orient the time axis accordingly, use the paired observations to calibrate overlapping upper and lower loss pulses, and fit their common transit time, duration and two amplitudes on each query. The measured cue separation is two or three exposures, the reference crossing error is at most one exposure, and the 40% joint and 60% local limits leave room for sampling and weak-signal uncertainty while rejecting a shared single trace.

![Chassis and shoulder timing and the recovered traces](traces.png)

The top panels use independently scaled positive signal excursions to compare time order. The bottom panels retain the actual fractional scale. Query 09 illustrates the largest local error of the reference fit.

## Where to look in the inputs

All coordinates below use the upright 320 × 272 receiver image. Ranges in this section are half open, like NumPy slices. The problem statement gives the direct-view rectangles using inclusive endpoints.

- Compute the average of R minus B for each frame in chassis boxes `(x, y, width, height)` of (205,156,55,105), (215,131,35,48), (245,195,34,60) and (218,230,68,38). Subtract each patch's temporal median. The first and fourth together give a weak pulse of roughly 0.69–3.77 code values at its smoothed peak on these queries. Inspect the surface over time, since the robot itself can move.
- For the silver joint use green at rows 46–91 and columns 161–192. Estimate the bright background of each pixel by its 90th percentile, subtract the current value and a three-level noise allowance, keep positive residuals and average. Locate the strongest darkening within seven frames of the chassis pulse. This isolates the moving highlight even when the arm moves independently.
- In calibration C1 the color peak is at local frame 6 and strongest darkening at 8. In C2 these occur at 8 and 6. Query 01 has peaks at 11 and 8. Query 02 has peaks at 8 and 10. These phase checks do not require direct query frames.

`solution/decode.py` is an input-only estimator. It fits two overlapping, smooth pulses in a time coordinate oriented from the upper arc to the lower arc. A second fit estimates how their strengths affect the four measured color patches. Both shared fits use only C1–C4. Each query fits its own transit time, duration and two amplitudes under the fixed calibration, using three starting phases for the same robust least-squares fit. No test labels or offsets are loaded, and there are no per-query corrections. The two choices of time direction are distinguishable by the order of the glint and color changes. This establishes recovery within the stated errors for the recorded passes. Several physical trajectories could produce similar losses.

## Objective reference and precision

Source SHA-256 `934dcf80f75885a3ad3899ef93b542e4cf1e4689e3a821362fec54631cd6b67a`. The source is a saved 958 × 992 iPhone video excerpt, 1,216 decoded exposures over about 40.54 s. The opening partial exit is omitted. The first two full down-and-up cycles give four calibration passes. Every pass of the next eight full cycles is tested. No pass was selected or discarded by reference error. The original digest seeds shuffling and local window placement. Each delivered block contains 24 distinct consecutive exposures, without overlap or temporal interpolation. The constant 30 fps container preserves exposure order.

The direct 320 × 272 crop starts at (320,0) in the source, the other at (160,184). The receiver excludes pixels at or to the right of `296 + floor(3*y/8)` in original coordinates. Over the overlapping source rows of the detector, the mask starts at or before column 376, while the detector starts at 384. This physically separates the graded signal from the provided pixels. The camera clock is shared. There is no audio or original container metadata in these clips.

The key is measured from the same exposures in the **excluded direct view** before re-encoding. It stores the red-patch crossing and direction, and both raw sequences of blue-excess sums. Each sum is over 19,008 pixels. The verifier computes the median baseline and errors using integer arithmetic and exact rational sums. Exporting the direct evidence changed the largest normalized loss by 0.001730, about 1.73 parts per thousand. The verifier rounds nothing before comparing. The weaker of the independent alternate red cuts may miss an exposure under glare, so the audit uses the nearest available measurements bracketing the crossing.

`witness.mp4` contains all 384 direct test exposures in query order. It is available only for review. The audit checks the common non-detector pixel strip of each paired frame, the matte, the four calibration passes, the 16 held-out passages, and three alternative direct color thresholds. All four direct measurements agree on direction and recover the same exposure to within one frame.

The largest time error of the input-only fit is one frame. The ±2 frame budget spans the 33.3 ms sample interval and the extra exposure of uncertainty from motion blur. The waveform limits apply to the full two-zone vector, so easy near-zero frames cannot drown out a missed pulse. Holding out each calibration block from both fits in turn yielded 11.2–15.4% relative error on that block. Those four blocks also informed the design, so these numbers are internal diagnostics. The local bound accommodates grazing sweeps with small denominators, while the stricter joint bound demands separation of the two peaks over the whole recording. Duplicating the fitted average into both zones gives about 54.1% joint error and fails. The delivered fit reaches 24.38% joint error, with query 09 at 58.57% locally, close to its 60% limit.

## Flagship xhigh recheck

`GPT-6.3 Astra xhigh` was rerun in an airgapped container with only the two public input videos and mediated shell/image tools. After 776.19 seconds, 145 shell calls and 6 image inspections, it timed out before writing `answer.json`; it therefore did not clear the task. The isolation manifest, hashes and exact restrictions are recorded in `xhigh_eval.md`.

## Reproduction

Use Python with the packages specified in the Dockerfile, plus FFmpeg and FFprobe. Local authoring used Python 3.11.15, NumPy 2.4.4, OpenCV 4.13.0, SciPy 1.17.1 and FFmpeg 4.2.2 on macOS arm64. Run from this task directory.

```bash
python3 authoring/rebuild.py
python3 authoring/controls.py
python3 authoring/replay.py
```

With no arguments, the first command uses the included evidence. To reproduce the source extraction, the holder of the private recording can use the following command with a new output directory. Byte identity across different FFmpeg builds is not assumed.

```bash
python3 authoring/rebuild.py --source "$SOURCE_MOV" --out "$NEW_OUTPUT"
```

No text, coordinate or timing sidecars are exposed. Even granting knowledge of the eight directions of each kind, a uniform labeling must match one of 12,870 balanced assignments, before timing or photometry. The prompt-only baseline and the compressed packet-length baseline both fail. Even granting the phase decisions, single-frame nearest neighbors and ridge regression on the same optical regions all miss the joint waveform bound. See [trial results and limitations](self_eval.md).
