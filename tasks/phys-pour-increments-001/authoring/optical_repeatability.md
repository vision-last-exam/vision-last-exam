# Optical repeatability at the prescribed centres

The 18 mL scoring tolerance covers the fixed-time strip perturbation with
a one-row allowance at each endpoint on all 19 scheduled calibration pairs.
The largest change is 14.90 mL. An alternative optical measurement differs
by at most 16.44 mL on those same pairs. These checks evaluate an existing
tolerance. They neither determine a unique cutoff nor establish absolute
volumetric accuracy.

## Reproduce

Place `optical_repeatability.py` beside `optical.py` and `captures.json`.
Use the original MP4 directory and run the two modes separately. For a
script stored elsewhere, append `--authoring /path/to/authoring` to each
command before redirection.

```sh
python optical_repeatability.py /path/to/videos calibration > calibration.json
python optical_repeatability.py /path/to/videos questions > questions.json
```

Tested with Python 3.11.13, PyAV 14.2.0, NumPy 2.2.6 and SciPy 1.15.3.
The script checks every source SHA-256 and decoded frame count. It decodes
only video, reproduces the green-channel registration and calls
`optical.direct` on five strips. It reads no answer file, model output,
manual level trace or solver estimate. The calibration branch uses only
the camera metadata for the seven reference recordings and the reference
schedule. The question branch uses just the camera and two frame indices
from each question entry. All reported changes are absolute and in nominal
mL before rounding. Rounding a reference to two decimals can add at most
0.005 mL.

## Fixed-time test and separate stresses

One registered row represents π × (6.5/2)² / 10 = 3.318307 mL, so 18 mL
corresponds to a difference of 5.42 rows. For camera-specific centre
indices a and b, take the difference of the two five-strip median rows.
Compare each perturbation with this difference. Use all within-recording
pairs of the 20 scheduled calibration centres, six triples and one double.
This gives 19 pairs sharing seven recordings. Repeated centres and
overlapping strips make the comparisons dependent.

- **Strip omission.** Drop one of the five strips at each endpoint
  independently. Take the median of four remaining strips at each end.
  Report the largest absolute change across all 25 combinations.
- **Strip omission with row allowance.** Add two registered rows (6.637 mL)
  to the preceding maximum. This models an extra one-row localization
  error in opposite directions at the two ends. It is an explicit stress
  assumption, not an estimated confidence interval.
- **Time jitter.** Using all five strips, independently shift each endpoint
  by −1, 0 or +1 video frame. Take the maximum across nine combinations.
  The task itself uses fixed centres.
- **Combined.** Evaluate all 225 combinations of omissions and time shifts,
  then add the same two-row allowance.
- **Local edge.** Estimate each endpoint independently from a 21-frame
  window. For each of 13 neighbouring centres, calculate the nine-frame
  temporal standard deviation at each pixel, take the median across
  columns 7 through 56, and smooth vertically with a two-row Gaussian.
  Choose the row from 24 through 135 maximizing the difference between
  log(1 + mean activity) in the 12 rows below and above the boundary.
  Use the median of the 13 estimates. This detector looks for the leading
  edge of motion, whereas the reference tracks a moving surface and its
  centroid. Only changes in level are compared. A constant vertical
  offset cancels. The local detector was developed on calibration video,
  then held fixed for all questions. Both methods share the same pixels
  and camera registration.

## Results

Each cell gives the maximum change in mL and the number above 18 mL.
The grid applies all 12 timing patterns from `schedule.py` to each
calibration recording. It crosses starts of 30, 34, 38 and 42 percent with
ends of 70, 66 and 62 percent, rounded to frame indices. It overlaps the
scheduled pairs and probes additional times. The last column is a
separate sensitivity check of all 12 original questions in their given
order, with no changes to their indices.

| Check | Scheduled calibration (19) | Calibration grid (84) | Questions (12) |
|---|---:|---:|---:|
| Strip omission | 8.27 (0) | 13.00 (0) | 5.10 (0) |
| Strip omission with row allowance | 14.90 (0) | 19.64 (4) | 11.74 (0) |
| Time jitter | 5.66 (0) | 6.86 (0) | 6.41 (0) |
| Combined | 18.58 (1) | 25.27 (8) | 13.86 (0) |
| Local edge | 16.44 (0) | 238.49 (17) | 9.66 (0) |

The combined check exceeds 18 mL on calibration camera 20 at frames 127
and 199. All four grid exceedances for strip omission with row allowance
share frame 241 of camera 21. On camera 24 at frame 157 the local detector
selects its search boundary at row 135 while all five tracked strips are
near row 75. This yields the extreme discrepancy for frames 86 and 157.
No failed case was removed. On the fixed questions, q05 has the largest
strip sensitivity and q11 has the largest jitter, combined change and
local-edge discrepancy.

These results support repeatability at the selected times. They also show
why the same tolerance cannot be assumed at arbitrary times or under all
tracking methods. A bias common to the registered videos or a departure
from the specified cylindrical model would require an external measurement
to quantify. The checks say nothing about the precision of acoustic
inference.
