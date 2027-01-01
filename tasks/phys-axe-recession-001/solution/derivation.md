### Reconstruct the edge

The working end must be aligned on stone that did not break off. Do this on the two faces together. Fit surface normals on the back of the start plate. Match the collar 21–33 mm behind the end under either roll and several axial translations. Refine the best rigid motion using point-to-plane distances with smaller weights on large residuals. Shoot rays through each aligned surface in the start frame and integrate on both sides. The lower part of the images is used for alignment only.

For a proposed early record, count cells where a later plate has more stone along the ray by over 0.35 mm. The cutoff here serves to suppress registration noise in an ordering method. It is not a scoring threshold. Compare every early record with every record after it, including the late group. Of the 3,024 ordered prefixes, **FBHG** alone has zero such cells. FHBG incurs 2,385. No other prefix has fewer than 25,468. This calculation uses the 12-sample/mm reconstruction in the solution, not the original scan file names.

The key comparison is B against H. There is a chip toward one shoulder of H. On a finer reading the thickness difference exceeds 0.35 mm over about 16.56 mm² in one direction and nowhere in the reverse direction. The integrated volume of the whole window alone is misleading for this pair. Even the full-scan fits suggest a small apparent gain on one side. This is an estimate from two independently acquired surfaces, not deposition of new stone.

### Check against the complete scans

All ten PLY files in the [WEAR deposit](https://doi.org/10.5281/zenodo.15610539) are used. The experiment is described as covering wear states 0–10. Its ZIP has no state 5. Keep the whole early series and pool the last five because their edge positions differ by amounts comparable to the fit uncertainty.

The labels are in the acquisition names. Separately, fit the original 3D tool bodies to state zero using points 37–137 mm back. Those points mostly lie outside the supplied plates. Sample the extremal intersections of the transformed triangles at 32 samples/mm. The grade uses differences of these measurements rounded to five decimals, with separate medians for each side at the end. The table shows the same results to two decimals.

| Transition | Left mm³ | Right mm³ |
| --- | ---: | ---: |
| start to F | 97.11 | 20.04 |
| F to B | 363.49 | 286.69 |
| B to H | 4.39 | −8.37 |
| H to G | 77.34 | 73.76 |
| G to late | 183.20 | 185.95 |

The second integrator clips triangles to each region. It sums projected signed triangle areas times mean depth. The closing faces parallel to y make zero contribution to this integral. Its largest disagreement with the sampled envelope is 1.77 mm³ per side. Both integrators use the same poses. The solution independently estimates poses from the released depth maps only.

### Tolerance and controls

Shifting each non-reference fit independently by a half pixel in one of four directions, or leaving it unchanged, gives a 99th percentile total absolute discrepancy of 83.03 mm³ in 10,000 trials. The largest observed is 108.94 mm³. Allow 120 mm³ over the series to include integration uncertainty and a small margin beyond this stress test. This is about 9% of the absolute change budget. The score compares errors of signed differences, so opposite errors cannot cancel.

Six collar and resolution choices crossed with three ordering thresholds all give FBHG. The integrated errors span 71.10 to 84.74 mm³. Five of 26 single-feature sort directions do recover the chronology, including outline area. Chronology on its own would be a weak question. Using even the correct order without registration gives an error of 1,866.23 mm³. The quantitative reconstruction is essential.

Run with the original ZIP in SOURCE, and Python with NumPy, SciPy and Pillow.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets

The audit enumerates the prefixes and reports shifts and collar checks. The reader-facing solution uses no source records, reference poses or labels.
