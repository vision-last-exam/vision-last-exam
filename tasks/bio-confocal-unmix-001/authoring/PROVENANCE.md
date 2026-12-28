# Recovering a spectrum at one depth

## Record, rights and transformations

Genevieve Buckley acquired the mouse kidney tissue image in 2018 at Monash Micro Imaging on a Nikon C1 inverted confocal microscope. The scikit-image data project identifies this particular TIFF as CC0 in its [pinned data inventory](https://gitlab.com/scikit-image/data/-/raw/2cdc5ce89b334d28f06a58c9f0ca21aa6992a5ba/README.md) (the inventory spells the facility “Monasoh”). CC0 permits modification and redistribution. See `NOTICE` for attribution and the full legal text.

- Sample: [`kidney-tissue-fluorescence.tif`](https://gitlab.com/scikit-image/data/-/raw/2cdc5ce89b334d28f06a58c9f0ca21aa6992a5ba/kidney-tissue-fluorescence.tif), 25,219,204 bytes, SHA-256 `80c0799bc58b08cf6eaa53ecd202305eb42fd7bc73746cb6c5064dbeae7e8476`.
- Full field `x,y = 0..511`, full recorded `z = 0..15`, all three bands. ImageJ page `3*z+c` (zero-based, pages 0–47), `c=0,1,2` in the inventory's 450/515/605 nm order. The TIFF stores unsigned 16-bit words with recorded values in the 12-bit range. Sampling is 1.24 × 1.24 × 1.25 micrometers.
- `authoring/build.py` exports 24 different oblique maximum-intensity projections (MIPs). These are computed views of **one measured volume**, not 24 new microscope acquisitions. There are four directions per spectral weighting. Each voxel contributes a positive linear combination of its own three detector readings, then the brightest contribution on each ray survives. This preserves the distinction between mixing before projection and combining signals that may have peaked at different depths. No segmentation, denoising, synthetic targets, tissue generation or new photon noise. Quantization is explicit in the prompt. PNGs contain only IHDR, IDAT and IEND; there is no audio or human face.
- `scan.json` maps filenames to the full rendering geometry and site IDs to original `(x,y)` coordinates. Site and view orders use separate shuffles of a seeded random generator. File order carries no measurement label. Total public data: 8,955,127 bytes in the reference build.

## Independent truth and scope

`measure()` operates before projection, directly on all 16 original spectra at each listed location. It sums the three readings per plane, asserts a unique peak and copies its page-group index and three counts. The smallest peak-to-runner-up difference in the raw columns is **90 summed counts**. No predicted depth, spectral fit, manual label or model output enters `tests/gt.json`.

The fixed `SITES` panel was selected for high competition, unsaturated positive target signals, substantial depth separation and provable observability. Screening used projection consistency and failure modes of simpler reconstructions; it did not change any measured values. This is not an unbiased sample of the tissue. The task asks about stored measurements, not fluorophore concentration, molecular interaction, physical emitter depth within a slice, or a claim that the entire volume is identifiable. Exact plane grading is appropriate because the target is an acquisition index.

## Why the images suffice

For a 16-bit pixel `p`, write `m = 8*(p//16)`. Its unquantized mixed maximum is in `[m,m+7]`. For a particular voxel with spectrum `s`, every view with weight vector `w` gives the inequality `w·s <= m+7`. Taking each pixel as an equality would confuse a brighter voxel on the ray with the queried voxel.

1. For candidate `(x,y,z)` and shear `d`, the same pixel can instead come from any plane `k` at `(x,y) + d*(z-k)`. Reproject each of these competitors through every view. All required coordinates for the selected sites are inside the field.
2. Bound the competitor's brightness in the test mixture by nonnegative combinations of its six distinct mixture caps and `-s <= 0`. Specifically, represent the test weight by a nonnegative combination of three constraint normals, apply those coefficients to the corresponding caps and minimize across valid bases. Each combination is independently a valid upper bound. This relaxes integrality and even ignores the detector ceiling for competitors, so it cannot wrongly exclude a realizable competitor.
3. If all other depths fall below `m`, the candidate is the only possible source. It must satisfy `w·s >= m` too. These lower bounds depend on **off-column** pixels, not just brightness sampled along the candidate's own parallax paths.
4. At each depth intersect the upper and forced lower inequalities with the detector cube. Enumerating feasible intersections of triples of planes gives the extrema of each band and of their sum over the bounded convex polytope. If one depth's minimum sum exceeds every other depth's maximum, every compatible original stack has the same winning index. Use rounded midpoints of band intervals, not independently brightest bands.

`authoring/results.json` records all sites. Even discarding any forced-ray evidence with a competitor exclusion margin of **48 mixed counts or less**, each winning plane has at least three forced weightings. Its minimum sum exceeds the greatest alternative upper bound by at least **77.42 counts**. No winning band interval is wider than 15 counts, hence integer midpoint error is bounded by 8 counts, below the inclusive 24-count tolerance. The native oracle's measured maximum absolute error is **6**. Lossless PNG storage adds no further uncertainty; fps is inapplicable. The proof concerns only this quantized export, not robustness to new exposures.

## Difficulty and controls

The tested application is fluorescence co-occurrence within a recorded optical section (D03, III. Super-Decoding). Unlike [EM continuation](https://github.com/vision-last-exam/vision-last-exam/pull/300), [OCT segmentation](https://github.com/vision-last-exam/vision-last-exam/pull/204) or [lineage tracking](https://github.com/vision-last-exam/vision-last-exam/pull/16), there are no visible source sections or temporal identities. Unlike [holographic refocus](https://github.com/vision-last-exam/vision-last-exam/pull/21) or [X-ray tomography](https://github.com/vision-last-exam/vision-last-exam/pull/20), neither diffraction propagation nor linear ray integrals describe the measurements. The unknown is which competing voxel supplied a mixed maximum and what all three bands were there.

For **387 of 576** target-view pairs the recorded bin minimum already exceeds the selected voxel's true weighted signal; each target loses at least 11 views. Zoom shows the winner, not the suppressed contributions. A trained observer can recognize tissue patterns but would have to test up to 15 displaced alternatives per ray using other mixtures and compare narrow count intervals. This is a rationale about visual access, not a human study.

The native controls use the real verifier. Constant text-only predictions, erased images and spatially shifted images (same cyclic displacement in every view) each recover zero complete sites. Uniform independent guesses for just the 24 plane indices succeed with probability `16^-24`. Least squares on per-weight minima recovers 6/24 depths and zero complete sites, even scoring zero complete sites when given the true depth. Maximizing total signal under all local upper bounds recovers 12 depths and zero complete sites. Allowing forced rays but testing competitors only against the same spectral mixture recovers 18 depths and 14 complete sites; only one site meets the conservative certification test. All controls score 0.

## Reproduction

From this task directory, use Python 3.12 with the Dockerfile dependencies. Use a fresh output directory; only the initial cache fill needs internet. The builder rejects a mismatched SHA-256 and refuses to overwrite an existing assets directory.

```sh
python -B authoring/build.py --cache /tmp/confocal-input --out /tmp/confocal-rebuild
diff -r environment/assets /tmp/confocal-rebuild/environment/assets
cmp tests/gt.json /tmp/confocal-rebuild/tests/gt.json
python -B authoring/check.py
```

A separate fresh download and build with NumPy 2.2.6, SciPy 1.15.3 and Pillow 11.2.1 gave byte equality on 24 PNGs, the manifest and GT. Across different PNG compression libraries compare decoded uint16 arrays if necessary. The offline check needs no raw cache; it runs `solve.sh` against a copy of the public inputs only, invokes `test.sh` on 44 cases including absent output, malformed and duplicate keys, numerical types, exact ±24 and just-outside ±25 boundaries, and verifies the saved controls and per-site certificates. `--save` regenerates the evidence file.
