# An inspection outside the scan window

A surface wave passes the detector, reaches the damaged region and returns. At 221.88 µs the changed signal is strongest at the lower right of the window. Its direction narrows the search. Its phase at different frequencies supplies the range.

![Direct pulse, registered return, estimated focus and inspection distances](evidence.png)

Tiles in the figure are zero-indexed. The two small panels use separate display gains. The reconstruction uses the original common scale.

## The experiment

[Open Guided Waves](https://doi.org/10.5281/zenodo.5105861) released full scanning laser Doppler measurements of an omega-stiffened CFRP panel. The [experiment description, section 2.1](https://pmc.ncbi.nlm.nih.gov/articles/PMC8987639/) puts the first 15.3 J impact at x = 0.38 m and y = 0.33 m. That reported strike coordinate defines the target. A different second blow enlarged the damage. The comparison here ends before that blow.

The original records cover a 483 by 483 grid at 1 mm spacing. Both inputs contain only the central 125 by 125 window of that scan, from 188 to 312 mm inclusive on both axes. Each uses the first 448 samples of the 100 kHz five-cycle experiment. The velocity increment is 1/256000 m/s. The impact lies about 153 mm from the source and 70 mm beyond the nearest corner of the released window.

The study used a hemispherical projectile of radius 25 mm. The task uses that length to define an inspection footprint 50 mm across. The inspector needs to cover the reported strike. The footprint does not describe the extent of the delamination. Any point in the specified tolerance disk is valid. A uniformly random centre on the panel passes with probability 0.79%.

## Recovering range as well as direction

1. Register the first 96 frames of the two surveys. For each 36-frame interval allow the repeated field to change in gain and by small offsets in time and position. Subtract the resulting fit. The integer shift of A is one row up and three columns left.
2. In the first 114 frames of A, fit a propagation phase slope from radial samples 24–57 mm from the centre. Short separations resolve phase wraps on longer ones. Retain the angular dependence and frequency dependence of these measured slopes.
3. For each proposed scatterer, add the outward and return path phases and the burst-centre delay. Combine the changed field coherently over 75–127.5 kHz, using a tapered time gate starting at frame 192. Smooth by a carrier wavelength and centre the connected half-height region containing the strongest focus outside the window.

The [image-only reconstruction](../solution/solver.py) puts the head at (398.84, 341.95) mm, 22.31 mm from the reported impact. A return from distributed damage can be displaced from the initial strike. Moving the gate start to 160 or 224 gives distances of 22.31 and 22.52 mm. Retaining frequency-dependent phase but averaging the directions also passes at 23.90 mm.

The direct field at 100 kHz gives a median wave number of 0.57525 radians/mm, or a wavelength of 10.92 mm. [Nine combinations](stability.json) of smoothing width (0.75, 1, 1.25 wavelengths) and relative contour height (40, 50, 60%) produce one connected focus each. Their errors span 21.92–24.26 mm. This measures the stability of the chosen region. Its offset from the strike is much larger than the 1 mm scan pitch.

## What simpler rules recover

[The control file](diagnostic.json) includes six wave speeds and two gate starts for an envelope travel-time search. All twelve use the same registered residual. The closest misses by 55.3 mm. Focusing the raw difference gives 41.1 mm. The post-impact survey alone gives 165.7 mm.

[The blind answer](visual.json) was (404, 340) mm. The model found the correct side, but its centre was 26 mm from the impact, one scan pitch beyond the 25 mm limit. The binary score is 0. The two centres in panel D show the size of that miss.

## Reproduction

From the task root, use the two unmodified archives named in [source.json](source.json). Extract them into a common directory. The replay checks the coordinate and timing files, the SHA-256 of each original velocity-file prefix through sample 447, and all 14,000,000 supplied velocities after quantization.

```sh
python authoring/replay.py /path/to/extracted
python authoring/controls.py
python authoring/stability.py
python authoring/evidence.py
```

The last three commands need only the task package. The impact coordinate enters the diagnostics after reconstruction.

## A new impact with the readout fixed

The first strike location was known when the connected-region rule was chosen. The nine bandwidth and contour checks above all describe that same strike. For a separate test I froze the [original solver](https://github.com/vision-last-exam/vision-last-exam/blob/6a5faa8b7c59c9a5de96f46ea08f2c11095c1043/tasks/ind-hidden-debond-001/solution/solver.py). The fixed rule uses Gaussian σ = 2π/0.575 mm, keeps the connected component above half the maximum that contains the exterior peak, and averages its pixel coordinates without weighting. The 25 mm radius stays fixed.

[The original archive](https://doi.org/10.5281/zenodo.5105861) includes a third survey, C, after a second physical blow. [Section 2.1 and Fig. 1a](https://pmc.ncbi.nlm.nih.gov/articles/PMC8987639/) put this blow 10 mm above the first, in the direction of increasing physical y. Array rows also advance in increasing physical y. I used the same 100 kHz burst, crop, time samples, quantization and solver for all comparisons. The two tests involving C share one strike.

| Surveys | Target | Raw peak | Smoothed peak | Half-height centre | Reward for centre |
| --- | --- | ---: | ---: | ---: | ---: |
| A → B | First strike, development | 26.57 mm | 24.70 mm | 22.31 mm | 1 |
| B → C | Second strike, held out | 149.97 mm | 147.80 mm | 121.06 mm | 0 |
| A → C | Second strike, cumulative change | 149.28 mm | 147.87 mm | 122.80 mm | 0 |

The primary comparison for the second impact uses the state immediately before it. In [the independent ultrasound C-scans, §2.2](https://pmc.ncbi.nlm.nih.gov/articles/PMC8987639/), the first small debond spreads across both stringer feet after the second blow. The dominant changed return has moved far from the strike. The same-panel holdout therefore fails to establish reliable strike localization. No parameters were changed after this test.

To replay, extract `OGW_CFRP_Stringer_Wavefield_SecondImpact.zip` into the same parent directory and run `python authoring/held_out.py SOURCE_DIR` from the task root. The [source manifest](second_source.json) fixes the solver hash, sampling files and velocity prefix. [All estimates](held_out.json) are recorded before rounding.

### What would count as a new first strike?

The [archive inventory](archive_inventory.json) lists all 18 velocity fields from the [three ZIP files](https://zenodo.org/records/5105861). Each survey contains five bursts (16.5, 50, 100, 200 and 300 kHz) and a 20–500 kHz chirp on the same panel. Changing the excitation repeats a damage state. Only A → B starts with an intact panel and ends after a single strike, and I knew that location when choosing the readout.

For a separate intact panel scanned before and after its first strike, [pair_check.py](pair_check.py) applies the fixed solver without reading strike coordinates. Use the same OGW 100 kHz acquisition, scan grid and contiguous HDF5 layout, with `coordinates.h5` and `time.h5` beside each velocity file. Record the printed SHA-256 before obtaining the strike coordinates from the experiment log. Compare it with the hash returned at scoring.

```sh
python authoring/pair_check.py predict BEFORE/data_z.h5 AFTER/data_z.h5 prediction.json
python authoring/pair_check.py score prediction.json X_MM Y_MM
```

The score uses the same inclusive 25 mm radius. An independent first strike remains untested.

## Blind trials on the released task

The new trials use the current instruction and all 28 original PNGs, with the same 25 mm disk. Both GPT-6.3 Astra runs had Python enabled in fresh Codex CLI sessions. Windows MXC disabled outbound network access, web search was off and the first command returned `ISOLATION 1 10013` before opening any input.

| Trial | Radial error | Error minus 25 mm | Reward |
| --- | ---: | ---: | ---: |
| [High, earlier wording](visual.json) | 26.00 mm | +1.00 mm | 0 |
| [High, isolated](isolated_high.json) | 25.30 mm | +0.30 mm | 0 |
| [xhigh, isolated](isolated_xhigh.json) | 18.03 mm | −6.97 mm | 1 |

The first trial used an offline instruction. It read “The laser only scanned the central window supplied here.” The current version says “You see only the central window of the laser scan.” The new High miss is smaller than the 1 mm scan pitch. xhigh passed and was closer to the measured impact than the reference reconstruction.

[Run records](runs.json) include the archived and isolated estimates, the nonvisual controls and the reference. Run `python authoring/regrade.py` to verify the [input hashes](input_hashes.json) and replay all six local answers.
