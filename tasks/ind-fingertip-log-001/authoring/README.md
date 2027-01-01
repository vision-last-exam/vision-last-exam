# Find the motion-capture record behind a sliding tactile imprint

[PR #322](https://github.com/vision-last-exam/vision-last-exam/pull/322) localizes contact from GelSight depth. [PR #676](https://github.com/vision-last-exam/vision-last-exam/pull/676) estimates normal force from TaF-Dataset marker motion. Here the unknown is the link between a moving tactile image and one of 24 measured six-degree-of-freedom histories.

[YCB-Slide](https://github.com/rpl-cmu/YCB-Slide#dataset-details) real power drill, dataset 0. The archive pairs DIGIT images with separate optical motion capture of the sensor and drill. A uniform draw from 24 survey locations was retained from an earlier localization experiment. All positions and rotations come from that real pass.

A narrow blue lip crosses the illuminated contact patch near the middle of the recording. Estimate its centreline where the contrast is strongest. Carry those points into each candidate tool-fixed frame with the measured rotations and translations. The correct motion keeps the groove approximately stationary perpendicular to its length even though the gel deforms and the illuminated patch drifts.

## Recording and clock registration

Use the [real drill release](https://github.com/rpl-cmu/YCB-Slide#dataset-details) with the hash checked by recompute.py. The authors state their [dataset license](https://github.com/rpl-cmu/YCB-Slide#license). Run `python3 authoring/recompute.py path/to/archive.zip` with NumPy 2.x and SciPy. The script checks the pose tables against the named archive and reconstructs the selected log ID. In each retained group, express sensor pose relative to the tracked tool, translate the sensor origin 22 mm along its negative z axis to the nominal gel plane and express poses in the group's starting frame. See the authors' [cam2gel convention](https://github.com/rpl-cmu/YCB-Slide/blob/master/ycb_slide/utils/misc.py).

For each of the other four passes, compare the magnitude of the change between consecutive subsampled images to the distance travelled by the pad. At stride four, the largest correlations within ±20 steps are at lags 9, 9, 9 and 8. The imaging and pose records have an empirical registration difference. We pair retained pose k with image k−36 at raw cadence. Thus the selected pose block uses indices 2508 through 2748 at stride four and its images have indices 2472 through 2712 at the same stride. The clock registration is approximate. Selection uses a pre-existing random draw at centre 2628. Changes to the measurement task retained that draw.

## Controls

Only the first pass supplies the candidate logs. The eligibility rule used the other four passes before the draw. Eligible poses had a survey neighbour within 5 mm and an inward-axis difference of at most 35 degrees. At least 40 percent of the surrounding 201 captures also had to satisfy that rule. Centres in capture order were spaced by more than 8 mm. Each accepted centre had an equal chance of being selected. The permutation is independent, giving a 1/24 uniform hit probability. Neighbouring candidates can share observations, so performance on other segments would not be an independent replication.

The [DIGIT sensor paper](https://www.seas.upenn.edu/~dineshj/publication/lambeta-2020-digit/lambeta-2020-digit.pdf#page=2) reports a 19 by 16 mm sensing field. The solution uses the narrow moving ridge, a calibration estimate and a local planar approximation. The selected log has a transverse and normal residual of 0.237 mm, followed by J at 0.574 and G at 0.624 mm. The selected ID survived all 75 combinations of widths 14, 16 and 18 mm, heights 17 to 21 mm and offsets −2 to +2 retained frames. It also survived all 18 tested ridge subwindows and contrast cuts. These checks concern one query. The ridge interval was identified during development, with the answer available.

A magnitude-only comparison of video frame changes against motion energy missed all 140 settings. The settings combine seven frame lags, two image norms, five rotation weights and two correlation metrics. Other generic methods could behave differently. The earlier coordinate-regression question was dropped because it required unreliable extrapolation. No other version is proposed for submission.

## Discriminating explanations

Run `python3 authoring/check_ridge.py` to compare all candidates. In one trial, matching successive frames suggested G. Both K and G keep depth nearly constant (RMS of 0.105 and 0.100 mm respectively). G would require the apparently fixed groove to move sideways across the tool. Its transverse RMS is 0.616 mm versus 0.212 mm for K. Set the groove centre using pictures 28–34, then measure the discrepancy on 35–42. The combined RMS is 0.316 mm for K and 1.177 mm for G. Reversing the halves or using odd pictures to set the centre gives the same winner. These are diagnostic splits. Direction and contrast window still use the observed passage.

The kinematics and flow tables record development controls. For Farnebäck flow on full-size greyscale frames, use lags 1, 2, 4, 8 and windows 9, 21, 41. Compare the mean, median and central mean after trimming borders with the candidate translations expressed in the moving pad basis. Speed correlation, vector correlation and vector RMS each missed 36 of 36 times. This is evidence about these settings only. Neither the 108 settings nor the 140 brightness checks are independent tasks. The ground truth comes from recording identity. The timing correction is an empirical alignment estimate. The archive recomputation checks every pose and compares every retained frame with the stamped source clip.


## Frontier model self-evaluation

Separate Codex sessions received only the task instructions and assets. Each had a network-denied shell with Python, OpenCV, NumPy, SciPy and FFmpeg. Web search was disabled by instruction (web_search = 0). All attempts were graded after submission. Both models belong to the same family.

- GPT-6 Astra, run 1, reward 1. Recovered the groove motion and orientation and compared all logs by fitting a 3D line. K had 0.316 mm fitted error vs 0.371 mm for runner-up. Moderate confidence due to gel deformation.
- GPT-6.2 Astra, run 1, reward 0. Chose G after measuring vertical motion across 35 transitions where a ridge was visible. Error 1.97 pixels per frame against 2.49 for runner-up. A one-frame warp also preferred G. Reported uncertainty where the ridge faded.
- GPT-6 Astra, run 2, reward 1. Tracked the groove and compared rigid-coordinate line consistency with the 24 records. K gave a fitted residual of 0.141 mm, G gave 0.172 mm. Moderate confidence given deformation and tracking error.
- GPT-6.2 Astra, run 2, reward 1. After a one-frame alignment adjustment, the speed of the tracked tactile ridge over pictures 28–46 correlated at 0.94 with K. The error of 0.98 pixels per frame was lowest among all logs.
