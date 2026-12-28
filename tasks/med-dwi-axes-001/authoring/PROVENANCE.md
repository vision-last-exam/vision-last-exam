# Diffusion encoding recovery — author and reviewer notes

## Source, rights and independent target

This is a real research acquisition, not a simulation or diagnostic label.
Gorgolewski KJ, Storkey A, Bastin ME, Whittle IR, Wardlaw JM, Pernet CR,
[OpenNeuro ds000114 v1.0.2](https://doi.org/10.18112/openneuro.ds000114.v1.0.2),
[associated publication](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3641991/).
Despite the fMRI dataset title, the modality used here is the separate BIDS
`sub-02/ses-test/dwi` series. The [pinned dataset description](https://github.com/OpenNeuroDatasets/ds000114/blob/6299834614e9ae7df1e2fc5922545331b5c7f022/dataset_description.json)
declares `"License": "CC0"`. `NOTICE` includes credit, changes and the full
CC0 1.0 waiver and fallback license covering redistribution and adaptation.

Version matters: the S3 mirror's dataset description points to **1.0.1** and
has a blank license field. Use the **1.0.2** statement above. The actual
three data files on that mirror match the licensed snapshot: its
[annex pointer](https://api.github.com/repos/OpenNeuroDatasets/ds000114/git/blobs/ae649e03f1e5ccb42580f89dc273a10c8af57ea1)
specifies 104222416 bytes and MD5 `86575d07809e9c717079592a12c69344` for the
scan; the [snapshot tree](https://api.github.com/repos/OpenNeuroDatasets/ds000114/git/trees/6299834614e9ae7df1e2fc5922545331b5c7f022?recursive=1)
gives Git blob IDs `a0af0d0c69181d320746294f5f8fb8719d8011b0` (bvec) and
`44c6eb762ac96f5ae40966488dce50c22e3fc395` (bval). All three matched.

Download these four files under their original basenames outside the task.
SHA-256 values are checked by `build.py`:

- https://s3.amazonaws.com/openneuro.org/ds000114/sub-02/ses-test/dwi/sub-02_ses-test_dwi.nii.gz
  `d3c2a50b0a0943af7c5409ac6b6ef6bef1db1b993c3debbb2cfd93b97fb086b2`
- https://s3.amazonaws.com/openneuro.org/ds000114/dwi.bvec
  `c32acef3cf9cf6df85a30e96b7cfca0ddd0da872b3e0c080d6b6d341a47d91ee`
- https://s3.amazonaws.com/openneuro.org/ds000114/dwi.bval
  `4b15b7c6463627808d623350ee271c72c9784bea0867c12133f5bda7564eee08`
- https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt
  `a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499`

The inherited BIDS `dwi.bvec` columns are the independent nominal acquisition
directions, **not** estimates of microscopic tissue orientation, measured field
errors or retrospective head-motion corrections. `dwi.bval` identifies seven
initial b=0 volumes and 64 at b=1000. No fitted image parameter enters GT.
For a column `g`, the exact answer representative is `M (1000 g)`, where
`M = [[-36,-86,-12],[-54,12,76],[-68,36,-54]]` and `M/94` is a proper
rotation. The source lists components in thousandths. A single reporting
rotation removes dependence on coordinate conventions and prevents simply
assuming left/right from tile orientation. It preserves every angular distance.
Three spanning, oblique probes were selected by geometry (large absolute
determinant times smallest absolute pairwise dot); the rest are a fixed
random permutation independent of intensities. No answers are embedded in
the media. The oracle uses only pixels and the three public probes.

Zero-based NIfTI fourth-axis indices in `c1,c2,c3,q01,...,q61` order:

```
18 27 62 57 64 69 66 56 20 58 9 53 50 33 49 63
26 65 28 12 16 15 43 52 30 60 61 21 44 11 39 70
17 68 54 22 41 51 35 13 31 23 55 36 7 40 32 14
46 10 42 24 59 38 34 48 37 19 29 8 45 47 67 25
```

## Build and audit

From this task directory, with Python 3.12 and Dockerfile packages:

```sh
python -B authoring/build.py /path/to/downloads /path/to/empty-output
python -B authoring/verify.py
python -B authoring/controls.py
```

Rebuild outside the task. Compare `environment/assets`, `tests/gt.json`, and
`NOTICE`; the builder also prints the calibration entries for `instruction.md`.
Only raw short magnitudes in `[40:88,32:96,28:52]` of each 128×128×72 grid are
used, with 2 mm isotropic sampling. These are internal brain windows, not
external facial views. Index x runs across a tile, y down it, z in raster tile
order. No source headers, text, acquisition order tags, overlays or sound.
The 64 grayscale 288×256 images total 6,186,905 bytes. PNG chunks are limited
to IHDR/IDAT/IEND. Original 0–979 integers multiplied by 64 fit losslessly in
uint16. Pixel SHA-256 in label order, little-endian row-major uint16:
`cbb7cc1875ff28a2c60070cdfe8b1616284282e3d0c31880d3dad19365fa14da`.
The build reproduced the PNG files byte for byte locally. Other PNG encoders
may change compression bytes; decoded pixels are normative.

## Why sparse calibration works

Three observations cannot fit a general voxel's six symmetric tensor
coefficients. Instead, across all 64 acquisitions jointly, approximate the
log magnitude at voxel `i` as `a_i - b trace(D_i g gᵀ) + gain_g`. Removing
row and column means eliminates the offsets and the isotropic term. The
remaining directions live in the five coordinates of `Q = g gᵀ - I/3`.
Their embedding in the images is unknown; PCA alone leaves an arbitrary mix
of five modes. Diverse tissue orientations supply the modes.

The solution first estimates affine motion against a shared target with
gain and bias as nuisance parameters, then smooths and retains the internal
42×58×20 grid (48,720 voxels). It whitens the five leading modes using the
approximately uniform shell's expected covariance `(2/15) I`. Alternating
orthogonal fits in five dimensions and projections onto the unit rank-one
manifold recover an unlabeled 3D frame; least squares then relaxes exact
whitening. In three dimensions, test the four relative probe sign choices
and fit an orthogonal frame for each. Global sign is immaterial. There is
no candidate list to match against.

**Identifiability in the ideal tensor model.** With full rank five after
centering, any other exact factorization by projectors gives an invertible
affine map of the trace-one hyperplane taking the 64 projectors to projectors.
Extend it linearly to symmetric matrices by multiplying its translation by
the input trace. Every 2×2 minor of the transformed `g gᵀ` is a homogeneous
quartic in `g`. The 64×15 evaluation matrix of all such monomials has rank
15 (condition 8.07), so vanishing on this set implies vanishing everywhere.
Thus every rank-one projector maps to a rank-one projector.

For clarity, let the images of the three coordinate projectors be `u_i u_iᵀ`.
Each `u_i` has unit length, and each pair is independent by invertibility.
In a basis taking a pair to the first two coordinate vectors, the image
of `(e_i + t e_j)(e_i + t e_j)ᵀ` has form `E11 + t B + t² E22`.
Zero minors for every `t` force `B = ±(E12 + E21)`. The three `u_i`
must therefore span, or all six basis images would lie in a plane's
symmetric matrices. Applying rank one to the all-ones input forces the
three pair signs to be consistent with individual vector signs. The map is
consequently a congruence, orthogonal because it preserves trace. The
three known lines have absolute determinant 0.8000 and nonzero pairwise
dots (magnitudes 0.4042–0.4081); any orthogonal transform fixing all three
lines has to give them the same sign, hence is ±identity.

This argument concerns model identifiability, not an exact fit or a global
convergence claim for noisy MRI. On the real images, eigenvalue 5 / 6 is
5.74. In the native run, 7 of 32 starts reached whitened residual 0.2910
versus ≥2.4300 for the other starts. Probe-fit Frobenius residuals were
0.0489, 0.7183, 0.7552, 0.7659. Start counts can vary with eigensolver signs.

## Error budget, controls and limits

`controls.py` uses GT only for the stated author diagnostics. Native Python
3.12 results (per-axis counts below are diagnostic; only 61/61 earns 1):

- Joint oracle: **61/61**, median 1.7261°, p95 3.0588°, worst 3.6691°.
  Omitting each of five four-slice slabs in turn **after alignment and
  smoothing** still gave 61/61; respective maxima 3.8639°, 4.3082°, 4.0420°,
  4.0812°, 3.6714°. Three new query permutations, undone after fitting,
  gave the same errors to four decimals.
- Text-only uniform hemisphere: 1/61. Even an unordered true query set
  assigned by first component: 1/61. For a uniform random assignment
  given the exact set, disjoint caps imply chance `1/61! ≈ 1.97e-84`.
- Nearest calibration by registered contrast cosine: 0/61. Linear
  three-probe regression onto lifted projectors: 6/61. Whitened phase
  retrieval using squared probe correlations, sign search and unit-norm
  selection per query: 37/61 (median 4.2810°, max 73.8051°).
- Joint fit on raw centered log intensities: 4/61. Smoothed interior
  without registration: 55/61. Runner-up frame: 5/61. Cyclic reassignment:
  0/61. Independently permuting each contrast column's voxels before
  re-centering: 0/61. The spatial correspondences matter.

The inclusive limit `atan(0.1) = 5.710593…°` leaves 2.04° over the measured
worst error and 1.40° over the worst slab ablation. The closest two recorded
axes are 14.3326° apart, wider than twice this tolerance. PNG adds no
quantization or compression loss; fps is inapplicable. Rounding a unit vector
scaled by 100000 adds at most `asin(sqrt(3)/200000) < 0.0005°`. Voxel size,
noise, motion, and deviations from a single tensor enter the measured errors
above. These are empirical margins on this capture, not clinical confidence
intervals or a claim of generalization. The test-session scan was chosen
after piloting a more motion-affected scan from the same dataset.

**Observer difficulty.** A trained viewer can recognize tracts, but zoom
does not report the encoding angle or disentangle displacement from a
direction-dependent signal change. In the closest pair, fitting the recorded
directions to registered contrasts gives median absolute modeled log change
0.0231 versus 0.0488 for the residual difference. Even after alignment, this
typical single-voxel clue is smaller than the unmodeled variation. The useful
signal is the joint pattern over 1,536 tiles, not a readable landmark. This
is a quantitative proxy, not a human performance study.

**Novelty.** Clinical MRI acquisition QC, D02 / III. The existing brain
tumor and cardiac MRI tasks diagnose anatomy or dynamics. Nearby proposals
[focal cortical dysplasia](https://github.com/vision-last-exam/vision-last-exam/pull/277)
and [real-time MRI of whistling](https://github.com/vision-last-exam/vision-last-exam/pull/320)
localize pathology or synchronize airway motion, respectively.
[Microstrain](https://github.com/vision-last-exam/vision-last-exam/pull/19)
estimates spatial deformation; here deformation is a nuisance. The hidden
variable is a scanner axis inferred via a shared even angular response.

**Local verification.** The repository validator passed with zero warnings.
`verify.py` exercised the actual shell entry points, giving native nop 0,
oracle 1, exact and sign-inverted GT 1, tangent 0.0999/0.1000/0.1001 →
1/1/0, component 1000000/1000001 → 1/0, and all malformed, duplicate,
extra, missing, swapped or mistyped cases 0 with normal exit. A native run
with the Dockerfile package versions and one with NumPy 2.5.5 / SciPy 1.18.1 /
Pillow 13.0.0 agreed on the oracle and core diagnostics. The pinned NumPy
build on macOS emitted matrix-product runtime warnings; outputs were finite
and the reported angular summaries agreed. Harbor 0.31.0 with Docker
on Linux arm64 independently returned oracle 1 and nop 0. The PR description
reports the separate blind model trial; these controls are not that trial.
