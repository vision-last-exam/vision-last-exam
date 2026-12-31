# SIMS crossing evidence and checks

## Solvability reason

The measurements preserve each event's XY address and the relative intensities of selected flight-time windows; the reference spectra are off-junction calibrations, not paired spatial templates. Opposing outer strips give chemical ridge centroids, hence two axes and their intersection; assignment to two distinct tools minimizes a square-root composition distance. At the intersection, compare the retained fractions of tool-selective ions, or interpolate along a shared-dye pair's weak-fragment/high-TOF contrast, to decide which surface signature persists. On this selected set all pair minima are unique (minimum cost gap 0.00641), all orders agree with the log at native core radii 10 through 17, and the worst reference-junction error is 14.94 display pixels (tolerance 18).

## Source and independent key

See NOTICE for authors and CC BY 4.0 attribution. [Zenodo 5957472](https://doi.org/10.5281/zenodo.5957472): `data.zip` MD5 `8d0e8007129e3d1b33458af88f6e2886`, corresponding ELOG PDFs (1) `cf9fc93996f593b9144bac108dac6626` and (2) `ef5991586ff8ab57a10cb398a0608b71`. Use the recorded deposition directions and Table 3 of [the paper](https://doi.org/10.1016/j.forsciint.2021.111136), not the prediction, for the upper-tool key. The [repository manuscript](https://fulir.irb.hr/6879/1/forsciint.2021.111136.pdf) SHA-256 is `fc14816e1fcd93fcc40308f22eefffbf0e45b14d0a8d051809d6bf974eefa30e`. It is not bundled.

| ASC | Later / earlier | Panel | Left-right in raw XY | Native registered x,y |
|---|---|---|---|---|
|2001134|G/E|3b|E|60.98,61.74|
|2001136|G/A|2b|A|72.59,53.43|
|2001138|B/A|5b|B|55.51,72.75|
|2001140|A/B|5a|B|67.92,73.55|
|2001141|E/B|4a|B|64.04,69.25|
|2012078|BP4/BP1|6a|BP4|73.97,69.47|
|2012079|BP1/BP4|6b|BP1|77.23,65.20|
|2012082|BP5/BP2|9a|BP5|70.87,44.44|

A: fountain pen; B: Trodat Printy stamp; E: Pilot ballpoint; G: BIC ballpoint. BP codes denote visually similar blue ballpoints, not laser toner. All fourteen files are intersection data, not pure reference scans. Excluded failures 2001135, 2001137, 2001139 and BP2-over-BP5 (2012080, 2012087), and the poor map 2012081. Some included directions have **failed reverse directions**. The success criterion is specific to the selected fields, not proof that unknown order is always recoverable on these materials. Ink transfer, absorption and poor deposition can defeat the surface interpretation.

The ELOG does not contain XY labels. `register.py` measures the junction separately from the solver using the authors' published SIMS segmentation, not subjective point picking. Extract the ink classes by nearest panel palette, fit one ordinate-on-abscissa line to each trace's outer 22% on both ends, and intersect. Register the panel to the full scan by maximizing standardized between-class spectral contrast (normalized template correlation squared, summed over background/ink masks and four bands, excluding transition class) over D4, square side 96:2:128 and every integer translation. The best orientation is identity for the first campaign and code 7 for the second, i.e. the last three **swap axes**. The manuscript and the delivered images are different reductions of the same measurements, not independent acquisitions. Coordinates are operational registered estimates; the allowance of nine native pixels accommodates a broad, sometimes curved centerline and the figure rasterization/crop. No model predictions are used to set the point key.

## Conversion and leakage controls

`build.py` holds the explicit ROIs and windows. Bands 1–7, half-open, in recorded TOF bins:

- Setting I: 2276:2297, 2815:2834, 3318:3350, 6210:6270, 6330:6390, 7055:7110, 7640:7700. In particular 1, 5, 6, 7 are enriched on A, G, E, B respectively.
- Setting II: 1141:1158, 1725:1755, 1788:1868, 2024:2050, 3180:3218, 3520:3550, 3800:5200. Band 1 is substrate-sensitive; 5 and 6 show both traces, 2/4 and the broad late tail distinguish related formulations.
- Band 8 is every remaining event. No exact mass calibration or molecular identity is assumed. No pixel scrambling, quota, ranks, synthetic intensities or stochastic tie-breaking. Stored counts are tiny relative to the uint16 range; smooth or stretch for visualization only. Each native pixel maps to a 2×2 block centered at `2*xy+0.5`. A high-count acquisition artifact in 2001141 remains in the files; the estimator masks total counts above 300.

The 10 stacks represent **eight** different physical crossings. 2001136 and 2012082 each contribute two disjoint early/late subsets split by median recorded time (not row order). The two halves are correlated; do not count ten independent order trials. Guessing just the eight independent binary labels with otherwise perfect information would give 1/256, not 1/1024. Without given arm assignments a uniform guess of two ordered IDs and one upper per independent crossing is far less likely. Five displayed later traces run each way. Seed 52785 selected for balanced orientation and separation of repeat views; `records.json` records every D4 code (horizontal mirror for k≥4, then k mod 4 counterclockwise quarter turns), time interval and instrument alias. Reference values average equal-weight per-arm fractional spectra over native circular off-center ROIs, radius 10 or 13. They reuse off-junction events but expose neither spatial templates nor junction data. They are not external validation samples.

## Verification and limits

The shell oracle embeds `reference_solver.py` and reads only anonymous PNGs. It estimates the arm axes using smoothed fractional-ion profiles in two outer strips; uneven illumination can let a second ridge enter a strip, so retain the neighborhood of the count ridge there. For distinct inks compare core/arm fractional retention for the dominant reference markers; for shared dyes use the contrast `(fraction_2 + fraction_4) * fraction_7` and choose the closer arm in that scalar coordinate. This is a contrast index, not concentration or a calibrated mixing proportion. The weights in `checks.json` need not be in [0,1]. The windows and estimators were developed on these scans. The blind run means no access to the key or source at solve time, not an out-of-sample accuracy estimate.

Host NumPy 2.2.6, OpenCV 5.0.0: both solver entry points graded 1; absent answer graded 0. `test_grader.py` checked 27 negatives and 2 positives including the inclusive radius. All 80 additional D4 checks passed. All 88 16-bit files (1,149,067 bytes) have only IHDR/IDAT/IEND, YuNet 2023mar threshold 0.60/NMS 0.30 detected zero faces at native and contrast-expanded display levels. No Harbor container or external model score is claimed.

`audit.py` grants controls the **true junction and unordered tool pair**. It ranks the left-right and top-bottom outer strip means against the two references in one channel and assigns the core to the closer mean. TIC ties in the reference are broken lexically. Joint pair+order hits out of 10: TIC 4; bands 1–8 alone `[3,7,3,7,5,5,5,4]`; each divided by TIC `[5,7,3,7,5,5,5,1]`. All fail exact grading. On BP1/BP4, TIC got 0/2 jointly, and every raw band at most 1/2. Several raw bands **can orient the known pair** and some band/TIC ratios get both BP cases right. This does not establish impossibility for all single-band algorithms. No answer can be inferred from the example placeholders. A fixed upper-axis guess misses five cases.

## Reproduce from task root

Use an isolated interpreter and keep external files outside this package. `register.py` additionally requires PyMuPDF. Supply a nonexistent output directory and a new audit output path.

```sh
python3 -I authoring/register.py /path/to/article.pdf /path/to/data.zip
python3 -I authoring/build.py /path/to/data.zip /tmp/new_crossings
python3 -I authoring/reference_solver.py /tmp/new_crossings
VLE_WORKSPACE_DIR=/tmp/new_crossings VLE_LOG_DIR=/tmp/crossing_logs bash tests/test.sh
python3 -I authoring/audit.py /path/to/face_detection_yunet_2023mar.onnx /tmp/new_checks.json
python3 -I authoring/test_grader.py
```
