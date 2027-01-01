# Track L v3 | Counter-images of K41

**The two observed positions are (1305, 1511) and (1640, 474).** The source has three spectroscopic images. At the published centers, the counter-images have local stack S/N of 9.06 and 8.48. An offline search using only the PNGs and the supplied anchor returns (1305, 1510) and (1640, 474).

## Spectroscopy and pixel registration

The [CANUCS DR1](https://doi.org/10.17909/18nv-np70) allmultim-cat file contains exactly three K41 entries across all confidence classes. Each has class G and **3.2922 in the MUSE column** from [Diego et al.](https://doi.org/10.1051/0004-6361/202349119). The [earlier MUSE release](https://sfera.unife.it/bitstream/11392/2470503/2/aa39466-20.pdf#page=19) gives 3.2920 for 11a, 11b and 11c in Table A.1. I inspected the three individual Ly-alpha spectra and narrowband stamps in [Fig. A.1, page 21](https://sfera.unife.it/bitstream/11392/2470503/2/aa39466-20.pdf#page=21), column six, bottom three rows. The line near 5220 angstroms is weakest in 11a and strongest in 11b. The tabulated values are system redshifts in each reduction. No photometric redshift determines a label.

| Role | DR1 / MUSE | ICRS degrees | Projected pixel | Stack maximum after subtraction |
|---|---|---|---|---|
| A | K41.2 / 11c | 64.035287, -24.064749 | 1092.486, 1710.888 | 1092, 1711 |
| B | K41.3 / 11b | 64.038580, -24.065980 | 1305.446, 1510.509 | 1305, 1510 |
| C | K41.1 / 11a | 64.046900, -24.075400 | 1640.001, 474.041 | 1639, 474 |

The DR1 positions differ from the earlier frame by about +0.20 arcsec east and -0.06 arcsec north, with less than 0.02 arcsec variation per component. [verify_truth.py](verify_truth.py) projects the observed DR1 coordinates through the science WCS, then rounds once after the common image transform. The 335-column separation fixes the order. The verifier compares both integer positions with the observed rounded centers, including the boundary at squared radius 225.

[render.py](render.py) uses the original F150W, F200W and F444W science frames. Every bilinear footprint in the 201-degree crop has full coverage. All three 16-bit planes avoid clipping. The overview combines those same three planes. [Provenance](provenance.json) records the credit, license, hashes and transformations. Only the four metadata-free PNGs go into the environment.

## Before and after subtraction

![Observed RGB, smooth foreground and filtered residuals at the three published positions](evidence_crops.png)

I inspected the 49-pixel cutouts at native sampling and enlarged. At A the central knot is distinct from the bright knot above and to its right. At B the light rises steeply toward the upper right. The small excess at the ticks is easy to lose in the gradient. Subtraction separates a compact core from the much brighter structure to its right. At C the knot is below the bright northern structure, separated by a dark gap. In both rows the core is visible in 01 and 02. The last band is weak, especially at C.

B is 21.19 pixels from the centroid of cluster galaxy 3101108, spectroscopic z = 0.4067 in the [CANUCS photometry release](https://doi.org/10.3847/1538-4365/ae1611). This is the nearest catalog entry to B. Its fitted axis ratio is 0.563. The smooth light at B is (6.90, 8.51, 4.38) nJy/pixel. The unsubtracted mean image has **no 7-by-7 local maximum within 15 pixels of B** at Gaussian widths 1, 1.25, 1.5, 2, 2.5 and 3 pixels. High-pass filtering can still expose a weak feature there. The ridge experiment below recovers its location far down the list.

At C, catalog entry 3121191 lies 0.65 pixel from the published position. The next entry, 3100884, is 29.96 pixels away. We fit its light without assuming a spectroscopic redshift for it. Neither target has an unrelated catalog centroid inside 20 pixels. There are bright residuals at (1320, 1505) and (1639, 457), respectively 16.16 and 17.03 pixels from the rounded references. They are resolved from the targets and outside the acceptance disks. Near the galaxy core, departures from elliptical symmetry can also produce strong residuals. These residuals need no separate galaxy identification for scoring.

### Fixed-position measurement

[evidence.py](evidence.py) decodes each PNG to linear nJy/pixel and extracts continuous 121-pixel squares. At B and C it initializes from the foreground peak and catalog neighbor respectively. [halos.py](../solution/halos.py) robustly fits a softened elliptical power law plus a tilted plane at radii 6 to 32 pixels. Only the center, position angle and axis ratio set the isophotes. Independent medians over elliptical radii within 1.2 pixels of each integer radius give the light profile in each band. A uses a constant local sky. No residual is supplied to the solver.

The detection filter subtracts a Gaussian of width 4.5 pixels from one of width 1.5 pixels. For each band and the equal-weight linear stack, subtract the median of the filtered annulus 14 < r < 40 and divide by 1.4826 times the median absolute deviation in that annulus. This measures noise and residual structure at the detection scale, including pixel correlations. S/N here means local contrast at fixed locations. It is neither a global false-alarm probability nor a spectroscopic line significance.

| Image | S/N 01 | S/N 02 | S/N 03 | Stack S/N | Unit flux vector | Curvature ratio |
|---|---:|---:|---:|---:|---|---:|
| A | 18.03 | 20.22 | 6.92 | 24.97 | .681, .702, .211 | .792 |
| B | 8.82 | 6.52 | 4.64 | 9.06 | .753, .613, .240 | .738 |
| C | 6.90 | 6.26 | 2.79 | 8.48 | .745, .640, .188 | .716 |

Scaling the filtered A vector by 1.1422 for B and 0.4837 for C leaves residuals (+.093, -.101, +.037) and (+.034, -.030, -.012) nJy/pixel. Each component is smaller than its local noise, respectively (.102, .113, .062) and (.055, .052, .034). The short-band cores are consistent in color within measurement uncertainty. Both eigenvalues of the negative stack Hessian are positive at each reference. The smaller-to-larger ratios exceed .69 on this scale. A compact spot gives less orientation information than an extended ridge.

## What the lens geometry adds

The two brightest separated diffuse maxima at 25-pixel smoothing are (1224, 1395) and (433, 740). They define a luminous cluster axis. A lies beside the first clump on one side, B projects near the axis and C lies across it. The curved arc at lower right gives a visible check on the shear. In its K6a pair at (1637, 1784) and (1748, 1618), the [published mass model](https://doi.org/10.1051/0004-6361/202451117) gives magnifications +6.76 and -6.85. Along the same arc, K6d approaches the fold at (1674, 1738) and (1734, 1653). The three rays for each of K6a, K6d and nearby K11 are all within 0.09 arcsec of their respective means at their own redshifts. These are private checks on the map registration and handedness. The solver receives no calibration coordinates.

[lens.py](lens.py) reads the 50 mas deflection maps in their own WCS. With a flat matter density parameter 0.3, lens z = 0.396 and source z = 3.2922, the distance ratio is 0.767803. Subtract the scaled deflection from each image angle. Fit a common source by minimizing the sum of squared ray differences transformed through the local inverse Jacobians, corresponding to equal image-plane precision to first order. For every grid cell bracketing this source in both components, solve the two bilinear equations and project the roots to the PNG. There are **exactly three in-field roots**.

| Image | Signed magnification | Ray miss (arcsec) | Model root (px) | Offset (px) |
|---|---:|---:|---|---:|
| A | +5.45 | .135 | 1102.48, 1708.56 | 10.26 |
| B | -7.97 | .124 | 1302.62, 1503.87 | 7.21 |
| C | +2.30 | .319 | 1633.19, 482.62 | 10.96 |

Using the simple ray mean also gives three roots, with offsets 18.10, 4.71 and 6.96 pixels. The model includes K41 among its constraints. This consistency check cannot serve as an independent discovery or determine the grading centers.

### Competing sources

* The [aperture audit](peak_audit.csv) contains the three reference measurements and 1,882 scan locations. Excluding 20-pixel neighborhoods, 154 peaks beat **both** targets on both raw mean flux and proximity to A in unit-vector color. Of these, 100 distinct catalog sources match within five pixels with half-light radius above 0.10 arcsec, positive fitted redshift and no Gaia, point-source, exclusion or BCG flag. The closest of the 154 misses the common source by 0.556 arcsec.
* Combining all three attacks with the oracle gives 4,746 unique positions. Outside the three 15-pixel disks the nearest ray misses by 0.449 arcsec, versus at most 0.319 for the references. A denser difference-of-Gaussians scan expands the union to 6,773 positions. Two extra features pass a 0.4 arcsec ray cut. One at (1108, 1697) lies on the already supplied A branch. The other at (1320, 1504) is 17.38 pixels from its nearest predicted root. A ray cut alone is insufficient in this expanded search.
* To avoid assuming a source fitted to the answer, fix only A and refit a mean source for each trial pair using the published map. Include both bright residuals explicitly. Exclude the immediate 40-pixel anchor region. Pair each negative-parity candidate with a positive-parity candidate across the luminous axis from A, requiring distinct columns and over 30 pixels between peaks. Among **6,398,317 pairs**, the smallest root-sum-square scatter about the freely fitted mean is 0.293 arcsec at (1305, 1510) and (1639, 474). The best pair outside grading tolerance gives 0.395 arcsec at (1290, 1519) and (1639, 474). This is separation within a stated candidate set and lens model. The finite depth cannot exclude arbitrarily faint unresolved images.

## Offline oracle and attack results

[solve.py](../solution/solve.py) reads the three PNGs and the public anchor. It measures the diffuse maxima, searches fitted member halos near the axis for the inner image and searches the opposite side for a less magnified outer image. It compares colors, radial profiles, peak intensity and geometry jointly. It uses scene-specific priors, including a rough effective Einstein radius of two thirds of the diffuse-peak separation and a factor of two in the inner-to-outer peak ratio. Those priors are heuristic. The search has no catalog, target positions, lens maps, source redshift or additional family labels.

Of 36 inner and 441 outer candidates, the best of 15,876 pairs costs 2.9464 versus 3.2524 for the runner-up. All 32 corners of independent 20% variations in the five group weights preserve the winner, with minimum gap 0.0622. Since each cost difference is linear in the weights, the same holds inside that box. This sensitivity check holds the candidate selection and geometric priors fixed.

[cv_baselines_fail.py](cv_baselines_fail.py) constructs the rankings before reading the truth. Each submits two distinct peaks ordered by x. Rank is the first detection within 15 pixels.

| Attack | B rank | C rank | Prediction | Score |
|---|---:|---:|---|---:|
| Radius-three raw aperture | missed | 1,213 | (944, 915), (1591, 470) | 0 |
| Three annuli and multiscale NCC | missed | 514 | (816, 387), (1901, 1414) | 0 |
| Hessian and mirrored affine NCC | 1,680 | 664 | (1229, 1270), (1723, 1249) | 0 |

Forced photometry at the two published centers ranks 686th and 1,231st against the raw scan. This diagnostic never inserts targets into the attack. The second attack tests 72 scale, orientation and reflection combinations. The third adapts the reported v2 method using two high-pass scales, the .69 eigenvalue test, local eigenframes and 180 trial affine transforms spanning independent stretches, shear, axial reversals and parity. It detects both locations. Its ranking fails. These results do not measure a blind model failure rate.

The optional [color control](color_control.py) samples three additional archival filters only at the fixed aperture locations. No additional images enter the task. On 1,880 shared fully covered off-target detections, the counts below show how the effect depends on normalized color distance.

| Distance below | Three-band peaks / resolved galaxies | Six-band peaks / resolved galaxies |
|---|---:|---:|
| .050 | 188 / 153 | 4 / 4 |
| .075 | 343 / 255 | 33 / 30 |
| .100 | 506 / 325 | 114 / 94 |

## Reproduction

From the task directory, use Python 3.13 with NumPy 2.4.4, SciPy 1.16.3 and Pillow 12.2.0 as in the Dockerfile. The authoring analysis additionally used Astropy 8.0.3, PyMuPDF 1.27.1 and Matplotlib 3.10.7. Supply a writable cache for the hash-checked public originals. The last command is optional.

```sh
python authoring/render.py /path/to/cache
python authoring/evidence.py
python authoring/verify_truth.py /path/to/cache
python authoring/check_gates.py
python authoring/cv_baselines_fail.py
python ../../v02_compliance_checker.py .
python authoring/color_control.py /path/to/cache
```

Expose only the instruction and environment during evaluation. Keep this audit, tests, reference solution and upstream identifications private.
