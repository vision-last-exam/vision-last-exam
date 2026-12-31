# Eight laps, seven gates

One [FPV racing](https://www.fai.org/sites/default/files/2026-06/SC4_volume_CIAM_F9_Drone_sports_2026.pdf#page=33) pilot flies the same course eight times. We propose **D07 Competitive Sports / II. Hyper-Capacity** because all 56 passages share a single pair of assignments. A row fixes seven traces and a column fixes eight. The task extends beyond [flight reconstruction](https://github.com/vision-last-exam/vision-last-exam/pull/675) to matching real inertial measurements across repeated passes. A uniform guess succeeds with probability 1 / (8! × 7!) = 1 / 203,212,800.

## Source and ground truth

[TII Racing v3.0.0](https://github.com/tii-racing/drone-racing-dataset/releases/tag/v3.0.0) includes [piloted runs by MCK](https://github.com/tii-racing/drone-racing-dataset#dataset-extension). We chose the first numbered trackRATM run in the extension, `piloted/flight-13p-trackRATM`. The silent video preserves all 5,354 frames in order. Every passage is real. See [NOTICE](../NOTICE) for [CC BY 4.0](https://github.com/tii-racing/drone-racing-dataset#license) attribution and changes.

From the task directory, run `python authoring/derive.py /path/to/flight-13p-trackRATM/csv_raw`. The script uses 12,326 motion-capture positions, the time-median surveyed corners and 22,341 gyro samples. It finds 57 forward crossings including the finish and reconstructs all 1,736 published samples. The 56 distinct traces recover both independently shuffled axes before the key is read. A cross-check using the same instruments' synchronized 500 Hz stream and planes fitted via the survey diagonals matched 56/56 traces. Passage times differed by at most 0.013 ms and the RMS difference was 0.294 mrad/s.

To re-encode the JPEGs, run `python authoring/export_video.py /path/to/flight-13p-trackRATM /new/path/race.mp4` with FFmpeg 7.1 and libx264. Encoders may vary.

## Visual evidence

Each 20–40 Hz cycle spans just three to six frame intervals. At the image centre and nominal mount, the median absolute sheet value of 7 mrad/s held for one frame contributes about 0.011 pixel of rotation. The 95th percentile gives 0.056 pixel. These estimates describe one component of the much larger image motion. Slow playback exposes the gate passages but leaves the fine rotation mixed with translation, turning and rolling shutter. No timed human study has been conducted.

## Reproducing the solution

`solution/solve.sh` starts with the public video, survey and sheet. It has no saved poses, manual corners or crossing indices.

1. Build a 20 Hz fisheye map. Align the turns with the survey, rectify candidate gates and fit the dark edges of their rims. Refine camera poses using the corners and row exposure times. Subtract the rotated lever arm to recover body-origin crossings.
2. Track features at 120 fps. Estimate their depths, remove parallax and solve for angular velocity across the exposed rows. Filter the body-up component and compare the traces over small time shifts.
3. Account for shared timing error within each gate. Enumerate lap orders and solve the optimal column assignment for each. Check alternatives with the same row order as well.

We used a separate flight, 14p, for camera calibration, band and window selection and the 20 ms lag correction. An early independent-delay solver exchanged two gates on 13p. On 14p the standard deviation across gate means was 10.48 ms, versus 3.00 ms within a gate. The revised solver uses shared and individual scales of 12 and 4 ms. The inputs and key stayed fixed.

## Sensitivity

A four-core offline Linux run with 3 GiB took 149 seconds, recovering 818 poses and 854 rim observations. Scores of 25.605799 and 24.703528 separated the correct order from an exchange of gates 6 and 7. Windows returned the same orders with different scores. Only the discrete orders are graded.

Run `python authoring/check_margin.py` to repeat the reconstruction and mask matching evidence. Results can vary with the map. In the Linux reconstruction, local first choices got 14/56 correct and selected just 37 distinct traces. The joint answer survived 56/56 single-passage omissions, 8/8 lap omissions and 5/7 gate omissions. Withholding all visits to gate 2 or 6 changed it.

Six simplified motion estimates failed under two timing models. A short-track method succeeded in [one of the two blind trials](FRONTIER.md).
