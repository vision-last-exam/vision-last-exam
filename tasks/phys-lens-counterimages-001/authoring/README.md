# Finding missing counterparts of a spiral galaxy

## Evidence

A foreground cluster produces multiple images of a more distant spiral. A compact region in one arm can recur at several places in the field. The direction, magnification and parity vary across the spiral. The task gives one observed location in one of three different main images for each of 13 features. It asks for all 33 missing measurements, including membership in two incomplete arcs. This is a single coupled reconstruction in one HST ACS/F606W science mosaic. The measured features are part of the original observation. The task author added no copies, warps, masks or annotations.

See [NOTICE.md](NOTICE.md) for image credit and [Treu et al., ApJ 817, 60, Fig. 3 and Table 4](https://iopscience.iop.org/article/10.3847/0004-637X/817/1/60/pdf#page=9) for the published identifications. The reference is independent of our program. Different observing teams may place the center of a blended feature slightly differently.

## Selection, randomization and tolerance

- The table calls each feature `1.k.j`. The middle index identifies a physical region. The final index 1, 2 or 3 denotes main image A, B or C. Indices 4 and 5 denote the two partial arcs D and E used here.
- Include the non-nuclear knots shared by the three main views with a Smith et al. cross-reference, plus the non-starred knots in the two coherent partial arcs. These are physical labels 2, 3, 4, 5, 13, 14, 16, 17, 19, 20, 21, 22 and 23. Knot 30 belongs to a different compact system around a foreground object. Two starred associations are excluded. The isolated extra copy 1.2.6 is 3.82 arcsec from B's nucleus, outside the D group at 5.29–7.33 arcsec. The E points are 2.19–2.91 arcsec away.
- The catalog provides no 1.21.2 position. The prompt skips this one entry, ID 8 in B. No label was dropped on the basis of a model or reference-program error. Each public ID is assigned by a system-random permutation. We shuffled four A, four B and five C observations, redrawing only to prevent a missing record being selected. [provenance.json](provenance.json) fixes the draw and all 46 sky positions. We fixed this input before running the blind trials and split sensitivity checks.
- The ACS v1.0 epoch 2 self-calibrated 30 mas product is a combined observation. In zero-based FITS coordinates take rows [4612, 5636) and columns [4275, 5299), then transpose. The left-to-right task coordinate is the original row minus 4612. The downward coordinate is the original column minus 4275. Quantize the asinh encoding to the nearest unsigned 16-bit integer. No clipping or interpolation occurs. Only public observations are rounded to integer coordinates.
- The 4.5 px tolerance corresponds to 0.135 arcsec. Integer quantization contributes at most 0.708 px. The tolerance also allows for centering a resolved knot or blend across several pixels. See the [ACS handbook](https://hst-docs.stsci.edu/acsihb/chapter-5-imaging/5-3-wide-field-optical-ccd-imaging) for the optical scale. A point-spread width alone cannot quantify the centroid uncertainty. The minimum separation among the 46 positions is 9.185 px. Disks of radius 4.5 px around the unrounded centers are disjoint. This rules out swapping two centers under the tolerance. It does not prove mathematical uniqueness over all conceivable lens models.

## Constructive reconstruction

The only input file opened by [the reference solution](../solution/invert.py) is `field.png`. The constants in its input table and the omission reproduce the prompt. The solution computes its own local correspondences. All observed seed pairs concern different physical regions, so no labeled correspondence is available for training.

1. Group the public points into their three spatial clusters. Decode count rates, suppress extended foreground light and detect cores near each group. At a coarser scale, the two bright foreground concentrations on opposite sides of B suggest a direction for the two partial images.
2. Use peaks around the compact right-hand image to propose local maps to A and B. For each set of six to twelve strong peaks, search for distinct counterparts consistent with surface brightness and a smooth quadratic warp in both directions. Compare normalized texture across the arm to reject geometrically possible matches. In B, the best proposal for nine peaks gives a correlation of 0.402, compared with 0.248 or less for the other feasible list sizes.
3. Use reverse maps to bring all public observations into a common coordinate system. Combine each inferred center with its local contrast peak, refit the two main maps, and use nearby free peaks or warped predictions to resolve weak blends. Before restoring the measured inputs, the returned centers for the eight supplied A/B positions are within 1.65 px of those observations. Those observations participate in fitting, so this is an internal consistency check.
4. Compare all 286 triples and 1,287 five-element subsets. Compact sections of the arms extending in opposite directions from B are candidates for the additional images. Within each annulus, compare angular consistency, separations, local contrast and the order of neighboring peaks. Use the more extended scale in D. Fit an affine change of coordinates to each E hypothesis and compare its local texture with all three main views.

## Decisive regions and limits

- E's selected configuration initially ranks fifth. Its texture-adjusted loss is −14.26 and the runner-up has −12.42. The runner-up puts ID 3 on a brighter object near (285, 541), close to a debated bulge identification. The five-knot arrangement favors the fainter structure near (280, 529). Removing texture changes the assignment for ID 8 and drops the score to 32/33.
- E's ID 8 near (273, 506) has more local contrast than the competing peak near (280, 503) in two other filters as well. Those filters were used in earlier pilots. Both are excluded from the scored image and solution. The optional cross-check only supplies supporting evidence.
- B's ID 7 is a blend near ID 11. ID 9 is elongated. In these cases the local brightness maximum alone is unreliable. No claim is made about a complete mass model of the cluster or about predicting future observations.

### Comparing alternative identifications

[evidence.py](evidence.py) uses the image and the public inputs, without loading the reference positions. Its 480 E hypotheses are first ordered by the initial cost. The table shows the three best after applying the final loss. Texture is the sum of five normalized patch correlations averaged over the three main views. Lower loss is better. These scores describe this solver's preferences, with no probability interpretation.

| Initial rank | ID 3 | ID 8 | Initial cost | Geometry penalty | Texture | Final loss |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 5 | 280,529 | 273,506 | 8.934 | 3.078 | 2.389 | −14.265 |
| 4 | 285,541 | 273,506 | 8.773 | 3.820 | 2.274 | −12.423 |
| 1 | 280,529 | 280,503 | 8.447 | 2.649 | 1.812 | −8.837 |

The final loss is initial cost plus geometry penalty minus 11 times texture. Leaving A, B or C out of the last patch and geometry comparison still selects the same hypothesis each time. All views were used in earlier stages. This only checks sensitivity of the final ranking.

## Shortcut and sensitivity tests

- In the earlier single-reference design, the two x-extremes of the seed list happened to identify all eight arc members. Scattering the supplied observations reduces this heuristic to 1/3 in D and 2/5 in E. A no-image translation from the seed centroids gives 1/33 positions and reward 0. A second run also checks for every JSON, CSV and TXT sidecar in the workspace and obtains the same result. There are no such files. Even for one fixed target a uniformly random coordinate has probability at most 100/1,048,576 of falling in the acceptance disk, using its bounding square. This bound assumes no independence among targets.
- The generic image controls receive the detected nuclei, the inferred axis and even the correct D and E memberships. With three intensity transforms, nine template sweeps over rotation, reflection and scale reach at most 9/33. For each of SIFT, RootSIFT and ORB, the 36 estimates at different transforms, ratio cutoffs and affine RANSAC thresholds reach at most 8/33, 6/33 and 11/33 respectively. All 117 runs have reward 0. They cover the methods tested here.
- The field-specific reference gets 33/33. Under 32 one-at-a-time perturbations, 29 keep reward 1. The three failures are brightness scatter 0.38 (28/33), zero texture weight (32/33) and foreground smoothing scale 13 (25/33).
- [splits.py](splits.py) redraws the supplied view for every ID 40 times on the same field, with a fixed pseudorandom seed and frozen solver. There are 14 perfect reconstructions, 12 partial results and 14 failed searches without an answer, counted as zero. The combined tally is 581/1,320 positions. No trial replaced the original draw. This measures sensitivity on the same sky field. The 40 assignment changes do not supply independently observed data. The solver was developed with access to the catalog and earlier versions. Treat it as a constructive demonstration. The blind results below are separate.

## Blind evaluation

Three fresh OpenAI Codex subagents (GPT-6 family) worked in independent contexts and directories. They could execute newly written code with installed packages. All reported no Internet access (zero web searches), no old scripts, no access to answers or peers and one submission each. Access restrictions were by instruction on one shared host. There was no OS-enforced network or filesystem isolation.

All three scored 33/33 with reward 1 and no failed items. Every trial got A 9/9, B 8/8, C 8/8, D 3/3 and E 5/5. Median offsets were 0.890, 1.004 and 0.853 px. Largest offsets were 3.274, 4.136 and 3.274 px, all at C ID 8. The three answers have distinct hashes. Each solver used local registration and a model of the changing lens map. See [blind.json](blind.json) for timing and the input hashes. Four earlier designs also yielded three passes each. There is no independent cross-family, Astra-specific or controlled human result.

The results support recoverability and leave a real difficulty concern. [Task design §§2.1(5) and 2.2](https://github.com/vision-last-exam/vision-last-exam/blob/main/docs/TASK_DESIGN.md) distinguish solved visual tasks generally from custom physical inversion scripts. There is no observed flagship failure with code execution. If this field is classified under the stricter custom-script rule, that condition is unmet.

## Reproduction

Run at the task root with the Dockerfile packages. The optional author-side WCS check requires Astropy. Comparing to a supplied PDF additionally uses PyMuPDF. These packages are unnecessary in the agent environment.

```bash
python3 authoring/evidence.py
python3 authoring/controls.py
python3 authoring/stress.py
python3 authoring/splits.py
python3 authoring/boundary.py
python3 authoring/audit.py
python3 authoring/audit.py --paper /path/to/treu.pdf --fits-dir /path/to/fits --write-to /path/to/empty-dir
python3 authoring/crosscheck.py /path/to/fits
```

The optional FITS checks use the original filenames in the provenance file. The first needs F606W. The cross-check needs F435W and F814W. Astropy reproduced all coordinates within 3 × 10⁻⁹ px, a numerical consistency measurement. The published PDF and the manuscript agreed on all 46 selected sky coordinates. The cutout hash covers the original big-endian float32 data before transposition. The archive comparison used the original FITS headers and byte ranges covering the crop. Only `environment/assets/field.png` belongs in the agent workspace.
