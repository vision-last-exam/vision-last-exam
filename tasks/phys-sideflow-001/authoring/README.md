# A flow meter pointed across the tube

The pump runs for a cycle in 0.8 s. In the supplied measurement the axial channel is missing. The visible channel points across the tube, and some of the liquid moving towards smaller columns appears to move towards larger ones. Both effects matter when measuring an absolute rate.

## Measurements

Use [Pravdivtseva and Bautz](https://doi.org/10.5281/zenodo.14981710), M4, the printed 16-wire replica. Its two velocity ranges differ by a factor of ten. The low range resolves the weak lateral motion. The separate high range measures the much faster axial motion. Both scans cover 20 phases at 40 ms intervals on the same grid. The deposit specifies the pump setting of 4.2 mL/s for this experiment.

All indices below are zero based. In each REC file use the corresponding XML to restore slice order. The first stored slice is number 54 in the scanner's one-based numbering. Native rows are the section index, native columns are x and sorted slices are z. Use the XML velocity encodings and rescale factors. The high-range magnitude filename includes “80venc”, but the phase XML, the actual rescale slope and the deposit description agree on 50 cm/s.

- **Public input.** Low-range scan 20, entire AP cycle and one FFE magnitude at the first phase. The 80 sections cover rows 230–309 of the gently curving inlet, columns 120–183 and slices 36–77. The bend is unresolved by a single tile. Pixel codes are lossless.
- **Reference.** High-range scan 19, FH phase channel and its own FFE magnitude. Fit a blurred circular wall on each section. Integrate the axial component over the lumen with one reconstructed slice pitch of padding to include the partial-volume rim. The conversion from cm/s times mm² to mL/s is 0.01. Use the median rate across rows 240–300 at each phase. The mean before calibration is 4.1121 mL/s. Apply a single scale factor to match the published delivery. Neither AP measurement enters the reference.
- **Time base.** Trigger zero is local to each scan. Only the cyclic order is shared. Scoring minimizes over integer rotations, retaining amplitude, time direction, mean and phase spacing.

## Where the absolute scale comes from

Let W be velocity in the direction of decreasing section coordinate y, and U the measured velocity towards increasing x. Let C(y) be the x centroid weighted by W. Integrating the first x moment of incompressibility across an impermeable section gives

```
d(Q C)/dy = - integral U dx dz .
```

The total volume rate Q is constant along this rigid unbranched segment at each phase. A straight tube would give no leverage. Here the core shifts by several grid cells within the slab, so the cumulative lateral transport has a measurable slope against C.

In the bright core the lateral drift is towards smaller x. Lift the wrapped positive tail there by one period. Estimate C with the cycle-averaged lateral-transport centroid, an approximation for nearly parallel streamlines. Fit a line at each time with an intercept for the integration constant, downweighting sections with little lateral transport. The phase lift and the centroid estimate use only the released images. Changing the threshold from 90 through 115 to 140 and using one to three pixels of support padding gives nine passes, with RMS errors of 0.078–0.191 mL/s. Without the phase lift the error is 0.447 mL/s.

## Resolution and independent checks

The limit is half the measured pulsation RMS. In absolute units this permits 0.281 mL/s and requires explaining at least three quarters of the reference variation, including any bias. Even a constant curve with exactly the correct delivery misses by 0.562 mL/s. Moving the independent wall boundary from zero through 0.5625 mm of padding and repeating the measurement on rows 228–239 and 301–315 changes the reference by at most 0.077 mL/s RMS. These station checks use the same scan.

The default image estimate is within 0.116 mL/s. A first-half fit alone gives 0.299 mL/s. A second-half fit gives 0.261 mL/s. On the previously unused 50 cm/s AP channel, the same estimator with only the velocity range changed gives 0.458 mL/s RMS at the common trigger. The weak transverse velocities occupy a much smaller fraction of this range. The result supports the low-range exercise and limits transfer to high-range lateral data.

## Comparisons and blind evaluation

Across 45 configurations of masks, padding and ordinary time or column phase unwrapping, direct transverse sums never pass. Three additional approximations convert transverse transport to axial flow using the tube geometry. Endpoint displacement passes 6/45, local tangent fitting 0/45 and the median local ratio 4/45. Each uses an explicit physical projection.

Two separate GPT-6.3 Astra High sessions returned curves with the correct pulse shape but low absolute delivery. Their means were 3.898 and 3.837 mL/s, with RMS errors of 0.318 and 0.375 mL/s. Both score zero. The prompt-only run misses by 1.030 mL/s. There are no auxiliary files. Code execution was enabled. In each Windows MXC workspace the networking option was disabled, web search was off and a socket probe returned WSAEACCES (10013).

The first result is close. Using the nominal 250 mL/min convention changes the errors to 0.285 and 0.342 mL/s, both still misses. Using the uncalibrated scan mean in place of the pump delivery would give 0.233 and 0.288 mL/s and the first answer would pass. The grading reference uses the pump-calibrated waveform stated in the task.

### Is the error in the pulse or its absolute scale?

After cyclic alignment the squared error splits into squared mean bias plus the variance of the residual. Bias accounts for 90.5% and 94.0% of the two model errors. If the mean were supplied, the residual shape errors alone would be 0.098 and 0.091 mL/s. The task requires absolute volume delivered per unit time.

Use every combination of the four lumen paddings and three axial station ranges already listed in [calibration.json](calibration.json). Recompute the half-pulsation limit separately for each waveform. The [deposit](https://doi.org/10.5281/zenodo.14981710) specifies a 4.2 mL/s pump setting and a 0.8 s period. The 250 mL/min column tests sensitivity to a nearby scale. It is not a second pump measurement.

| Delivery convention | Image reconstruction passes | First High passes | Second High passes |
|---|---:|---:|---:|
| Published setting | 12/12 | 0/12 | 0/12 |
| 250 mL/min | 12/12 | 0/12 | 0/12 |
| Unscaled axial integrals | 6/12 | 9/12 | 6/12 |

The raw means range from 3.747 to 4.282 mL/s as the mask includes more of the partial-volume rim. Holding the original shape fixed and varying its scale, the upper passing means for the two blind answers are 4.159 and 4.098 mL/s. The score depends on the specified calibration. [All readouts and intervals](delivery.json)

## Reproduction

From the task directory with NumPy, SciPy and Pillow installed, run

```sh
python authoring/rebuild.py /path/to/4D_flow_MRI.zip
python authoring/controls.py
python authoring/delivery.py /path/to/4D_flow_MRI.zip
```

The first command checks the scanner metadata and every released pixel, rebuilds the answer within 0.00001 mL/s, and checks the source hashes. Only the first phase is read from each magnitude series. The second replays both visual submissions and the prompt-only answer, then reproduces the controls and sensitivity results. The third command reads the axial scan to reproduce the calibration table.

## Replay the archived grades

From the task directory, run `python authoring/regrade.py` with Python 3.11. It verifies the question, each run's input set and all three answer files against [runs.json](runs.json), then invokes the shipped grader and compares every metric.
