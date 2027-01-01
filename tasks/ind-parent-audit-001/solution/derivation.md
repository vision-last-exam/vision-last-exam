## What the mask means

Measure disagreement between a reconstruction made after cooling and the parent orientations actually measured at high temperature. The crystallographic criterion flags potential absorbed twins. It does not establish the origin of every discrepancy. [Collins et al.](https://doi.org/10.1016/j.matchar.2024.113656) discuss reconstruction errors and the effect of missing twins on measured grain size. The sparse survey, comparison window, 5° neighbourhood and map in this exercise are new analyses.

The high-temperature orientation field is subsampled on both axes. At four-micrometre pitch, 7,744 sites cover the specimen and 3,600 fall in the central 239 by 239 window. Earlier exercises gave full lines and asked for one connected region. Here the sampling budget is comparable to one line per 15 micrometres but the target includes **every** site of the full-resolution discrepancy map. Other pitches were evaluated in development. No part of the target is removed for low contrast or registration difficulty.

## Construction from the supplied images

Convert both angle fields to rotations. To compare rotations A and B, sum the fourth powers of the nine elements of AᵀB. This reaches 3 when the two frames agree up to a proper cubic symmetry, since every row has squared norm one. Permuting or reversing crystal axes changes no fourth power. It is easy to evaluate the score using fourth-order moments of the axes of each crystal.

Vote for translations from −14 to +14 micrometres in both directions in 49 overlapping windows. Combine the votes into an affine displacement and use the rotation residuals of compatible orientations to estimate stage rotation. The worked fit gives a displacement near (2.95, 7.58) micrometres at the origin and a shift of about −0.026 micrometres in y per micrometre to the right. It estimates the residual rotation from 3,938 matches. All these values are calculated from the supplied data.

Build a four-neighbour graph on the survey. Crossing a dark trough in backscatter quality is expensive. The local thermal relief contributes a weaker edge term. Give each site the rotation of the survey site with the shortest graph distance to it. On the registered reconstruction compare each inferred hot rotation with its estimated cold counterpart allowing crystal symmetries and the twin relationship. The solver tests every site against the prescribed five-degree neighbourhood and emits the central square.

The resulting mask contains 7,684 positives and intersects the dense measurement at 5,480. Its Dice overlap is **0.695785**. On just the 53,521 unsurveyed sites the overlap is 0.683136. Counting only observed positives yields 0.107097 on the full map. Copying the nearest grid value without image guidance gives 0.633932. Skipping registration gives 0.513135. The relief-only graph gives 0.610550. Quality alone nearly reproduces the combined solution after crystallographic alignment, so this task does not require both contrast channels to be independently informative. Changing the quality penalty from 200 to 50, 100, 400 or 1000 preserves a passing map. So do registration windows of 30 and 46 instead of 38 micrometres.

## Independent reference and tolerance

Calibrate only on the **exterior** of the central square. The source archive supplies another observation unavailable in the task, the child phase after cooling. Maximize parent-child consistency there to estimate the alignment to the dense hot scan. Alternate common stage and orientation-relationship fitting. Use that fixed alignment and the nearest reconstructed pixel to compare phase-1 measured austenite to phase-3 reconstructed austenite inside the square. All reference comparisons use the original angles before display quantization. The manifest records the transform.

Of 57,121 sites, 56,969 have two valid observations and 8,068 qualify. There are 742 four-connected components including isolated sites. No component selection enters the score. An independent parser starts from the two original CTF files. It builds the set of ideal twin rotations from the four body diagonals and all 24 proper cube symmetries, includes both quaternion signs, and queries distances in quaternion space. The 57,121 binary decisions agree with the build. Exactly 38 valid sites lie within 0.05° of the cutoff. The maximum angular error of the released sparse scan due to quantization is below 0.011°.

One hot cell is one micrometre. Translating the positive reference by a single cell along either axis, with no wraparound, gives overlaps of 0.67934 to 0.68215. Two cells give about 0.49–0.50. The acceptance level of two thirds permits an error comparable to the former on this boundary-rich map. This is a resolution-based loss budget for this exercise, not an industry accuracy specification. The metric compares sets directly, with no shift optimized during scoring. A one-micrometre change in the *cold* sampling location alone gives 0.817–0.835 since the hot orientations stay fixed. Varying the angular criterion between 4° and 6° gives overlap at least 0.945 with the reference.

## Reproduction

Put the [source ZIP](https://doi.org/10.5281/zenodo.10469461) in SOURCE. Python needs NumPy, SciPy and Pillow. Some Euler triples have a non-unique representation. The comparison and quantization check use the represented three-dimensional rotations.

    python authoring/build.py SOURCE new_build
    python authoring/confirm.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
