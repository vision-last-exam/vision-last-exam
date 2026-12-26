# Photometric toolmark attribution

## Measurements and labels

The source is Xiaoyu Alan Zheng (2019), [NIST Ballistics Toolmark Research Database](https://doi.org/10.18434/M32021), version 1.0, National Institute of Standards and Technology, accessed 26 December 2026. The [Hamby (2009) Barrel Set 252 study](https://tsapps.nist.gov/NRBTD/Studies/Studies/Details/c09aaa86-5d60-4acb-9031-46dad2c0ad32) contains 35 bullets fired through ten consecutively rifled Ruger P-85 barrels. Each bullet has six distinct land impressions. These are projectile surfaces. The DeKinder/Tulleners task examines primer impressions on cartridge cases from a separate study.

Only NIST employee measurements were used. The builder checks every link from the study to the firearm, specimen and approved measurement. It verifies the NIST flag, Xiaoyu Zheng as creator, and the land number on each specimen page. The X3P header identifies the NanoFocus µsurf instrument and a sample spacing of 1.5625 µm along each axis. See a [specimen record](https://tsapps.nist.gov/NRBTD/Studies/Bullet/Details/e91d03c9-01e8-4d25-9b58-6bc4687ea5dc), its [measurement record](https://tsapps.nist.gov/NRBTD/Studies/BulletMeasurement/Details/43567404-1611-4b40-ae74-a1e440e79f6a) and the [NIST data terms](https://www.nist.gov/open/license). The original non-SRD NIST measurements are public domain in the United States. The task NOTICE credits NIST and describes the changes.

The file `measurements.csv` binds every view and starting frame to its source barrel, bullet, land, three NIST record identifiers and original X3P SHA-256. The gallery uses the six lands of bullet 1 from each of eight barrels. Within each gallery block the lands were shuffled. The other 64 views are individual impressions on 24 separate bullets in shuffled order. No gallery bullet recurs in the questions. No X3P file, impression or noise array occurs twice. Several different impressions can come from a single bullet, so the 64 questions do not constitute 64 independent firings.

| Gallery code | A | B | C | D | E | F | G | H | OUT |
|---|---|---|---|---|---|---|---|---|---|
| NIST barrel | 06 | 04 | 09 | 01 | 10 | 03 | 08 | 05 | 02 or 07 |

The builder looks up each questioned specimen's recorded parent barrel. It uses the corresponding gallery label when present and OUT otherwise. This lookup generates both the grader key and the literal JSON in the Harbor oracle. The solver and its scores never assign ground truth.

## What the camera shows

The video is a simulation of microscopy on measured three-dimensional surfaces. NIST supplied the topography. The task authors simulated the camera, illumination and contamination. Each candidate field uses a separate random stream derived from the NIST measurement identifier and the field index. The render seed excludes the source label, gallery position and question number. Each packaged view has a different measured surface. No synthetic mark template, camera fingerprint or illumination sequence is shared between views.

1. Convert the original X3P heights from metres to micrometres. Extend heights to the nearest valid point for local surface calculations and suppress instrument dropouts with the original validity mask.
2. Rotate the stage through an arbitrary angle and vary the sample pitch by a factor of 0.90 to 1.05. The center can move by up to 64 and 34 native samples along the two axes. Sample the height field in object space before computing normals. The 315-pixel aperture spans approximately 0.443 to 0.517 mm.
3. Simulate spatially varying reflectance from 0.45 to 1 with oblique soot streaks, spots and oxidation. Each stationary field has 18 unordered flashes. To keep both nine-frame subsets illuminated, draw jittered azimuths around a random starting angle and permute them independently within each subset. Shuffle two low elevations from 8–16 degrees, five from 16–38 and two from 49–58. Each exposure has an independent intensity multiplier from 0.55 to 1.55.
4. Combine a diffuse cosine term with a specular lobe around perturbed facet normals. A twelve-sample horizon test and back-facing normals block direct illumination. Apply optical blur, noise, lens falloff and clipping. In the decoded central disk of radius 135 pixels, a pixel averages 2.703 flashes at level 250 or above. The fraction with two to four such flashes is 83.74%. The number varies with local geometry.
5. Encode each 320 × 320 field as an independent 18-frame H.264 group at 18 fps and CRF 18. Disable B-frames and inter-view prediction, remove SEI messages and remux in ledger order. The only player asset is the silent MP4. The audit checks the stream count, frame hashes and metadata. Only generic MP4 compatibility, language, handler and vendor fields remain. All views are microscopic surfaces with no people or faces.

## Selection and limitations

The authors used the source labels when selecting examples and developing the solver. The purpose was to assemble a set of resolvable observations. The measured margins describe that set. They cannot be used to estimate forensic error rates on new evidence.

The candidate pool consists of all 210 land measurements. The six lands of bullet 1 from each of ten barrels provide 60 controls. The remaining 150 lands each have up to six deterministic candidate fields. For each field, the same comparison was run on all 18 exposures, the nine even indices and the nine odd indices, counted from zero. Two margins govern inclusion.

* With 48 visible controls, the recorded answer must exceed the best alternative by at least 0.028 on all three runs. OUT competes directly with the eight barrel scores.
* With all 60 controls and no rejection, the true barrel score must exceed every other barrel by at least 0.025 on all three runs. This also tests positive attribution to a withheld barrel for every eventual OUT question.

Take the first field passing both checks. The 639 field comparisons through first success or the six-field limit produced 37, 11, 7, 5, 1 and 3 accepted fields at indices 0 through 5. All 64 qualifying measurements were retained. The other 86 and the 12 controls from barrels 02 and 07 are absent from the reel. The minimum retained margins were 0.028779 with the visible gallery and 0.028465 with all ten barrels. The three frame selections share specimens and all contributed to screening.

The source census and roles are in `candidate_screen.csv`. The per-field minima and decisions are in `screening_scores.csv`. The optional `recheck_screen.py` recreates those decisions from the NIST data and checks the 112 selected measurement identifiers and field indices. The full record of each packaged field, including the selected index, is in `measurements.csv`.

## Solvability and failure modes

The standalone solver reads only the decoded reel. It excludes heavily clipped flashes, masks dark and bright pixels, equilibrates gain and reflectance and fits a rank-three lighting model with iteratively reweighted least squares. It normalizes the three-component factors and estimates a two-dimensional mixing matrix by minimizing the curl of the slope field under a shallow-relief approximation. The generalized bas-relief ambiguity is fixed for comparison by removing tilt, choosing outward convexity and setting a common RMS. These choices do not recover absolute metric height. Fourier projection enforces a single surface potential.

A structure tensor and angular power spectrum locate the transverse direction. The solver matches local slope profiles under reversal, scale and translation. Three neighboring strips must support the same displacement. If a raw correlation is s and the average of the corresponding row and gallery column medians is b, its adjusted score is (s − b)/(1 − b). Each barrel takes the maximum over its six lands. OUT receives the gallery median plus four times 1.4826 times the median absolute deviation, computed only across different reference barrels. No count of withheld examples is needed.

| Exposures | Correct | Weakest true match | Strongest excluded match | OUT score | Smallest winning margin |
|---|---:|---:|---:|---:|---:|
| All | 64/64 | 0.201881 | 0.127410 | 0.162045 | 0.034635 |
| Even | 64/64 | 0.194883 | 0.136335 | 0.165113 | 0.028779 |
| Odd | 64/64 | 0.195199 | 0.127593 | 0.163498 | 0.030379 |

The smallest full-reel margin belongs to Q28. Its recorded barrel is absent, and the closest visible barrel is G. The audit saves all eight scores per question, runner-up labels, view statistics, screening checks and grader reports.

All eight controls use the same gallery-based decision rule. The final column selects the most favorable single threshold retrospectively using the answers. None reaches the exact-match requirement even under this allowance.

| Control | Correct of 64 | Correct barrel before rejection, of 53 known | Best of 64 across cutoffs |
|---|---:|---:|---:|
| Mean image normalized correlation | 11 | 7 | 11 |
| Mean image histogram affinity | 11 | 7 | 14 |
| Temporal standard deviation, 2D phase correlation | 9 | 5 | 11 |
| SIFT descriptor ratios | 12 | 5 | 12 |
| ORB descriptor ratios | 11 | 8 | 11 |
| Registered high-contrast single-frame profile | 12 | 14 | 16 |
| Temporal first harmonic | 21 | 24 | 27 |
| Unmasked rank-three SVD | 49 | 44 | 51 |

Summary images lose the sign of relief and retain unrelated surface texture. Pure translation cannot account for stage pose. The single-frame profile searches orientation, scale, polarity and displacement but remains sensitive to contamination and shadows. The last two controls use the reference solver's downstream spatial comparison. The first harmonic treats frame number as lighting phase, an assumption broken by the shuffled flashes. Raw SVD retains glints, shadows and spatial reflectance and provides no integrability constraint. These are empirical failures of the specified methods. Other algorithms could solve this reel.

## Reproduction

Run from the task root with Python 3.11, NumPy 2.4.6, SciPy 1.17.1, OpenCV headless 5.1.0 and imageio-ffmpeg with FFmpeg 9.0. The audit also uses ffprobe on PATH. Downloading is confined to authoring. The reference solver and verifier work offline. A different encoder build can change the bytes, so use the packaged video for evaluation.

```bash
set -eu
work="$(mktemp -d)"
python3 -B authoring/build_assets.py "$work/cache" "$work/rebuilt"
cmp environment/assets/inspection_reel.mp4 "$work/rebuilt/environment/assets/inspection_reel.mp4"
cmp tests/gt.json "$work/rebuilt/tests/gt.json"
cmp solution/solve.sh "$work/rebuilt/solution/solve.sh"
python3 -I -B authoring/reference_solver.py environment/assets --answer "$work/answer.json"
VLE_WORKSPACE_DIR="$work" VLE_LOG_DIR="$work/logs" bash tests/test.sh
python3 -B authoring/audit.py "$work/checks"
python3 -B authoring/recheck_screen.py "$work/cache"
```

The packaged reel has SHA-256 `17142a11f7667059c00fe9082652297a3841398bc16ed4500b11622d0460a302`.
