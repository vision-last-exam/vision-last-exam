### What the archive establishes

Liu et al. recorded removals separately in a controlled knapping experiment. The [publication](https://doi.org/10.1007/s12520-026-02510-9) describes the record and the [archived data](https://doi.org/10.5281/zenodo.18261895) link the scans to individual removals. In addition to the file groups, the authors' [attribute table](https://github.com/Raylc/scar-stratigraphy/blob/main/data/Nodule%20attribute.csv) explicitly records each member of the two refits as refitting the other. This cross-check comes from the same research team. It also notes lateral edge extrapolation on 6.41_1. We retain the entire scan. This task is about refitting, not the suitability of every edge for scar analysis.

Take **all 131 detached blanks** in the 137-entry release. The six residual cores are outside that population. This includes 107 whole pieces, 13 proximal and 11 distal fragments. Preservation, technology, material and scanner type are not given in the challenge. There are two and only two nodule-plus-strike identifiers represented by two scans each.

| Removal | File suffixes in the blind series | Check at the break |
| --- | --- | --- |
| 3.16 | 022 (_2) and 052 (_1) | Both X high, complementary surfaces after reorientation. The records describe distal and proximal parts of a basalt blade. |
| 6.41 | 047 (_2) and 129 (_1) | X low of 047 and X high of 129. These are the proximal and distal parts of a flint bladelet. |

The proximal and distal values of the preservation field give the ordered output **[52, 22]** and **[47, 129]**. The record key is independent of fitting or visual expectations.

### Input-only reconstruction

1. Work in the image frame with the third axis pointing to the viewer. With intensities scaled by √2/255 giving a and b, the two transverse normal components are a − z and b − z. From unit length,

       3z² − 2(a+b)z + a² + b² − 1 = 0.

   Shadow, rounding and two possible roots make this underdetermined locally. Use the more front-facing root. Reject unlit or steep regions. Divide the transverse components by −z and reverse the signs for a low view to get height differences along the positive scan axis. Keep slopes supported by a cell where the right-then-down and down-then-right height changes agree within 2√2/255 pixel. This is an approximate tolerance scaled to the sum of four half-step errors in a and b near a flat surface. It is not an error bound for general slopes. Connect the remaining sites on their four-neighbour graph. On each patch solve for heights by least squares over its horizontal and vertical edges, pinning one site to zero. Independent unknown depths cancel when centring each patch. Multiply by the physical pitch for that object. This produces shape information from the relighting without a depth image, surface colour or intact reference.
2. Orient each patch by its tangent axes. Try both proper rotations bringing the normals into opposition. Use nearest-neighbour overlap in the tangent plane from both sides. Remove plane terms for the two relief measurements on that plane, iteratively suppressing outliers. Compare the remaining small-scale topography, the overlap fraction and the median relief discrepancy. These comparisons score local compatibility. They do not deform either object or permit non-rigid motion.
3. Long, flat faces of intact pieces can look compatible when evaluated over their common part. A through-break also needs comparable footprint dimensions. Multiply the ratio of the smaller to larger value for each of length, width and area and square the product. Downweight surfaces facing along the thickness axis by exp(−n1z²−n2z²), using each patch's local normal in its own scanner frame. Multiply by the positive part of relief correlation and the overlap fraction, then by the square root of the smaller patch area divided by median discrepancy plus 0.01 mm. Choose the best join and the best remaining disjoint join. Neither preservation labels nor struck-object numbers are available to this calculation.

The 453 image patches yield 57,666 candidate poses. Scores are 75.32 for 022/052, 61.74 for 047/129 and 54.57 for 005/130. At the same settings without the cell consistency filter the false 005/039 pair displaces 047/129. Area, overlap, correlation and discrepancy alone each give false joins. The two correct joins persist for four of six denominator offsets (0.004 through 0.012 mm). At 0.015 and 0.020 mm, 086/128 overtakes the bladelet. The grid of footprint and tilt penalties in `audit.py` gives the right set in 9 of 20 settings. The scoring rule is inherited from a direct-depth exploration with the strike records available. These are in-sample checks.

As a separate check, use only transverse breaks viewed along X, require approximate combined length of at least twice the larger width and take one wider and one narrower blank. The sum of scores for the selected pair set is 137.06 against 116.31 for the next set at width splits from 9 through 12 mm. A 13 mm split gives a wrong result. Width is a practical check, not a universal bladelet definition. Varying the cell tolerance also changes the ranking. At 3√2/255 the transverse and width checks restore the two joins lost by the unrestricted search. At factors 1.5 and 4 there are plausible false matches even with these checks. The archive supplies a unique recorded answer. This comparison does not prove geometric uniqueness.

### Which part received the blow?

Inspect the free ends opposite the matched X faces. Compare the mass near the short, thicker platform region with the taper of the termination. In the Y view, measure the thickness of illuminated stone in each row, starting at the free end. Take the median over the first 3 mm. The basalt blade has a particularly thin distal tip on 022 (0.561 mm) and a much stouter end on 052 (3.607 mm). The bladelet contrast is smaller, with 1.997 mm on 047 and 1.458 mm on 129. Choosing the thicker end as proximal gives the same two directions over all eight windows between 1 and 5 mm in `confirm.py`. This distinction is specimen-specific. Thickness alone is not a general criterion for identifying striking platforms.

### Back to the full scans

Find original surface vertices along the image rays and restore the unknown depth by their median offset. Compare nearby vertices in the reconstructed tangent frames after removing a residual plane. For 022/052, 10,592 supported vertices give median relief discrepancy 0.02546 mm and correlation 0.948. For 047/129, 2,202 vertices give 0.01000 mm and correlation 0.861. The alternative 005/130 has discrepancy 0.01800 mm but correlation only 0.722. The locally close 086/128 (0.03716 mm, 0.878) matches a side to an end, inconsistent with two transverse breaks. These checks test the fit against higher-resolution surfaces than those provided to the solver.

### Reproduction


Place the original metadata CSV and 3D_meshes.zip in SOURCE. Use Python, NumPy, SciPy and Pillow. The authoring directory includes each proper principal frame so that alternative eigenvector signs do not change the output. The confirmation checks against a fresh eigendecomposition and also checks the record as text so that identifiers like 1.10 are not rounded.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python authoring/typology.py environment/assets
    python solution/infer.py environment/assets
