# Orient a flow survey from two X-ray projections of porous glass

[PR #603](https://github.com/vision-last-exam/vision-last-exam/pull/603) asks for fibre connectivity and winding. Here independent measurements of fluid motion must fit the empty space behind transmitted intensities. [PR #503](https://github.com/vision-last-exam/vision-last-exam/pull/503) supplies a volume for registration. Here the detector sees only superimposed attenuations through the full specimen.

[Van der Merwe et al.](https://doi.org/10.5281/zenodo.22662746) released the 1ulmin background projections and tracked positions in the same scan frame. The local basis is defined by the recorded locations, independent of the brightness matching procedure. This is a recovery of an existing registration. Neither the particles nor the projections were simulated.

An excess of transmission in a radiograph is only weak evidence of a pore because it integrates all the way through the filter. Find a single rigid placement that explains the spatial distribution of tracers in both projections. The measured flow helps to distinguish contrast maxima with very different orientations. Neither projection alone localized the rotation in the reference experiment.

## Original coordinates

Run `python3 authoring/recompute.py path/to/1ulmin` from the task root on the extracted Porous_glass_processed_results archive with tifffile, SciPy, NumPy and OpenCV. Of the earlier 34 directions, use view 0 and the first direction closest to perpendicular (view 8). They correspond to native frames 0 and 200. The prior 34-view task and the full-volume prototype each had two successful trials. Their input and trial results are distinct. This two-view test follows an earlier ablation on the same specimen. There is no independent test-set accuracy claim.

Take the first observation within 55 detector pitches of the volume centre (zero-based row 57). Include all observations within 110 pitches of this local origin. Use the first two in that ball, rows 11 and 14, to fix local x and the positive side of the local xy plane. Their cross product fixes positive z. The columns of the resulting basis give the requested rotation. Divide positions and velocities by two to use the stated pitch. A prior draft with the complete static tomogram was solved by both testers. This version uses the measured background projections from the flow acquisition. Only this version is a candidate.

## Resolution and controls

An angular error of 5 degrees moves a point at the outer radius by at most 4.8 scan units, about one typical pore diameter. A random proper rotation passes with probability (a − sin a)/π for angular radius a in radians, below 0.004%. Even if one axis is known exactly, random uniform twist gives roughly 10/360.

## Competing explanations

Run `python3 authoring/controls.py`. With the default filter and only the first image, angular error is 9.41 degrees. With only the second it is 21.00 degrees. The two-view fit gives 3.48 degrees. In ten combinations of background smoothing and coarse search offset, two of the unfiltered winners are off by over 127 degrees. The stronger false fit at width 14 attains 0.6306 against 0.6226. Its mean tracer flow tilts 43.2 degrees from the flow axis, compared with 11.2 degrees for the competing fit. The solution uses a 30 degree tilt preference and the stated 28-unit origin bound. This tilt preference is a development heuristic, not a grading condition. Cutoffs between 15 and 40 degrees separate both false winners from the ten reported retained fits. All ten final errors are below 3.7 degrees. These checks describe the one measured case.
## What the two fits explain

The first two trials submitted rotations with errors of 9.19 degrees (A) and 2.60 degrees (B). They were not given the reference. Freeze their rotations, search translation separately and sum the contrast under both projected point clouds. With equal weights A scores higher at all five background widths. With a density exponent of −0.65, B scores higher at four of five widths. For the 10 pixel background scale this reverses the ranking from 0.524 versus 0.424 to 0.400 versus 0.433. A slower tracer can be recorded repeatedly. The contrast evidence depends on the model for those observations. Neither a single favourable filter nor this two-candidate check establishes uniqueness.

Run `python3 authoring/rivals.py` to repeat this comparison. For additional diagnostics, pass the 1ulmin folder separately to `python3 authoring/holdout.py` and `python3 authoring/check_pores.py`. On 32 further angles withheld from this version, B scores higher on 22. These correlated views were available when developing the previous version. Finally, allow each rotation a fresh translation search against the source 3D mask itself. Nearest-voxel checks put 356 of the 431 observations in pores under A and 405 under B, compared with 418 under the original registration. This mask is a reconstruction from the same experiment and is used only for diagnosis. The coordinate basis supplies the grade. The files fits.json and rivals.log contain post-trial estimates for these comparisons and are not runtime inputs.

The repeat estimates C and D missed by 1.95 and 4.06 degrees. The mask test, after a new translation search, puts 423 and 390 points in pores. This distinction matters for D. The simple two-image score at the same 10 pixel scale and −0.65 exponent locates a false translation on the other side of the cylinder. Holding that translation fixed reduces the mean contrast on the other angles to 0.033, compared with 0.382 for C. This is a failure of the diagnostic fit. Neither the trial submissions nor the grading rule include translation.


## Frontier model self-evaluation

Separate Codex sessions received only the task instructions and assets. Each had a network-denied shell with Python, OpenCV, NumPy, SciPy and FFmpeg. Web search was disabled by instruction (web_search = 0). All attempts were graded after submission. Both models belong to the same family.

- GPT-6 Astra, run 1, reward 0. Joint registration against both background-corrected images, density weighting and flow, then consensus of four fits. Quaternion norm 1.0. Fits differed by 1.1–2.0 degrees. Reported bootstrap median angular deviation 5.3 degrees.
- GPT-6.2 Astra, run 1, reward 1. Registered all 431 observations to both images with spatial cluster weighting for repeated positions. Omitting one of 20 regions at a time shifted the estimate by at most 4.4 degrees. The mean velocity mapped to (0.4602, 0.2563, −2.6423).
- GPT-6 Astra, run 2, reward 1. Used both views and projected tracer velocities. Reported 12000 broad-search fits and at most 1.98 degrees from the consensus for the selected estimates across scales. Verified quaternion norm and JSON.
- GPT-6.2 Astra, run 2, reward 1. Matched projected positions and velocities to bright ridges in both views. Across 32 spatial bootstrap fits, median and 90th percentile angular deviations from their mean were 2.4 and 6 degrees.
