# Survey and clearance checks

## Source and geometry

This is a fresh submission following [the review of #597](https://github.com/vision-last-exam/vision-last-exam/pull/597#pullrequestreview-6563071927). That task used two opposing rows in KITTI drive 0009. Matching a roster in one camera, greedily ranking the markers and reporting mean length scored 1 when replayed. There is no roster or width field here. The score measures the actual swept width at the proposed placement on a new street.

Use KITTI Tracking training **0011**. In each image_02 and image_03 PNG take rows [100,374) and columns [680,1240). Use frames 110 through 204 every second frame. Blur rows 94 onward in each crop with a 31 by 5 Gaussian, sigma 5.5 horizontally and 0.85 vertically. Stack the left crop above the right and encode at 5 fps in H.264, CRF 13. Only these crops, the calibration, the normalized motion and vehicle dimensions reach the solver. Source terms and credit are in NOTICE.

Run `python authoring/rebuild.py /path/to/training` on the Tracking calibration, OXTS and tracking labels to regenerate the entire reference and the rig. Tracks 12–19 and 22–27 in ascending order give A–N. Transform each annotated bottom centre and longitudinal unit vector from rectified camera coordinates to the frame at source index 124. Use all annotations with instantaneous Z strictly between 5 and 23 m, including intervening frames skipped in the video. Take componentwise medians of X, Z, yaw, length and width per track before constructing corners. The 16–49 observations per vehicle have within-track centre standard deviations below 0.10 m in both horizontal axes. This quantifies registration repeatability, with possible common label bias. The reference is a survey of the recorded boxes.

## Scoring and replay

For each removal triple and heading the six support constraints reduce to two bounds L and R on a single offset. Twice the smaller distance to L and R is maximized at their midpoint. Rounding it to the nearest admissible millimetre gives the grid optimum for that pair. The verifier evaluates every such pair directly from the rounded survey corners.

- The optimum is 6.51258 m at HJM, 32.1 degrees and b = 21.480 m. Runner-up HJL achieves 5.00769 m. The 0.55 m full-width tolerance allows 0.275 m of displacement of a centred strip at the optimum heading. It exceeds repeat registration variation and preserves the original 0.55 m allowance.
- Only one of 120 legal triples can pass, even granting perfect placement. There are 26,870 passing grid points among 14,424,072,120 legal outputs. Multiple placements earn credit. We explored different pitches during design. HJM also wins at 11.5 m and 12.5 m.
- The oracle follows static corners from left to right and two steps forward. It estimates a common disparity intercept alongside translation scale. A plain per-match median can be several metres high. The camera travels 72.979 m according to OXTS. The Docker oracle estimates 73.098 m and achieves 6.378 m.
- Rear marks are approximate horizontal midpoints inferred from the hatch, plate patch, lamps or bike rack. [Selected marks](landmarks.jpg) show frame / column, gamma lifted. The rays use a rough Y of 1 m, a 0.1 m inset and a common 45 degree heading estimated from the diagonal row. These are modelling approximations. The author had access to the survey during development and revised some occluded marks after checking residuals. Only the isolated trials provide blind evidence.

## Registration sensitivity

The declared target uses all in-range observations. As a check, rebuild each track from even frames only, odd frames only, its earlier half or its later half. The same triple wins each time, with optima of 6.501, 6.522, 6.481 and 6.527 m. The reference still passes on all four maps. The first GPT-6.2 Astra answer clears the full-survey threshold by only 0.032 m. It passes on the odd and even splits but misses on the later half alone. This marginal pass on the defined target leaves real-world centimetre accuracy uncertain.

## Controls

Run `python authoring/audit.py` with the task dependencies. The old single-view ranking gets an advantage here. Because there are no roster markers, supply exact projected rear ground midpoints under a common 1.7 m ground height at the middle marked frame of each car. Sweep the principal point by ±9 columns and ±3 rows, rank in both directions and skip inadmissible removals. Both rankings fail at every one of 133 settings, even granting optimal placement. This tests an adaptation of the reported shortcut. The full previous exploit also reproduced on the original task.

The metadata-only evenly spaced row achieves −4.966 m. With true centres and axis-aligned bodies, the proposed plans achieve just 4.670 or 4.828 m. A common diagonal yaw can pass, so individual yaw recovery is unnecessary. With the same image marks and guessed travel of 72 or 74 m the achieved widths fall to 5.080 and 5.520 m. The 73 m guess succeeds. A solver could in principle recover scale from known sizes and structured motion. The claim is limited to the tested shortcuts.

Adding independent Gaussian noise of 1, 2 or 4 pixels to marked columns gives 100/100 passes at each level at 73.1 m. This conditional sensitivity check leaves correlated errors in scale, heading and landmark selection untested.
