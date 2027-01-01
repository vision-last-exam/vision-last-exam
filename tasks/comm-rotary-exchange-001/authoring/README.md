# From the contacts to a replayable switch test

The question is what happened to the **test lines** on a rotary return. A real
instrumented dial drives a controlled optical measurement simulation. The
interferometer and thirty-way register belong to the simulated fixture.

## Independent records

- Source [Mark Fickett, Rotary Dial, Dialing Back with LEDs](https://commons.wikimedia.org/wiki/File:Rotary_Dial,_Dialing_Back_with_LEDs.ogv),
  [original file](https://upload.wikimedia.org/wikipedia/commons/6/6e/Rotary_Dial%2C_Dialing_Back_with_LEDs.ogv),
  CC BY 3.0. See NOTICE. Source SHA-256
  `33d9cb62d9c184f5a4068e43144e5f49c5208c308d0b7520cf906b0eae323411`.
  Frames 60 through 419 at 30000/1001 fps are replayed at 30 fps. The
  microphone is read in decoded sample order from time zero. To replay
  the original 44.1 kHz signal at the same accelerated rate as the frames,
  resample by (12000 × 1000)/(44100 × 1001), retain samples
  [24000,168000) and apply one gain. The simulator uses the rounded
  signed PCM counts also stored in the deliverable.
- The red off-normal lamp identifies four dial cycles. The green lamp is on
  the normally closed pulse contact. The camera samples the lamps, so use
  changes of sampled state, not claims about sub-frame contact times. The
  constructor counts bright chromatic pixels separately in the two lamp
  windows. The green thresholds 120 to 245 in steps of five all give 54
  edges. Every green threshold from 148 to 174 also yields identical
  frame indices. Red thresholds from 276 to 431 give identical windows.
  With green < 160 and red > 350 the four red intervals
  [22,72), [104,139), [163,236), [269,339) contain 5, 3, 10 and 9 breaks.
  The response starts closed and returns closed. The replay uses the same
  intervals regardless of solver performance. All lamp pixels are above the
  crop. The stop, rear shaft and gear remain visible. There are no faces.
- Each edge independently commands a reversal in each of three ten-position
  banks. The generator writes the command log **before** synthesizing images.
  One seed fixes the program, initial polarities and gains. Independent
  streams set timing, optical bias and noise. No branch is a human label.
  The source determines the edges and excitation, the simulated controller
  determines which branches switch. The original three-digit question
  [MIB 15](https://github.com/evolvent-ai/multimodal_inference_bench/tree/ce6644699bda7cbe33fa75ddfe307e1d60825b72/tasks/wyr-rotary-dial-002)
  motivated the choice of mechanism only.

## Measurement model

This is a sampled test bench with a buffered drive and frozen optical
exposures. It need not display adjacent time samples across a buffer reload.
The delay bank is a transversal filter. Each line has a gain and a latched
sign. A damped multimode impulse response with a delayed reflection models
a shared phase transducer. Two equal-amplitude optical fields subtract at
the dark output. Squaring the field magnitude and normalizing the maximum
gives (1 − cos φ)/2. A proportional deflector therefore moves the scan
by 0.18 (1 − cos φ) pixels. Each block of 25 rows gets its own reference
phase and one of sixteen buffer origins. A fixed cable permutation
connects sample-and-hold channels to row drivers. It acts only on the
deflection signal, leaving the photographed scene in spatial order.
There are 5,760 such blocks. Each source frame supplies a separate
optical background with the same spot profile. The simulator models a projected replay. It makes no assumption
about rolling shutter timing in the original camera.

The intended experiment is to recover a lost switching program from a
bench replay. A buffer can present an uncertain read pointer at each
reload. A sampled reference can hold a different bias after each reset.
Exchanging cable positions on a fixed fan-out preserves the channel order
across all blocks. These are controlled measurement conditions. No
experimental claim is made about a commercial device or its tolerances.

For block b of frame f and physical row r within the block, write
n = 400f + 25b + wiring[r] − latency[f,b]. If x is the recorded PCM,
h the shared impulse response and g the unsigned gain vector, then
φ = bias[f,b] + Σ_j sign[f,j] g[j] (h ∗ x)[n−j].
The waveform is zero-extended on the left. Gains are dimensionless and
h is in radians per PCM count. The Gaussian widths in the prompt are
1.72/1.2 and 1.18/1.2, accounting for resampling.

A constant global sign reversal and a compensating phase change cannot
be observed. Neither can a common gain traded against transducer scale.
Both leave the **changes** of branch signs invariant. Nominal gains need
not be recovered individually to score.

## Reconstruction

1. Estimate relative horizontal displacements using the horizontal image
   gradient and adjacent-row differences. Take two additional vertical
   differences to suppress slow background variation. Downweight rows
   with little horizontal texture. For fitting the phase response,
   discard differences that straddle reloads.
2. Regularize the inverse of the third difference over the full frame.
   Estimate 25-by-25 row correlations separately in quiet intervals and
   the loudest third of frames. Fast phase wrapping at high excitation
   weakens correlations between successive samples. Subtracting 0.8 times the loud
   correlations from the quiet ones reduces the shared spatial bias. Find a
   high-weight open path on this difference matrix by repeated segment
   reversals. Compare the two directions by their microphone fit.
3. Use the microphone to find low-energy intervals. While the switches
   hold, the effective 53-sample response combines 30 signed gains with
   24 transducer coefficients. Initialize using high-order moments of
   whitened correlations. For each possible latency project onto the sine
   and cosine of the predicted phase. This eliminates the unknown bias
   and even allows rival explanations to fit a free amplitude. Alternate
   latency selection with continuous optimization. Retain three low-residual
   intervals. No source indices or generator seeds are used by the solver.
4. For two recovered impulse responses, commutativity gives the same
   cross-convolution with the other interval's signed gains. Stack these
   equations and take the last right singular vector. Resolve signs and
   jointly fit the common filter and gains by alternating least squares.
5. Given a state, all possible successors are a hold and 1,000 triples.
   Rank them by summed block residual after minimizing over 16 origins
   per block. The partial-cost pruning uses nonnegative residuals. It
   preserves the best two costs. Propagate the resulting state, including
   across long pauses. A flipped branch is read from the state difference.

The empirical separation checks are conditional on the fitted instrument.
Global uniqueness of the full nonlinear inverse problem remains unproved. The reverse
test starts at the forward endpoint. It does not use the constructor's
polarities.

## What can be verified

- **Wiring.** An independent integer program closes the path with a
  dummy vertex, enforces degree two and eliminates subtours. Excluding
  the winning edge set gives the best distinct undirected path. At
  regularization 0.003 these scores are 7.00832 and 6.95772. The same
  path is uniquely optimal up to reversal at 0.002 and 0.004. On the
  first quiet interval the two pilot fits have normalized residuals
  0.42385 and 0.41986. Straight-through wiring gives 0.49925.
  Pilot scores only order the trials. Full fits distinguish the two
  directions with residuals of 0.41276 and 0.01239.
  This certificate concerns the path objective alone.
- **Physical fit.** The three accepted intervals are frames 2–46,
  77–120 and 144–190 inclusive. Mean normalized residuals are
  0.01239, 0.02154 and 0.02097. The last two singular values of the
  cross-convolution system are 0.26245 and 0.08655. The minimum ratio
  of runner-up to winning residual across 360 frames is 6.10571.
- **Robustness.** Tracking in reverse reproduces every state. Adding
  independent Gaussian errors with standard deviation 0.003 pixels to
  the row displacement observations and repeating the entire calibration
  and scan twice recovers both the wiring and all 162 decisions. The
  minimum ratios are 6.11059 and 5.48392. These two stress tests
  do not define a measurement tolerance for other recordings.
- **Causal control.** Swap only the first opening and closing commands
  in bank B. After the closing, both branches have toggled exactly once
  in both versions. All 144,000 PCM samples and 359 luma frames are
  identical. Frame 52 differs in 29,995 pixels. The decoder changes
  exactly decisions 1 and 4 (zero-based) and matches the alternate log.
- **Conditional tests.** Fit the instrument on the full recording. At
  each of the 54 edges supply its time and the recovered pre-edge state
  and rerank the 1,000 possibilities. Intact data give 162/162. Moving
  audio forward by one frame gives 17/162. Assuming identity wiring
  gives 15/162. Neither ablation recovers a complete edge. With all
  that side information, the first 25 rows alone give **162/162**.
  A separate scan using only those rows after full-data calibration,
  given the initial state but no edge times or later state resets,
  matches 360/360 full states.
  Instrument identification is the main challenge. There is substantial
  spatial redundancy after successful calibration.
- **Shortcuts.** Even given exact edge times and the other three
  returns as training examples, nearest-neighbor and kernel ridge
  predictions on three-frame windows yield the following counts.
  Every method gets zero complete edges and zero complete pulses.
  Predicting only zeros gets 23/162 switches. Uniform blind guessing
  even with the lengths given succeeds with probability 10^(-162)
  under independent uniform commands. This describes a guessing
  strategy, not a bound on informed inference.

  | Features | 1-NN correct / 162 | Ridge correct / 162 |
  | --- | ---: | ---: |
  | Video packet sizes and byte histograms | 19 | 17 |
  | RMS, peak, zero crossings and audio spectrum | 15 | 24 |
  | Luminance moments and histograms | 18 | 18 |
  | 8 by 7 thumbnails | 18 | 15 |
  | All features together | 12 | 16 |

## Reproduction

Run from the task directory. Use Python 3.11 with the exact environment
wheel versions, FFmpeg 7.0.2 with libx264 for regeneration only, and an
unmodified copy of the linked source file. The byte comparisons below
use the same encoder build. To compare payloads across muxers, SHA-256
over concatenated signed little-endian mono samples is
`d5ab1b687e44566a454c32045d5a77b20ae69d1548131e67a5698d1a2ab5bceb`.
The 360 consecutive 400 × 420 luma planes in row-major order with no
padding hash to
`2e4c72a79046be1df82a4134d45e9098af0c64af07c8b8f24b7d15937e96dc34`.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d=$(mktemp -d)
python3 authoring/build.py /path/to/original.ogv "$d"
cmp "$d/environment/assets/dial.mkv" environment/assets/dial.mkv
cmp "$d/tests/gt.json" tests/gt.json
python3 authoring/check.py
python3 authoring/attacks.py
python3 authoring/ablate.py
python3 authoring/wiring.py
python3 authoring/stability.py
python3 authoring/control.py /path/to/original.ogv
```

The verifier uses only Python's standard library. The oracle reads just
the submitted Matroska file and writes its own answer. The generator,
threshold windows, seed, test log and verifier are outside the runtime
image. See blind.json for trial results and harbor.json for container
evidence.
