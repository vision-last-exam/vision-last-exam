# Measuring twelve volume changes

This revision replaces the pilot-selected windows in
[PR 423](https://github.com/vision-last-exam/vision-last-exam/pull/423).
The original solver fails on the replacement. A stepped-tube model
recovers all twelve increments from the three distributed inputs at
the original 18 mL limit. The [sampling record](sampling.md) and
[failed estimates](crossfit/README.md) describe how this result was
obtained. No windows or targets were revised in response to a score.

Twelve real pours share a single digital acoustic measurement. A solver
needs the early waterline in each silent crop and the later resonance
of its source in a mixture. The microphones share an unknown permutation,
clock offsets, rates, polarities and gains across all sources. A wrong
receiver assignment can affect every estimated change.

The two frozen silent pour-volume tasks estimate a total. The related
phys-hidden-prop-av-001 ranks final fractions in opaque vessels from
the same dataset. Here the task recovers nominal changes for a single
bottle geometry across unobserved gaps. The output describes the
specified cylindrical measure. It does not estimate mass or actual
internal capacity.

## Capture and reference

[NOTICE](../NOTICE) records the license at the pinned version of Sound of
Water. The nineteen SHA-256 digests in [captures.json](captures.json)
match its Git LFS records. [Sampling and prior failure](sampling.md)
gives the deterministic whole-session split, timing rule and checks
against the original annotation table. The builder downloads that
table as well as the source videos if absent.

Source pixels are registered from the lip to the base over 160 rows,
using the green channel in the bottle region. Each 43-frame FFV1 clip
is compared pixel for pixel after encoding. The soundtrack uses original
presentation times. Each reference excerpt has constant RMS. In the
[simulated array](array.md), the twelve real waveforms are equalized in
two bands, delayed with guard samples, summed, resampled and quantized.
Only the earlier images and later array sound are present for queries.

The first three elements of each question record specify camera ID and
two frame indices. [optical.py](optical.py) processes the original video
at both times, including the withheld later frames. It tracks a rising
edge of temporal activity and estimates the centroid of excess motion
near the surface. At each endpoint take the median of five overlapping
strips. Multiply the difference in rows by π × 3.25² / 10. Only the
final nominal mL value is rounded, to 0.01 mL. See [readouts.json](readouts.json).
Neither acoustics nor model estimates enter this calculation.

The last two fields of a question record are coarse, grid-based visual
readings by a coding assistant from the earlier data audit. They have
no role in scoring or selection. They disagree with the instrument
by more than 18 mL on q00, q05 and q09 (maximum 34.00 mL). They are
insufficient to set the tolerance.

The [optical repeatability check](optical_repeatability.md) treats the
existing 18 mL limit as fixed. An independent local motion detector
differs by at most 16.45 mL across the 19 scheduled calibration pairs
and 9.67 mL on the twelve questions. Dropping a strip independently at
each endpoint, shifting both timestamps by up to one frame and allowing
another row at each end changes the question measurements by at most
13.86 mL. The report includes failures under extrapolation and on one
scheduled calibration pair under this combined stress. These tests
measure repeatability of the nominal observation, not absolute accuracy.

## Inverting the recording

The [array solver](../solution/unmix.py) tests receiver pairs and clock
rates. It identifies the two endpoints through the shared residue of
time differences. It recovers the interior marks and clocks by assignment,
refines source directions using all channels and alternates reconstruction
of guarded source waveforms with correction of individual receiver gains.
The total direction sum, asymmetric receiver marks and reference clock
resolve otherwise ambiguous symmetries.

[Diagnostics](audit.json) recover all 28 marks, offsets, polarities and
clock rates and all 12 directions. The initial endpoint peaks include
11 true directions. Fitting all channels resolves the missing one. After
registration, the minimum singular value of the steering matrix exceeds
1.93 and its condition number stays below 3.86 from 300 to 840 Hz.
This bound uses a 1 Hz grid and a spectral perturbation bound between
grid points. It concerns separation given geometry, not the relation
between pitch and water level. Interior correlations with the original
sources exceed 0.961, off-diagonal magnitudes are below 0.047, and the
moving-centroid model's tracked frequencies change by at most 0.017 Hz.

## From two acoustic modes to the second observation

The [reference implementation](../solution/tube.py) models the air
column as two joined tubes. The water end has zero axial velocity.
Pressure vanishes at the effective mouth. Matching pressure and
volume velocity at the shoulder gives
`tan(k L_body) tan(k L_neck) = A_neck / A_body`, with wavenumber
`k = 2π f / c`. The two lowest branches respond differently to level.
The implementation uses a continuous phase expression to avoid poles.
Length in millimeters equals registered row displacement.

Fit a single shoulder row, effective neck length and area ratio from
the twenty calibration pairs. Compare candidate trajectories with
local log-power excess in overlapping windows. Integrate over a range of
row offsets and filling rates for each pair. For a later sound, traverse
a grid of levels and speeds. A fundamental-only estimate downweights
second-mode tracks far from it. Average over the resulting scores, then
subtract this later row from the earlier optical row. This is an
effective acoustic approximation, not a measurement of bottle dimensions.

After the previous failures a separate coding agent was asked to model
the acoustics. It received the instruction, the motion-centroid optical
function, the decoded clips and the separated and reference sounds.
It did not receive test scores, targets or earlier predictions. The
[blind estimate](tube_estimator.json) was fixed before grading. Its
maximum absolute error is 15.4254 mL, with 8.2112 mL mean absolute
error. The [full oracle](../solution/decode.py) includes receiver
registration, unmixing and optical measurement. It requires no
intermediate files or precomputed estimates.

The [tube audit](tube_audit.json) also holds out each synchronous
calibration pair in turn. The mean absolute discrepancy is 10.18 mL
and the maximum is 25.22 mL. Only 18/20 are within 18 mL. These pairs
may share recordings. Some query frequencies require extrapolation.
Success on this fixed task does not guarantee arbitrary-window accuracy.

## Earlier model and failure analysis

For a fixed neck the inverse squared cavity frequency is approximately
affine in the free air volume. The [spectral estimator](../solution/ridge.py)
integrates curved trajectories under locally steady filling. The visual
estimate uses local motion centroid tracks in the silent crop. Fit a
line to the twenty optical and acoustic pairs. Apply that mapping to the
later array sources and subtract the inferred later level from the
earlier one in registered image coordinates. The [cross-fit report](crossfit/README.md)
separates this candidate from the original estimator and other controls.
All stress cases in audit.json and ablate_views.json describe the
moving-centroid, inverse-square model. They include its failures.

### Localizing the earlier failure

The [error breakdown](error_budget.json) compares the already frozen
estimates with the full optical readings. It separates the early-image
term, the late inference using the raw isolated sound, and the additional
effect of two-band conditioning, mixing and recovery. The three signed
terms sum to the prediction error within 0.01 mL after rounding.

For q10 the early-image estimate agrees with the full-video operator.
Using the isolated recording already gives a signed error of −23.679 mL.
Conditioning and separation add about −0.014 mL. The limiting step
for this estimator is converting sound to a later waterline, even
before mixing. This does not prove that the inverse task is impossible.
The optical operators share a motion-centroid definition, so exact
early-row agreement does not measure physical accuracy.

## Shortcut checks

With the stepped-tube model, the fixed noise injection, re-quantization
and two-frame trimming at both ends of each query clip still give 12/12
in [tube_audit.json](tube_audit.json). Replacing either endpoint with
the mean calibration row gives 0/12. Substituting the nearest calibration
clip using packet sizes, brightness or histograms gives 0/12. Matching
the center image gives 1/12. The eight source shuffles reach at most
6/12. These are fixed controls, not bounds on all shortcut strategies.

None of the [thirteen controls](baselines.json) passes, including
no-input, acoustic-only and optical-only estimates. The strongest
reaches 6/12. [Ablations](ablate_views.json) use the earlier inverse-square
acoustic decoder and substitute optical features. The eight
nearest-neighbor or linear fits on packet size, luminance or unordered
histograms achieve 0/12. The center-frame nearest calibration image
achieves 1/12. None of 24 shuffled controls passes. Some frame shuffles
retain enough motion information for 10/12. The original ordering is
therefore not equally important to every estimate.

## Reproduction

Use the image's Python 3.11 dependencies. Only the source rebuild needs
upstream downloads. Set SOURCE to an empty directory or a cache containing
the MP4 files and localisation.csv. Set OUT to an empty output directory.
Run from the task directory.

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python authoring/build.py "$SOURCE" "$OUT"
diff -qr environment/assets "$OUT/assets"
cmp tests/gt.json "$OUT/gt.json"
cmp authoring/controller.json "$OUT/controller.json"
cmp authoring/readouts.json "$OUT/readouts.json"
python authoring/provenance.py "$SOURCE/localisation.csv"
python authoring/optical_repeatability.py "$SOURCE" calibration
python authoring/optical_repeatability.py "$SOURCE" questions
python authoring/crossfit/evaluate.py "$SOURCE"
python authoring/crossfit/transfer.py "$OUT/transfer"
for name in legacy centroid average texture robust independent consensus stack; do
    dir="$OUT/transfer/$name"
    VLE_WORKSPACE_DIR="$dir" VLE_LOG_DIR="$dir" bash tests/test.sh
    cmp "$dir/report.json" "authoring/${name}_estimator.json"
done
python authoring/audit.py "$SOURCE"
python authoring/error_budget.py "$SOURCE"
python authoring/tube_audit.py
python authoring/regression.py
python authoring/chance.py
python authoring/baselines.py
python authoring/ablate_views.py
python authoring/replay.py
python authoring/sensitivity.py
~~~

The [earlier Harbor record](harbor_centroid.json) belongs to the
inverse-square attempt, including its failure. The [current oracle
diagnostic](tube_estimator.json) is checked against the container
report. To reproduce it directly, copy the three media files to a
fresh workspace, set VLE_WORKSPACE_DIR and VLE_LOG_DIR to that
directory, then run `bash solution/solve.sh` and `bash tests/test.sh`.

The [frontier evaluation](results.md) and [record](blind/runs.json)
refer only to this manifest. The controller passes no grades or source
identifiers to the agents. The [Harbor record](harbor.json) gives the
image input hashes, CLI options and trial outcomes for this version.
