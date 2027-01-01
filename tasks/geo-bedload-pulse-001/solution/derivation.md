## What is actually measured

This is the along-stream distribution of an entry cohort. Membership is fixed by the two observation gates. A resting bead, a bead already in the reach at the start of the movie and later arrivals can look just like members of the cohort. The analysis concerns dispersion during transit, not a count of all visible circles. The setup and segregation problem are described by [Dudill et al.](https://doi.org/10.1029/2018JF004847).

Use the original image orientation. The released LFR tracking matrices start at image 232000. In the [tracking archive](https://doi.org/10.5281/zenodo.14624102) the OL-ST tracks were subsequently modified by experts. These are curated trajectories observed on the same movie, with no separate instrument for the gate events. The exercise uses a complete, fixed time cohort. It makes no selection by visibility, tracking confidence or reconstruction error.

Group the 866 matrices using column 4 and keep trajectories extending from above 917 to below 102. Record the first sample below each gate and retain entries in frames 0 through 129. In entry order the resulting (identity, first included frame, first excluded frame) triples are

    22  10 220       24  13 244       26  16 275
    29  47 134       31  54 270       32  59 179
    33  64 204       34  70 318       35  72 314
    39  78 210       38  83 301       41 115 234

The first observation thus contains two beads at x = 885.802429 and 912.111389. At frame 117 all twelve are in the reach. At 312 only two remain. Sort the unrounded x measurements at each multiple of 13. All 172 values are in `tests/gt.json`. A second reconstruction in `authoring/confirm.py` follows the previous/next row pointers throughout the archive before checking the identities. It also compares the 325 compressed frames to the originals and verifies the two rounded logs.

## A construction from the visible inputs

1. Transparent coarse particles leave dark rings against a lighter interior and exterior. Correlate a circular ridge with flanking bands at radius 10, smooth slightly and retain local maxima. Treat all of these as candidates. An individual frame cannot say which twelve entered in the specified second.
2. Add the recorded entry and exit points as mandatory endpoints. Connect plausible positions one frame apart. Give each link its own flow balance, so passing through a candidate means selecting an incoming velocity and an outgoing velocity together. Penalize abrupt velocity changes, especially along the channel. Weak rims, vertical excursions and movement against the flow also incur costs. Allow a second particle at one detection at a cost, since superposition in this view is real.
3. Send one unit out of each entry and receive one at each exit, without specifying their pairing. The nominal problem has 97,634 possible transitions. Its linear relaxation yields integral decisions, including seven shared detections. If a relaxation is fractional the program solves the integer version. Collect all occupied x positions at the reporting times, counting entries and dropping exits. No identification at an unresolved crossing is needed.

## Why grade the distribution

With equal particle masses the sum of absolute displacements is minimized by pairing sorted positions on a line. If two assignments cross, uncrossing them cannot increase the sum. The metric is the particle-count-weighted mean of these one-dimensional Wasserstein distances. A tolerance of 5 pixels corresponds to roughly 1.25 mm, one quarter of the coarse diameter. Reporting the correct portion of the reach but shifting an entire cohort by one radius would already double the limit. Many spatially separated particles can overlap, so demanding exact identity through an overlap would measure something different.

With only gate records and constant-speed interpolation, the mean errors are 106.02 pixels in arrival order and 104.63 even with the true endpoint pairing. The strongest rings per frame give 201.87. Removing velocity-change costs while keeping the same detections, per-link restrictions and gate constraints gives 13.15. With the trajectory model the error is **3.54 pixels**. This is a distributional recovery. Nine individual rank errors exceed one bead diameter, including a 44.9-pixel miss at frame 130 (237 vs 281.901). Changing the velocity-change weight to 0.8 or 1.25, or the sharing cost from 2 to 1.5 or 3, gives 3.54–3.63 pixels. Omitting the strength cost after rim detection gives 4.24.

A limitation is sensitivity to the detection graph. Shifting the local-response threshold from 7 to 6 or 8 produces 9.59 or 9.22 pixels. Subpixel changes of the filter radius from the nominal ten pixels to 9.75 and 10.25 give 5.29 and 11.07 pixels. A weak or extra detection can redirect an entire path through a crowd. These alternatives are included in the audit. They are measurements of solver sensitivity and do not change the reference tracks or the scoring rule. The nominal 10-pixel radius follows the observed diameter. The supplied solver demonstrates one construction within tolerance, without claiming that every possible trajectory is determined uniquely.

## Reproduction

Use the LFR ZIP and MAT files in one source directory. The solution reads only the strips and the two gate logs. The stress tests read the measurement and pairing files to report discrepancies and the perfect-pairing control. Each audit row reports count, mean absolute error, root mean square error, largest error and count above 20 pixels.

    python authoring/build.py SOURCE check_build
    python authoring/confirm.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py check_build/assets
