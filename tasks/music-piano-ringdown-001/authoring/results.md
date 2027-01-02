# Evidence from the released sensor files

[Method and reproduction](README.md) · [Audit by trial](audit.json) · [Blind runs](blind.json)

The previous submission used integer optical tilts, an exactly aligned
aperture and deterministic rounded intensities. All three coding sessions
solved it. This revision keeps the WAV, every drive, every tick, the twelve
installations, switch array, clock errors, grading code and target JSON.
The film and power image change. Both are simulated. Source checksums and
the three assets reproduce byte for byte with the pinned stack.

## Can a simpler optical model explain the video?

For each 48-frame block, fit two static coefficients per pixel on frames
28–47 and predict frames 0–27. The following [controls](carriers.py)
grant the true tap assignment, reference settings and mechanical motion,
then change one term before refitting those coefficients. Values are
held-out RMS errors in gray levels, averaged over the twelve installations.

| Forward model | RMS |
| --- | ---: |
| Full model | 0.607 |
| Tilt rounded to the nearest whole cycle | 46.64 |
| Omit curvature | 62.67 |
| Freeze the membrane | 70.39 |
| Shift the motion by one frame cyclically | 74.54 |

These interventions isolate model mismatch at the logged settings. They
do not rule out all alternative estimators. A single pixel's static phase
is uniform, but the relative motion of neighboring speckles persists.
Absolute [temporal correlation](correlation.json) averages 0.287 for
horizontal neighbors and 0.185 after spatial permutation.

## Independent reconstruction and prediction

The [inverse](../solution/decode.py) sees only the three media files.
On the final 20 frames per block it recovers all 12 wave speeds, 3,456
mass and spring grades and 240 clock offsets. Two installations need a
second reference hypothesis. In development, the first coarse trajectory
alone failed on multiple blocks. No block was replaced. Relative tilt
RMS is below 0.00022 cycles per field on every block, compared with at
least 0.26 for the nearest integer. Curvature RMS stays below 0.0017 in
the units of the prompt.

To evaluate the inferred dynamics on unseen frames, [audit.py](audit.py)
then uses the instrument logs for beam, tap and time. It resolves the
nuisance sign and tap, fits per-pixel static coefficients on the last
20 frames and extrapolates the mechanical state to the first 28.
Held-out RMS ranges from 0.614 to 0.624 gray levels. No log enters
the inverse. The comparison above uses the actual mechanical state.

The reconstructed aperture exactly reproduces all 6,889 flat-field
pixels. Offset error is below 0.00000053 pitch on this instrument.
The 240 highest nonzero raw flat-field autocorrelation peaks include only 198 of the
236 distinct relative displacements. Requiring consistent translations
and binary reprojection recovers all 16 masks. [Registration stress
tests](stress.json) recover all 29 patterns with offset errors below
0.0000009 pitch. This includes the release and 28 development patterns.

## Is one blur estimate enough?

Grant the correct 16 integer translations and binary pattern. The best
common 3 by 3 convolution, even with unrestricted weights and a DC
offset, misses the flat field by 1,165 levels RMS. This includes the
single common registration model used during development. Fitting the
32 separate shifts gives a maximum residual of 0.499 level or less.

The [conditional registration check](overlap.json) expands each
translation into nine neighboring copies. On this instance the resulting
6,889 by 144 matrix M has full column rank. Let L take horizontal and
vertical first moments of each group of nine weights. For a physical
translation those moments are the two displacements. The rows of
R = L pinv(M) reconstruct L from M with maximum entrywise error below
3e-15. Two weight vectors giving the same rounded flat field differ in
predicted transmission by at most 1/4095 per pixel. Multiplying by
each row's absolute sum in R and adding the numerical residual bound
for two sets of 16 normalized stencils gives an interval width below
0.000972 pitch in every coordinate. This is conditional on the integer
support, and it is specific to this instrument. See [overlap.py](overlap.py).

The first support search failed on several development patterns.
Adding residual-based exchanges and checking sign choices for overlapping
stencils recovered all 29 without changing any images or offset draws.

## Reconstruction of the commands

Of 120 pairwise switch estimates only 56 initially agree with the log.
Joint inference recovers all 16 rows up to order and whole-row reversal.
The initial command proposals match 184 of 288 events. The final joint
fit recovers 288. Reintegrating the inferred drives at 8 kHz and
independently evaluating the [finite exponential sum](canonical.py)
agree to within 0.00019 count across 82,668 pixels. Against the actual
noisy observations, per-trial RMS divided pointwise by predicted noise
standard deviation ranges from 0.986 to 1.012. The binary verifier
checks the controller records, with no noise tolerance on the answer.

## Do spatial registration and mechanical calibration matter?

For each [intervention](ablate.json) let all 2,304 modal powers in the
6,889-pixel image vary freely, even allowing negative values. Compare
its least-squares RMS with that for the calibrated instrument on the
same image. The table gives the smallest ratio across all twelve trials.

| Intervention | Minimum factor, rounded down |
| --- | ---: |
| Round transmissions to binary gates | 7,258× |
| Move one gate by one pixel | 4,932× |
| Change wave speed by one m/s | 29× |
| Use mean mass and spring grades | 9,311× |
| Use the next installation | 8,680× |

The calibration video alone contains no piano input. The power map alone
does not name the keys. Permuting the bank and relabeling all commands
leaves the optical experiment invariant. The tests above quantify the
cost of particular wrong calibrations. They do not establish that
estimating the instrument from the power map alone is impossible.

## Separation relative to the actual noise

Hold the inferred mechanics and transmissions fixed. Let r be the raw
image residual of the recovered commands, A the masked measurement
matrix and s its smallest singular value. A competitor fitting at least
as well in Euclidean norm must lie within 2 ||r|| / (2^24 s) in scaled
modal power, by the triangle inequality. Here s exceeds 1.23 and the
condition number stays below 410. [separation.py](separation.py) checks
the following alternatives, holding all unlisted variables fixed.

| Competitor | Scope per trial | Minimum distance / radius, rounded down |
| --- | --- | ---: |
| Change a switch row | 2,047 per repeat, modulo reversal | 4.85 |
| Replace both commands at one site | 11,519 per site | 5.41 |
| Swap triggers across sites | 264 pairs | 16.98 |
| Common nonzero tick shift | Minimum fractional change | 4.76 |

For the one-site test, fixing 22 events leaves ten unused records
including the two at that site. There are 45 pairs and 256 possible
tick combinations, excluding the original combination. Centering over
repeats removes the self term and gives a lower bound on distance.
These numerical exclusions concern raw residual and specific classes
of rivals. They do not prove global uniqueness under simultaneous
changes to the optics, mechanics, switches and commands.

## Robustness and limits

- [Fresh photon noise](replicate.json) changes both visual assets and
  recovers 288/288 from the encoded files. [Transfer](transfer.json)
  changes commands, speeds, switches, free states, aperture, registration,
  optics and photon draws while retaining load inventories and clocks.
  It recovers all twelve installations and 288/288 from quantized arrays.
- [Full redraw](unseen.json) uses the previous public commit as a new
  seed for every stream, including inventories and clock offsets. This
  is a stress test, not an additional scored instance. It recovers
  11/12 calibrations and 240/288 triggers. Four readings exceed the 32-bit
  range, so this test keeps all readings in memory with a wider counter.
  The distributed image has no overflow. Trials 6 and 10 of the redraw
  each miss all 24 events. Only trial 6 has an incorrect mechanical fit.
  The [switch diagnostic](signs.json) finds one wrong polarity in each
  of two shared rows. Substituting the logged mechanics for the one bad
  fit recovers all 16 rows. This diagnostic stops before command search
  and cannot attribute all of trial 10's errors to that discrepancy.
  The common-offset development
  version had three overflows on its corresponding stress panel and
  recovered 264/288 with a wider counter.
- A lower-count, single-page 16-bit development test with 1,024
  effective electrons per gray level failed to recover the switch array
  on transfer. The release preserves a wider counting range. No trial
  was screened out on the basis of residuals.
- [Without media](no_media.json), the two fixed schedules score 2 and 1
  exact events. [Audio statistics and packet sizes](single.json) reach
  at most 5/288. [Ridge and nearest neighbors](controls.json) with the
  other eleven logs reach at most 3/288. Isolated record matching with
  known installations reaches 2/288. Uniform guessing over valid schedules
  succeeds with probability (2^12 / (perm(32,24) × 16^24))^12.
- [Verifier regression](regression.py) passes 340 cases, including all
  288 single-tick substitutions at 287/288 and reward zero.

## Independent attempts

Each session had the same prompt and media, one CPU, 4 GiB and at most
12 minutes or 36 Python calls, whichever came first. The task itself
allows two CPUs and 7,200 seconds. No session received grading feedback.
The [records](blind.json) distinguish the static control, integer-tilt
submission, common-offset development panel and this revision. The
submitted prompt and input hashes match [Harbor](harbor.json).

| Run | Python calls | IDs at correct driver | Exact events | Complete trials | Reward |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 34 | 288 | 288 | 12 | 1 |
| 2 | 36 | 103 | 7 | 0 | 0 |
| 3 | 35 | 288 | 288 | 12 | 1 |

Runs 1 and 3 recovered shutter groups and mechanical loads from the
film, then inferred the switches across trials. Run 2 exhausted the
Python budget with a valid answer. It reported incomplete phase recovery
and uncertainty in the loads and polarities. Its internal estimates
match 12/12 speeds but only 1,555/3,456 load grades after nearest-
integer rounding. Of 103 records at the correct driver, only seven also
had the correct tick. Two complete solves remain a difficulty concern.

These results describe three short attempts at this instance. They
do not estimate full-budget success or isolate a causal effect of
introducing any one of the sensor changes.
