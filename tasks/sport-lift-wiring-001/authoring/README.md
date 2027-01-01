# Reconnect the twelve accelerometers

One lifter performs five clean and jerks with the same twelve sensors. We propose **D07 Competitive Sports / II. Hyper-Capacity**. In [rover slip](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/trans-rover-slip-001), each clip has its own measurement record. Here the twelve traces overlap in time. Every lift constrains the same assignment, and each sensor can fill only one position. The two within-leg calibration rules leave 12! / 4 = 119,750,400 possible assignments under uniform guessing.

## Source and ground truth

[MM-CleanJerk v1](https://doi.org/10.5281/zenodo.24676946) supplies the camera recordings and worn accelerometers. We took `set_0013`, the first five-lift set in index order with both videos and twelve complete distal channels. Each silent view preserves all 1,954 frames in order. The [dataset authors](https://arxiv.org/html/2611.41034v1) blurred faces and used pose estimation for synchronization. The key comes from the recorded device placements. See [NOTICE](../NOTICE) for attribution, CC BY 4.0 and processing details.

The distal devices at the shoulder, elbow, wrist, hip, knee and ankle correspond to the upper arm, forearm, hand, thigh, shank and foot on each side. [The saved draw](draw.json) permutes the devices once and sets an independent start between samples 0 and 313 for each column. Before cropping, the correlation peaks of all six left/right pairs had the same lag sign. The cropped pairs split three to three. Each column keeps 6,200 consecutive samples at 100 Hz. We rank the three-axis magnitudes within each column, assigning ties their average rank, and store `floor(100 × (rank − 0.5) / 6200)` with one-based ranks.

From the task root, use Python with NumPy, SciPy and h5py. Extract `sets/set_0013.h5` from `Dataset.zip` under `$SRC` and choose a fresh `$OUT`.

```bash
python -B authoring/derive.py "$SRC/sets/set_0013.h5" "$OUT"
cmp "$OUT/motion.csv" environment/assets/motion.csv
cmp "$OUT/gt.json" tests/gt.json
python -B authoring/source_audit.py "$SRC/Dataset.zip" .
```

The second implementation reads `device_summary.csv` and the HDF5 sensor names to check all twelve IDs and 74,400 bins. Across 51 sets from 18 other lifters, the RMS change between consecutive bins was greater at the shank than at the thigh in all 89 usable leg recordings. The prompt supplies this calibration.

To reproduce the video transfer, extract the two `set_0013` recordings from `Videos.zip` and run `python -B authoring/export_video.py "$SRC/videos" "$OUT/views"` with FFmpeg 7.1 and libx264. The script scales each view to 720 × 1280 and preserves frame timing. Encoder builds may differ.

## Visual evidence

At the split and recovery, the feet land and return at different times. The hands are harder to separate because they hold the same bar. Both hands independently prefer the same trace under the reference score. Frame stepping reveals the posture, but a 30 fps frame interval spans about 3.3 sensor samples, and each trace has its own time origin. No timed human study has been conducted.

## Reproducing the solution

`solution/solve.sh` uses the two videos, `motion.csv` and coarse landmark tables prepared from 33 front and 32 side frames. The tables in `solution/` contain frame indices and image coordinates, with no sensor IDs. They are unavailable to contestants.

1. Match poses to the landmark frames. Track local patches forward and backward and remove background motion.
2. Estimate acceleration and impact strength. Compare the front, side and combined projections with each trace over candidate time shifts.
3. Assign all twelve IDs jointly under the leg calibration. Forbid each winning pair in turn and reoptimize to find the best alternative.

An early reconstruction interchanged the right thigh and shank. We then checked the leg calibration on other lifters and weighted the three projections equally. The recording, draw and key stayed fixed.

## Sensitivity

Run `python -B authoring/visual_controls.py .` with the solution dependencies. Independent choices placed 7/12 sensors and used eight distinct IDs. The joint fit placed 12/12. The best score was 7.350628, followed by 7.338054 for a swap of the hands. Masking the correlation contribution of each temporal fifth in turn preserved the map in all five tests. Only the device IDs are graded.

The calibrated front view alone also sufficed. In `python -B authoring/single_view.py . --continuous`, one of 144 settings recovered the full map from tracks initialized on the first frame. A signal-only classifier given 37 labeled sets unavailable to contestants reached 10/12. On a different lifter, the same visual estimator with new landmarks exchanged the thighs. See [both blind trials](FRONTIER.md) for an alternative based on the two ends of the bar.
