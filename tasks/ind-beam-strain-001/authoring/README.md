# A strain gauge you cannot see

The second bending mode barely moves the silhouette. Its curvature near the gauge is large enough to rival the strain of the fundamental. Even a perfect estimate of the first tone with the other tone set to zero has 69.6% vector error.

## What the camera measured

Use Test 2b from [the original release](https://doi.org/10.5281/zenodo.22723484). It has a calibrated full-span view of the impact response and a dedicated strain comparison in the authors' analysis. We take the first 0.500 s of the interval used in both `main_run_test2b_new.m` and `strain_comp.m` (16.500–17.000 s, excluding the endpoint). The retained rows 56–103 cover the moving edge across the full width of the DAVIS240C. All 62,773 events there are retained, including off-beam events. Each polarity has at most one event per pixel per time bin.

The camera-plane coordinates come from the corresponding world-points file. The optical transform uses the authors' longitudinal origin at 0.235 m and positive displacement opposite the camera's vertical coordinate. The height origin is arbitrary. Fitting the map to one observation per distinct pixel, without times or event counts, gives maximum calibration residuals of 0.122 mm along the beam and 0.008 mm vertically at the source pixels used in the fit. The polynomial table is the only auxiliary input.

## Independent label

The two source scripts assign a time offset to each experiment. We take 9.155 s from the optical alignment in `main_run_test2b_new.m`. That selects samples 14,690–15,689 (zero-based) of the LabVIEW file `sensor data/test2b.txt` at 2 kHz. `strain_comp.m` identifies SG1 with column five, sets the station to 234.3 mm and doubles the bridge reading. The fit includes an intercept, so subtracting a constant from the raw channel does not affect the answer. The two basis frequencies specify the same projection for the instrument and the optical reconstruction. No predicted strain is used to set the gauge values.

We express phase at the first positive fundamental maximum. This avoids comparing raw phases at unrelated clock zeros. Moving the sensor interval can still change the answer because the ringing decays. The second script uses 9.170 s. `clock.json` records every sample offset between the two settings, inclusive. Across all 31, the largest change in the measured vector is 7.8%. The optical solution passes all 31 and both visual trials fail all 31. The closest visual-trial score over this interval is 31.2% error.

## Optical reconstruction and scale

Use the leading edge of the bright strip, where red events report increasing intensity. The beam moves through the same pixels many times. Fit an unknown static cubic profile and both time quadratures of two clamped-free Euler–Bernoulli shapes to the event coordinates. The first dimensionless roots are 1.875104 and 4.694091. This gives one linear system for all times and all visible stations. A robust residual cutoff of 1.5 mm is close to the local pixel spacing. The second spatial derivative of each shape, evaluated at the gauge and multiplied by the surface distance from the neutral axis (0.5 mm), gives the strain coefficients.

The fitted tip amplitudes are about 10.3 mm and 0.46 mm. One pixel near the gauge is about 1.4 mm. A direct second difference on a single frame would bury the smaller mode in quantization noise. After the joint fit the optical error is 11.6%. Even and odd sensor columns give 12.6% and 11.5%. Moving the assumed gauge or length one pixel in either direction gives 10.6–13.1%. Reassigning every event to either endpoint of its 0.5 ms bin has negligible effect on the crest-referenced vector. The 25% norm allowance leaves room for these errors and the clock discrepancy together. Errors of the two blind answers exceed 30% even with the other clock setting.

## Another camera placement and another gauge

The source's strain comparison covers two experiments. We used Test 2b to build the task and reserved Test 1b for a check of the fixed solution. Each test uses the first 0.5 s from the optical script's `tmin` and the clock offset in that script. The Test 1b camera has a different origin. We apply its published coordinate transform, take the same rising events and keep the two mode shapes, frequencies, fit settings and 25% criterion fixed.

| Camera record | Window (s) | SG1 at 234.3 mm | SG2 at 44.2 mm |
| --- | --- | ---: | ---: |
| Test 2b | 16.5–17.0 | 11.62% | 13.43% |
| Test 1b | 6.7–7.2 | 13.12% | 10.68% |

Only the top left result is scored. The second gauge checks the spatial derivative at a different point on the beam. At SG1 the real component of the fast mode changes sign between impacts. The optical estimate follows that change. The complete vectors and hashes of the source files are in [transfer.json](transfer.json).

## What makes a difference

`controls.json` includes all 75 local polynomial fits. These use the same calibrated coordinates, frequencies and thickness. They differentiate fitted polynomials of degrees two through six across five spatial windows with rising events, falling events or both. The best error is 36.7%. Knowing the frequency peaks does not determine the curvature.

The contrast edges behave differently. With the modal model the falling events alone give 32.6% and pooling both polarities gives 25.7%. The rising events have lower residual scatter, about 0.55 mm versus 1.05 mm on the falling edge. The rising-edge solution stays inside tolerance without robust reweighting and across all reported cutoffs and span exclusions. This is important when comparing solutions that treat every reported event as the same moving point.

### Which edge would an observer choose?

Withhold every fourth sensor column, cycle the omitted residue through 0–3 and fit each polarity to the remaining columns. In Test 2b the held-column median displacement errors are 0.400–0.429 mm for rising events and 0.711–0.745 mm for falling events. In Test 1b they are 0.765–0.791 and 1.027–1.064 mm. The lower-error polarity is the same in all eight comparisons. This choice uses only the camera.

Carry the best of the 75 generic settings (rising events, cubic, 240 mm half-width) across both gauges on both records. With the same 25% criterion, it misses all four readings (36.74% and 37.24% on Test 2b, 89.24% and 26.48% on Test 1b). The modal fit passes all four. [Polarity and station comparisons](polarity.json)

## Blind evaluation

Two fresh GPT-6.3 Astra High sessions used identical files, local Python tools and no search or external network access. Windows MXC denied the outbound socket probe with 10013. Neither session received feedback from the verifier. The two errors are 37.42% and 32.69%. Both recovered a substantial fundamental but underestimated the faster contribution and gave its imaginary component the opposite sign. The prompt-only and prompt-plus-calibration sessions also scored zero. `runs.json` contains settings, input hashes, isolation results, tool counts and links to the four saved answers.

## Reproduce

From the task directory, set SOURCE to the extracted directory containing the folders `event_data_25032019` and `sensor data`. Use Python 3.11, NumPy, SciPy and Pillow. The builder uses five files from the original deposit. To check the other recording, include the Test 1b files listed in [transfer.json](transfer.json).

```bash
python authoring/rebuild.py "$SOURCE" /tmp/beam-check
python authoring/controls.py
python authoring/transfer.py "$SOURCE"
python authoring/polarity.py
python authoring/polarity.py "$SOURCE"
```

The builder writes a fresh assets directory, measured key and clock sensitivity table. The controls read the released PNGs and the saved model answers. The first polarity command uses just the released film. The second adds Test 1b and checks the optical estimates against both measured gauges. Compare PNGs by decoded pixels across Pillow versions.

## Replay the archived grades

From the task directory, run `python authoring/regrade.py` with Python 3.11. It verifies the question, each run's input set and all four answer files against [runs.json](runs.json), then invokes the shipped grader and compares every metric.
