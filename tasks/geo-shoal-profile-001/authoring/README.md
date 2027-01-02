# Where does the seabed rise?

## One survey line

The four sheets preserve the first 1,024 exposures of the Duck record, covering the entire camera grid. Work at a round offshore station (x = 300 m) where few waves break. Foam locates a breaker line nearer shore and gives little guidance here. The 50 m station interval uses every second survey row. Omit the two boundaries and the pier itself, retain both shoulders of the pier, and average over the five native cross-shore nodes of each 40 m aperture. One RMS score covers the entire section.

The [4TU deposit](https://doi.org/10.4121/17012204) contains the separate video and bathymetry records. The [field study](https://doi.org/10.3390/rs13234742) describes the camera geometry and hydrodynamics. The [authors' data reader](https://github.com/MatthijsGawehn/COCOS/blob/c6a26f68fd647fe720bd1d025f6bba428d6801f0/cocos_map/Data.py) specifies the Duck water level of +0.077 m. Convert bed elevation to positive depth with 0.077 − zi. There is no estimated vertical offset in the grader.

## What the waves measure

The wave crests cross the transect at changing angles. Compare rows 10–90 with rows 110–190 around columns 40–48. One row-by-time trace measures a component of the wave number, so a change of direction looks like a change in depth.

1. Work in seven overlapping, Hann-tapered blocks of 256 frames. Resolve the short-wave band between 0.125 and 0.26 Hz. Very long swell sees a larger footprint than the aperture. At the high end, even a 10 m baseline approaches phase wrapping.
2. Measure the complex cross-spectrum between pixels 10 m apart along each axis. Sum in time and smooth in space with a longer window along the coast. The argument gives two signed phase increments. Divide both by 10 m and take their vector norm k.
3. Pick one band for the whole line by the median product of the two directional coherences in an offshore rectangle. The peak is at 0.1875 Hz. With angular frequency ω, invert ω² = g k tanh(k h) as h = atanh(ω²/(g k))/k. For positive k the right side of the dispersion equation increases strictly with h. None of the 90 scored nodes invokes a depth clamp.
4. Read the five depths at the survey coordinates and average. The recovered profile reaches 0.262 m RMS. It underestimates the deep pocket at y = 550 m and places its broadest maximum near 200 m. It recovers the sharp fall by y = 700 m.

The field inversion estimates the finite-depth branch in the presence of currents, reflections and irregular illumination. A uniform current could bias the absolute depths. The independent bed survey measures this residual directly.

## Scale and sensitivity

At 4 m depth the selected waves have a wavelength near 30.24 m, about six spatial samples. Their 10 m phase increment is about 2.08 radians. A depth change of 0.30 m shifts this increment by 0.058 radians, smaller than a tenth of a pixel of travel. The estimate pools many crests over 512 seconds.

The supplied survey rmse field at the 90 nodes has median 0.021 m and maximum 0.128 m. Keeping the selected frequency fixed, even and odd blocks separately move the full profile by 0.182 and 0.178 m RMS. A 0.30 m allowance exceeds these scales while still resolving the alongshore relief. Even the optimal constant and straight line fitted to the entire answer key miss by 0.509 and 0.444 m, respectively.

| Test on the same input | Profile RMSE |
| --- | ---: |
| Best affine fit to mean, maximum or temporal standard deviation of brightness | 0.463 m |
| Best of nine strip delay estimates with shallow-water speed | 0.507 m |
| Selected band but only cross-shore phase | 0.808 m |
| Both directions, shallow-water speed | 0.624 m |
| Average of all short-wave bands | 0.305 m |
| Both directions, coherent band and finite-depth dispersion | 0.262 m |

Six of seven spatial smoothing choices pass at 256 frames. Changing the block to 240 or 272 frames moves the peak toward 0.20 Hz and gives 0.405 or 0.377 m. Doubling the phase baseline to 20 m wraps the wave phase. The first and second 512-frame halves alone give 0.553 and 0.352 m. See controls.json for all settings and signed errors.

## Temporal transfer

The scored images contain the first 1,024 frames. Applying the same solver to the remaining 1,024 frames yields 0.328 m RMS against the same survey. The whole 2,048-frame recording gives 0.288 m. The second half alone exceeds the scoring tolerance. The survey line, thresholds and scoring inputs stay fixed for this check. Run [second_half.py](second_half.py) with the source directory to compare the three intervals.

### Stability without committing to one spectral peak

The peak moves between Fourier bins as the block length changes. We checked this after observing the original sensitivity, with the survey, scoring line and 0.30 m limit fixed. Both supplemental methods keep the same 0.125–0.26 Hz band and use all three block lengths (240, 256, 272). Neither fits an offset to the measured depths.

[Common grid](common_grid.py) interpolates each spectrum onto a 1,024-point grid and averages the complex coherences before selecting a peak. [Broadband](broadband.py) estimates depth at each propagating frequency. A bin receives more weight where phase is coherent and where wave number is sensitive to depth. The weight is proportional to the squared dispersion slope divided by a phase-variance proxy. Take a weighted median per pixel, then average the three block-length estimates. This limits the influence of extreme depths near the deep-water asymptote.

| Reconstruction | First 1,024 | Last 1,024 | All 2,048 | Passing 1,024-frame intervals |
|---|---:|---:|---:|---:|
| Original single peak | 0.262 m | 0.328 m | 0.288 m | — |
| Common grid, single peak | 0.229 m | 0.275 m | 0.248 m | 3/9 |
| Broadband weighted mean | 0.302 m | 0.311 m | 0.299 m | 6/9 |
| Broadband weighted median | 0.278 m | 0.280 m | 0.289 m | 9/9 |

Intervals begin every 128 frames. They overlap and share the same bed survey. The median method gives 0.263–0.293 m on the specified line. Applying it unchanged to the 20 interleaved stations gives 3/9 passes. Shifting the line 50 m shoreward gives 0/9 and 50 m seaward gives 8/9. These checks locate the region of reliable recovery. [Common-grid results](common_grid.json) · [Broadband results](broadband.json)

## Blind evaluation

A fresh GPT-6.3 Astra High run fitted dispersion with local tools. It recovered much of the profile shape but underestimated all nine stations before the pier. The mean signed error was −0.326 m, and 8/18 stations lay within 0.30 m. Profile RMS was 0.388 m. A second fresh session with the same frames, instructions and scoring underestimated those same nine stations. Its mean error was −0.352 m, with 7/18 within 0.30 m and 0.410 m profile RMS. Both runs scored 0. A separate prompt-only run had 6/18 within 0.30 m and 0.473 m RMS. There are no auxiliary metadata files. The four PNG sheets have identical dimensions and no text fields.

All three runs used Codex CLI under Windows MXC with outbound access denied and web search disabled. The first tool call checked the network-disabled flag and received WSAEACCES (10013) on a TCP probe. See runs.json for input hashes, flags, durations and tool counts. Only the public inputs were copied into either visual run.

## Reproduction

From the task root, put the two original MATLAB files in a separate directory. The rebuild verifies both deposit MD5 checksums, the full XX and YY coordinate arrays, the frame interval and the survey grid. Compare decoded pixels if your PNG library produces different compressed bytes.

~~~sh
python authoring/rebuild.py /path/to/duck /tmp/duck-rebuild
python authoring/diagnose.py
python authoring/second_half.py /path/to/duck
python authoring/common_grid.py /path/to/duck
python authoring/broadband.py /path/to/duck
~~~

The diagnostic reads the packaged images and the independent key. The reference solver reads the four sheets alone. Without an argument each of the two additional scripts also runs on those sheets alone and prints an answer object. With the original directory supplied, each reconstructs every comparison before reading the survey.

## Replay the archived grades

From the task directory, run `python authoring/regrade.py` with Python 3.11. It verifies the question, each run's input set and all three answer files against [runs.json](runs.json), then invokes the shipped grader and compares every metric.
