# Restoring the wing register

The public-input [reference](../solution/pair.py) recovers **90/90** records. The solver reads the 208 JPEGs and `records.json` in the public workspace. It measures all 2,340 survey landmarks at run time, including the two registration marks on each wing. There is no table of survey readings in the solution. The images, cohort, labels and exact verifier are unchanged from [the distance-only version](https://github.com/junhua-l/vision-last-exam/tree/29f15dd1a29237ac93ece445357c6585387d3455/tasks/bio-wing-asymmetry-001).

## What changed and why

Two individuals can have very similar left–right differences even when their vein junctions lie in different places. The revised register retains the original unsigned distances and adds the **mean of each pair of registered positions**. The grid spacing is 12 pixels, one fortieth of the registration length. The two pose points always map to (0, 0) and (480, 0). The other 11 midpoints give coarse shape information shared between the two wings. Neither the displacement directions nor the individual positions are supplied.

For a diagnostic, give the matcher the true set of specimens with the record order removed. Using fresh visual measurements and distance residuals alone, minimum-cost assignment places 45/90 specimens correctly. There are 119 exchanges of two complete specimens that improve the cost relative to the filed order. Adding the midpoint term places **90/90** correctly. None of the 4,005 exchanges improves the cost. Swapping records 23 and 58 changes cost by −0.48 with distances and +49.55 with both terms. For 76 and 78 the corresponding figures are −1.26 and +33.65. The full solver below starts with all 16,110 possible pairs, with no specimen links supplied.

### Fresh measurements

Before introducing midpoints, a fresh GPT-6.3 Astra xhigh agent received the prompt, survey JPEGs, calibration JPEGs and calibration positions in an offline container. All survey records were withheld. We saved the reader and 2,340 positions before releasing the old distance table. The reader had no survey annotations, names, previous predictions or grading feedback. Its subsequent distance-only submission scored 59/90, retaining 86 intact specimens. This was a separate diagnostic on the earlier task. [The revised trial](blind/README.md) uses a new context and all current public inputs.

[measure.py](../solution/measure.py) adapts that reader to the solver. The position array recomputed by [audit.py](audit.py) matches the earlier saved output byte for byte on our setup, with SHA-256 `8055513098e2ef78e7ec64511b9c3277c9e266cd618d1be6fe83fe44982270bb`. The visual reader was fixed before the new register was constructed. The choice of register and matching score was developed on this cohort with source access. No samples were added, removed or swapped. This check assesses one automated reader. There has been no independent human redigitization.

Against the original camera marks, median error is 2.18 pixels and the 90th percentile is 5.27. Of 2,340 readings, 2,081 lie within five pixels. Median errors for registration points 2 and 10 are 2.47 and 1.74. The diffuse patch at point 3 has median error 5.19 and a 90th percentile of 11.42. The solution combines measurements across anatomy and specimens to tolerate these discrepancies.

## Reading the photographs and proving the assignment

1. Build a mean view of the 28 calibration wings. Fit scale, rotation and translation to each survey image. Search local normalized templates at multiple widths with a joint shape prior. At 2 follow the vein to the dark patch. At 10 trace the short branch to 11. The tip, weak crossveins, translucent outlines and trailing-edge notch need separate treatments. Refine in the original image frame.
2. Apply the stated registration. For every record and possible photo pair compute three residuals per informative landmark, one distance and two midpoint coordinates. Sum `log(1 + (residual / 4)²)` over them. For the midpoint, a 12-pixel rounding interval contributes variance 12, and a nominal two-pixel measurement error contributes 4. The resulting four-pixel scale also limits the effect of outlying distance readings.
3. Compare the two centered wings at equal centroid size and orientation using all 13 landmarks. For each point use the same logarithmic loss at scale 10 pixels, plus one term for the difference in centroid size divided by mean survey size at scale 0.02. Multiply the sum of these morphology terms by 1.5. These scales are matching parameters. Grading uses exact specimen identities.
4. Solve a linear program with one variable per record and candidate pair. Each record and photograph has unit capacity and must be used once. Add low-cost alternatives until every omitted variable satisfies the dual bound. On the released inputs the optimum is integral. Its cost is 2085.89995284.

**Uniqueness check.** Charge the 90 selected triples an extra 0.01 each and re-solve for dual prices. For all 1,449,900 triples the price of the row plus the two photo prices is at most the modified cost. Every feasible assignment uses all 270 prices. Any different assignment contains at most 89 charged triples. Subtracting 0.89 from the total price gives a lower bound of 2085.90995284 on its original cost. This strict gap certifies the unique optimum for the specified public-image estimator. The specimen labels are verified separately against the archive.

## Controls

All counts use 90 records. Independent choice permits photo reuse. Greedy choice takes the cheapest remaining triple that uses only free photos and a free row. The joint count enforces all constraints. The audit uses an integer program for controls where the relaxation is fractional.

| Measurements and score | Independent | Greedy | Joint |
|---|---:|---:|---:|
| Single template per point, full score | 50 | 58 | 60 |
| Omit midpoints | 23 | 29 | 47 |
| Omit distances | 63 | 78 | 86 |
| Omit pair morphology | 66 | 70 | 80 |
| Full method | 77 | 76 | 90 |

With the full method, independent choices reuse photographs and cover just 159 distinct photos. The true pair for record 83 ranks 556th locally. Varying the size scale across 0.018, 0.020, 0.022, 0.024 and 0.030 yields 90/90 with joint optimization in each case. Rounding the **fresh** camera readings to one-, two-, three- and four-pixel grids before matching yields 90, 90, 87 and 85. Rounding is only one type of error. The measurement discrepancies above come from actual rereading.

[metadata.py](metadata.py) tries adjacent ranks, matching halves and opposite ranks sorted by filename or JPEG byte length, without decoding any image. It compares forward and reverse orderings using row index, individual coordinates and distances, sums, norms and calibration-scaled geometry. Across 234 combinations per sorting method, each method recovers at most one correctly filed pair. Uniform guessing has probability 1/16,110 per row.

### Five prior review cases

[inspect_cases.py](inspect_cases.py) compares the original proposals in the [previous blind reports](https://github.com/junhua-l/vision-last-exam/tree/29f15dd1a29237ac93ece445357c6585387d3455/tasks/bio-wing-asymmetry-001/authoring/blind) with the source pairs. It shows the landmark contributing the largest midpoint advantage for each comparison. These examples were selected for inspection after evaluation. Every point enters the solver under the same rule across all specimens.

| Record | Prior proposal by | Landmark | Filed midpoint | Fresh midpoint on source pair | Fresh midpoint on earlier proposal |
|---|---|---:|---|---|---|
| 23 | Both | 13 | (144, 312) | (148.0, 307.0) | (176.1, 317.5) |
| 29 | Astra | 1 | (−420, 72) | (−423.1, 73.9) | (−394.7, 69.8) |
| 75 | Sol | 1 | (−396, 60) | (−398.2, 50.6) | (−428.3, 98.8) |
| 76 | Both | 1 | (−408, 60) | (−417.2, 55.9) | (−425.6, 75.1) |
| 77 | Astra | 9 | (336, 48) | (332.6, 47.3) | (317.9, 57.5) |

## Provenance and reproduction

[Adam Tofilski's archive](https://doi.org/10.5281/zenodo.23771396) contains 699 photos from 14 black garden ant colonies. We take all complete male pairs from colony 001 for calibration and colonies 002–006 for the survey (18, 19, 19, 16, 18 specimens). The filenames identify side and individual. The source CSV contains the investigator's landmarks. The two public tables come from those marks. The grading key comes from the filenames. [rebuild.py](rebuild.py) strips embedded annotations by decoding to gray pixels, crops a 2688 × 1728 field around the pose midpoint snapped to 100 native pixels and downsamples by two. It separately shuffles the survey, records and calibration images. See [NOTICE](../NOTICE) for ODbL attribution.

Run from the task root with the [pinned dependencies](../environment/Dockerfile) and Python 3.11. The first block needs only files in this task. It reproduces the certificate, ablations and visual comparisons. Inspect each plain panel before the marked version.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=$(mktemp -d)
cp -r environment/assets "$d/public"
VLE_WORKSPACE_DIR="$d/public" bash solution/solve.sh
VLE_WORKSPACE_DIR="$d/public" VLE_LOG_DIR="$d" bash tests/test.sh
python authoring/audit.py "$d"
python authoring/inspect_cases.py "$d"
python authoring/metadata.py
```

For the independent source checks, download the original CSV and ZIP into `raw/` in the task root. The rebuild checks the pinned file digests. The second implementation uses a real two-axis projection, verifies all calibrations and both tables, and checks the identities from original filenames.

```bash
python authoring/rebuild.py raw "$d/rebuilt"
diff -qr environment/assets "$d/rebuilt/environment/assets"
cmp tests/gt.json "$d/rebuilt/tests/gt.json"
cmp authoring/sources.json "$d/rebuilt/authoring/sources.json"
python authoring/check.py raw "$d/pixels.json"
python authoring/audit.py "$d" "$d/pixels.json"
```

### Earlier designs

The cohort stayed fixed. The first prealigned pilot exposed resampling cues. Astra solved it. The next three used the current camera framing. Signed components, one signed component and two unsigned components gave Astra 90/90 and Sol 73/90, 55/90 and 37/90 respectively. The distance-only version gave Astra 61/90 and Sol 18/90. These trials describe earlier formats. During revision we tested component quantization and coarse mean-shape grids. We kept the earlier distances and chose a uniform 12-pixel grid for all mean positions. The choice was made before the revised blind trial. Subsequent checks retaining only one midpoint axis left a cost-improving exchange for either axis. With both axes but coarser 16- and 20-pixel grids, the joint solution placed 88/90 correctly at each spacing. Those two exploratory controls use a midpoint variance of 4 plus the grid spacing squared divided by 12. The released inputs and solver stayed fixed throughout the trial.
