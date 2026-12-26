# Water levels in the wave tank

The [task](../instruction.md) asks which of six frames has the largest **simultaneous** water level difference across eight gauges. We used the gauge readings to establish the answer. The [reference solution](../solution/solve.py) uses only the six images and [calibration file](../environment/assets/calibration.json). It finds the same frame and both gauges, with an absolute error of **0.86679 mm** against the **1.00 mm** limit.

## Where the six images came from

Ginio and colleagues recorded mechanically generated waves with a polarization camera and eight wave gauges. We used experiment 30 from their [ScienceDB dataset](https://doi.org/10.57760/sciencedb.13968), recorded at location A on 20 December 2023. The [dataset paper](https://arxiv.org/abs/2410.22849) describes the apparatus. [NOTICE](../NOTICE) lists the authors and the CC BY-NC 4.0 license.

The experiment index, `data list (with file path).xlsx` (Sheet2), lists the L recording under `SW 1`. The gauge file is named `locA SW 3 (Fp08 Hs0035) L.txt`. We matched the records by date, location, L designation, peak frequency (0.8 Hz) and significant wave height (3.5 cm), then checked the timing against the signals.

We divided source frames 1022–1721 into 70 ten-frame clips. We looked for clips where the same two gauges remained highest and lowest at the peak across six candidate time offsets (6–8 and 16006–16008 samples). The peak had to stay inside the clip and shift by at most one frame. We also required each extreme to be at least 1 mm from its nearest competitor and the peak gap to exceed every gap two or more frames away by at least 0.5 mm.

Eight clips met these criteria. In seven, the two end gauges gave the largest difference. We chose the remaining clip, 1332–1341, because its highest level at the peak came from an interior gauge. We kept its first six frames, which include the rise and the first decline in the gap.

Source frames 1332–1337 became [`frame_00.tiff` through `frame_05.tiff`](../environment/assets/frames/). Only the filenames changed. Each file retains the original 2448 × 2048, 8-bit polarization mosaic captured at 32 fps.

## How we built the calibration

- **Gauge locations.** We checked `WG location 201223.xlsx` against the experiment index and reordered the coordinates from gauges 8–1 to 1–8. The longitudinal coordinate `x` decreases as the gauge ID increases. The records omit transverse positions, so we assume nearly unidirectional waves and treat the water level as constant across each fixed-`x` section.
- **Image coordinates.** We used the location A checkerboard photograph and layout drawing to fit a homography from the still-water plane to the image. The 94 matched corners gave an RMS reprojection error of 1.57 pixels. Projecting the points `(x, 120)` and `(x, 158)` in centimeters gives the two endpoints of each gauge's observation line in the prompt, rounded to 0.1 pixel. Gauges 1–3 lie beyond the board and require extrapolation.
- **Polarization reference.** The camera sees each of the seven intervals from a different angle. We computed the mean polarization signal for each interval as described below, then averaged it over 482 other frames from the same recording (225–706). These seven values in `reference_rad` approximate the signal for a level surface. The calculation uses neither the six task frames nor the gauge readings.

## How we calculated the ground truth

The gauges sampled at 128 Hz, giving four readings per 32 Hz camera frame. After the five header lines, the file contains 41,695 data rows, more than the 25,600 needed for 6,400 frames. We therefore estimated the starting offset `d`. For source frame `i`, we averaged rows `4i + d` through `4i + d + 3` for each gauge, counting from zero, and converted meters to millimeters.

For each offset from 0 to 16,095, we compared the seven polarization time series from frames 225–706 with the corresponding differences `h[j+1] − h[j]`. A positive angle change indicates a rise toward increasing `x`, while gauge IDs run in the opposite direction. We therefore selected the most negative mean Pearson correlation across the seven intervals, **−0.9759 at d = 7**.

Offsets 6 and 8 give the same winning frame and gauge IDs. A second strong match 125 seconds later (`d = 16007`, −0.9714) also gives frame 4, though `d = 16006` gives frame 5. The [scoring label](../tests/gt.json) fixes `d = 7`. This is an estimate from the signals, with no independent measurement of the camera trigger delay.

For each frame we subtracted the lowest of the eight mean levels from the highest. The instruments and the reference solution agree on both gauge IDs in every frame. We retain extra digits in the measured gaps so the arithmetic can be checked. They do not indicate instrument precision.

| Task frame | Source frame | Gauge data rows | Highest ID | Lowest ID | Measured gap (mm) | Estimated gap (mm) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1332 | 5335–5338 | 3 | 8 | 12.6258100 | 12.8091 |
| 1 | 1333 | 5339–5342 | 4 | 8 | 14.5115700 | 14.5240 |
| 2 | 1334 | 5343–5346 | 4 | 8 | 16.3980175 | 16.7442 |
| 3 | 1335 | 5347–5350 | 4 | 8 | 17.5576375 | 18.3421 |
| **4** | **1336** | **5351–5354** | **4** | **8** | **18.0950100** | **18.9618** |
| 5 | 1337 | 5355–5358 | 4 | 8 | 17.7308450 | 18.7162 |

In frame 4, gauge 4 measured 19.0828175 mm and gauge 8 measured 0.9878075 mm. Their difference was **18.09501 mm**. Gauge 4 rose again in frame 5, but gauge 8 rose by more, so the gap narrowed.

## How the reference solution recovers the gap

The reflected light carries information about the **slope** of the water surface. Multiplying each slope by the distance between neighboring gauges gives a height change. Adding those changes recovers all eight levels relative to the first gauge, which is enough to compare their heights.

1. **Separate the four channels.** `pool` reads each 2 × 2 cell as `p, q` on the top row and `r, s` on the bottom. It averages the 64 samples of each channel separately within every 16 × 16 pixel block. This preserves the intensity differences that encode polarization.
2. **Measure the angle change.** `sensor_features` samples 10 equally spaced subinterval midpoints between each pair of gauges at 20 transverse positions from 120 to 158 cm in 2 cm steps. It projects the points into the image, interpolates each channel bilinearly and computes the signed double polarization angle `atan2(q − r, s − p)` at each point. It averages the 200 angles per interval. The solver subtracts that interval's reference angle.
3. **Solve for slope.** `angle_response` estimates camera pose from the homography, a 12 mm lens, 3.45 µm pixels and a centered principal point. For a trial slope `m`, it projects the cross product of the surface normal `(−m, 0, 1)` and the viewing direction into the image. This gives a predicted mean double angle `A(m)` for the interval. `estimate` uses Brent's method on `[−0.2, 0.2]` to find the slope for which `A(m) − A(0)` equals the observed angle change.
4. **Recover relative levels.** Starting at zero for gauge 1, the solver adds `10 × m × (x[j+1] − x[j])` millimeters at each step. The factor 10 converts centimeters to millimeters. In frame 4, the mean angle for the interval between gauges 4 and 5 exceeds its reference by 0.03092 rad, giving a slope of 0.02726. The signed spacing is −12 cm, so the solver places gauge 5 about 3.27 mm below gauge 4.
5. **Compare frames.** `solve` computes the range of the eight relative levels in each frame and selects the earliest maximum. In frame 4, the estimated levels at gauges 4 and 8 are +6.5207 and −12.4411 mm relative to gauge 1. Subtracting them cancels the arbitrary height origin and gives **18.9618 mm**.

## Verification

An initial linear approximation gave 19.4823 mm, an absolute error of 1.38729 mm. We then used the numerical inversion above on the same clip. The [reference solution](../solution/solve.py) produced the following answer.

```json
{"frame": 4, "highest_point": 4, "lowest_point": 8, "height_difference_mm": 18.9618}
```

The [verifier](../tests/evaluate.py) requires an exact frame and both gauge IDs in the correct order. All three match. The absolute error is `18.9618 − 18.09501 = 0.86679 mm`, within the inclusive 1.00 mm tolerance, so **reward = 1**. This verifies solvability for this selected clip. The tolerance is a scoring choice, and the result does not establish accuracy on unseen recordings.

As a check without images, Codex received only the prompt and calibration. It guessed frame 0, gauge 1 highest, gauge 8 lowest and 20 mm, scoring 0. Only one of the 336 possible combinations of frame and ordered gauge pair is correct.
