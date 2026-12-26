# Partial spacecraft readouts

## Source and rights

Mohsi Jawaid, Marcus Märtens and Tat-Jun Chin, [FRESH](https://doi.org/10.5281/zenodo.22955306), University of Adelaide, 25 September 2026. The [Zenodo record](https://zenodo.org/api/records/22955306) returned `metadata.license.id` equal to `cc-by-4.0` on 26 December 2026 before acquisition. The credit, changes and full [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/legalcode.txt) are in NOTICE. The authors describe capture and alignment in [Event-RGB Fusion for Spacecraft Pose Estimation Under Harsh Lighting](https://doi.org/10.1016/j.ast.2025.111039).

The real sequences show rotating, 3D-printed satellite replicas under a directional lamp rated at 170,000 lux at one metre. The apparatus paired an event sensor and an RGB camera through a beamsplitter. Here every observation is a crop of an event image supplied by the authors. The publisher manually aligned poses in Blender and projected model landmarks from those poses. These are engineering annotations with alignment uncertainty. No laser tracker accuracy is assumed. The test concerns reconstruction on the image plane, including portions outside a limited readout. It makes no claim about flight conditions, actual spacecraft dimensions, angular rates or absolute range.

## Data lineage

- Only entries of the multipart `real.zip` were used. The selection in `source.json` gives the real sequence stem, event frame index and canvas row for each output in order. It also records byte ranges in the concatenated archive and SHA-256 for the 54 unique source images and seven annotation files. For each strip the build checks that all three source channels agree, takes the first channel, and retains exactly 592 columns and 144 rows at native resolution. The full canvas begins at source pixel (52, 32). Its principal point shifts by the same amount. All strip pixels are original observations.
- Mount profiles 0 through 5 correspond respectively to Satty runs 1 and 2 together, Satty 3, Satty 4, Cassini 4, SOHO 3 and SOHO 1. All are the far captures. The two pooled runs share the same initial camera-axis direction and depth. Each profile publishes the third rotation row averaged over **all** its source exposures and rounded to hundredths, plus the common axial translation rounded to one model unit. This is shared calibration. No individual rotation, lateral translation, predicted pixel location or source index is in the public data.
- The point sets sample the authors' wireframe polygons at unit spacing in local face planes and deduplicate unit voxels. They are approximate models. Body landmarks retain publisher order. The verifier targets come directly from the source `keypoints` lists with the canvas shift and nearest-even pixel rounding. The oracle serializes those labels. The independent solver never reads them.
- Candidate strips were screened for visible geometric support and agreement with the independent annotations. Different positions were tested before keeping one strip per exposure. The selected cases include partial wings and dishes, extreme noise and views with very little visible structure. The set was curated for solvability and ambiguity control. It is unsuitable for estimating performance on a random sample of FRESH. Source triples were sorted and shuffled with Python's Random(906451). The exact selection is fixed in the manifest.

## Privacy and packaging

Every released strip was visually reviewed at 1:1, in three sheets of 18 without rescaling. There are no human faces, vehicle plates, identifying text, street signs or creator marks. Each new monochrome PNG contains only IHDR, IDAT and IEND chunks. Pillow and ffprobe found no EXIF, text or stream/format tags. The only other public file is the numeric calibration. The 54 strips and calibration total 7,767,560 bytes on disk and 10,190,921 bytes with the strips decoded as 8-bit pixels. The build context includes no authoring code, source names, labels or oracle.

## Reference and ambiguity checks

The solver forms silhouettes from each projected cloud, samples a nearby depth for each contour point, and searches a 3-degree roll grid and four-pixel translation grid. It combines polarity coherence with unsigned activity and removes local clutter. After visibility compensation it keeps spatially and angularly separated starts per profile. It refines 12 starts per profile using a multiscale differentiable image sampler with perspective parallax. The fitted transformation projects each model's landmarks, including invisible ones. There are no per-image tuning constants or exposure ordering assumptions.

The audit reports two complementary margins.

1. For each image, compare the winning refined alignment with the best other profile or a fit whose projected body origin differs by more than 16 pixels or whose roll differs by more than 9 degrees. Across 72 refined hypotheses per image the smallest relative score gap is 6.00429%. This is an empirical search margin. It does not prove global uniqueness over arbitrary continuous poses.
2. Distinct profiles are mutually exclusive. For each of the 331 same-profile pairs, at least one of RMS distance and maximum point distance exceeds twice its scoring bound. The smallest value of max(RMS/8, peak/16) is 1.078917, attained by frames 002 and 041. By the triangle inequality, no single answer row can pass for two different released cases. This is an exact separation test on the finite set of label rows. Multiple nearby integer predictions for an individual image can pass.

The asset-only result passes 54 of 54 frames and all 1,052 landmarks. Of those, 655 lie outside the recorded strip. The worst frame RMS error is 3.4481 pixels or less and the worst single point error is sqrt(53) pixels. Each frame must meet both bounds independently. The baseline code evaluates eight forms of global grid matching, three continuous refinements and a variant locking the profile after coarse matching. All use the same calibration and clouds. See `uniqueness_audit.json` for per-image fits, competing scores, file and prediction hashes, and shell verifier results. No blind language-model result is inferred from these baselines.

## Reproduction

Run from the task directory with Python 3.11, NumPy, SciPy, headless OpenCV, Pillow and ffprobe. The audit records tested versions. The only optional network step is retrieving original members. With an extracted source tree already present, omit `--fetch`. Use a new empty directory for the rebuild. The build and benchmark use independent paths.

```sh
python -B authoring/build.py --fetch /path/to/source /path/to/rebuilt
diff -qr environment/assets /path/to/rebuilt/environment/assets
cmp tests/gt.json /path/to/rebuilt/tests/gt.json
cmp solution/solve.sh /path/to/rebuilt/solution/solve.sh
python -B authoring/audit.py --also-python /path/to/python3.9
```

For the isolated solve, copy only the contents of `environment/assets` into a clean workspace and run `python -I authoring/reference_solver.py --workspace /path/to/workspace`. The default workspace is `/workspace`. The optional diagnostics path is write-only. The audit performs this copy and solve in a temporary directory and exercises the same shell verifier for no submission, oracle, reference, all baselines and adverse inputs. All scoring arithmetic for the limits uses exact integers. The optional additional Python interpreter is required only for cross-version verification.
