# Reconstructing piano commands from power measurements

[The starting question](https://github.com/evolvent-ai/multimodal_inference_bench/blob/ce6644699bda7cbe33fa75ddfe307e1d60825b72/tasks/xbw-score-c02/instruction.md)
concerns simultaneous piano notes. Here, twelve drivers excite a loaded
membrane. A separate calibration film shows how the instrument moves.
Only an integrated image per trial records the effects of the commands.
The acoustic recordings define the possible inputs. Neither a performance
nor a visible keyboard is available. This differs from VLE's
music-piano-silent series, music-polyphonic-av-001 and phys-chladni-video-001
in requiring identification of a transient input through a changing
mechanical system with unobserved switching and a moving aperture.
No MIB files, code or labels are used.

## Sources and experimental design

Only the piano strikes are recordings. This is a controlled simulation
of an optical sensor, with sampled interference, subpixel area integration
and independent counting noise. It assumes instantaneous shutter taps,
linear mechanics, exact mean gain, a finite modal basis and a noiseless
flat-field calibration up to rounding. It makes no claim to model the
noise or acquisition rate of a specific laboratory device.

[FreePats Upright Piano KW](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html#UprightKW)
provides CC0 recordings of a Kawai upright made in January 2017 by
Gonzalo and Roberto using a Zoom H1. See [NOTICE](../NOTICE) for license,
archive hash and attribution. [sources.json](sources.json) identifies
the 16 keys and two strike levels in bank order. [bank.py](bank.py)
reads the first 250 ms, mixes the two channels, resamples to 8 kHz,
takes 200 ms, removes DC, balances RMS and applies a common gain before
PCM16 quantization. The ordering is fixed independently of the trials.
The simulated observations are CC BY 4.0, credited to Youxin
Jiang. No people appear.

In the earlier control a separate image was available for each
of 16 repeats. Two frontier efforts solved the control in full.
Here the same commands, mechanics and switches drive a
single integrating detector. The 16 repeats contribute differently
across pixels. The first integrated version used a dominant shutter and a rest
image. A subsequent version (221749c) used four equal-probability
taps, whole-cycle changes in tilt and exact pixel registration. All
three independent sessions solved that version. See [blind evaluations](blind.json).

An intermediate noisy version still assumed a single fixed offset
for all 16 positions. Three more sessions solved it. A moving screen
can settle at a different subpixel location at every stop. We therefore
calibrate the whole sequence of 32 lateral errors. This model represents
a repeated scan along a fixed path. It assumes no pass-to-pass jitter.

This revision retains all commands, the WAV, mechanical loads, clock,
switches, integer aperture shifts and free states. It relaxes the
plane-wave, integer-frequency and aligned-pixel assumptions. Neither
camera supplies a noiseless experimental reading. Every trial is retained.
The verifier, target file and number of events are unchanged.

[streams.py](streams.py) keys the release to upstream revision
f562e0b00e572a00b4fc67d43f6fb105f665f6bc. Stream 1 chooses 24 different
records, 24 independent ticks and the speed per trial. Stream 2 assigns
the two inventories. Streams 3 through 6 supply timing errors, switches,
pixel properties, reference beams and calibration states. Stream 7 generates the moving
aperture. Streams 8, 9 and 10 supply camera shot noise, subpixel
registration and power shot noise respectively. [plan.py](plan.py) and
[loading.py](loading.py) write the logs before [experiment.py](experiment.py)
renders anything. The ground truth is a direct projection of the drive
log. Every draw is retained. No sample is selected by solver residual or
model performance. The generator and seeds are outside the image.

## Reproduce from the source archive

Use Python 3.11 with the pinned packages in the Dockerfile. From this
task directory set SAMPLES to the unpacked samples directory. The
following commands compare original member hashes, all media and GT.
Bitwise codec reproduction was tested on Linux x86-64. Changes to
numerical libraries, BLAS or codecs may affect exact bytes.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
work=$(mktemp -d)
python3 authoring/bank.py "$SAMPLES" "$work/clean"
cmp "$work/clean/sources.json" authoring/sources.json
python3 authoring/experiment.py "$work/clean/bank.wav" "$work"
for f in bank.wav decay.avi power.png; do
    cmp "environment/assets/$f" "$work/$f"
done
cmp tests/gt.json "$work/gt.json"
mkdir "$work/ws"
cp environment/assets/* "$work/ws/"
VLE_WORKSPACE_DIR="$work/ws" bash solution/solve.sh
VLE_WORKSPACE_DIR="$work/ws" VLE_LOG_DIR="$work/log" bash tests/test.sh
cat "$work/log/reward.txt"
for test in audit carriers correlation controls single no_media stress overlap ablate transfer replicate unseen regression; do
    python3 "authoring/$test.py"
done
python3 authoring/unseen.py --switches
```

The solver reads only the three files in the clean workspace. None of
the other commands are needed by the agent. [results.md](results.md)
summarizes the tests and their scope.

## From the film to the installation

Write the reference field in cycles as a linear tilt and a quadratic
wavefront term on centered coordinates. A constant phase can absorb
any fixed optical path. Neither the tilt nor the curvature is tied to
a detector Fourier bin. The calibration detector counts photons with
mean 512 times the underlying gray level. At level 128 the resulting
standard deviation is 0.5 gray levels before rounding. This puts shot
noise on the scale of quantization. The model does not add read noise.

A uniform static phase removes all motion information from the
single-frame marginal, even after photon counting. Products of two
frames retain a difference phase. The inverse scans a bank of quadratic
phase corrections on these products and scores approximate closure of
signed frequency differences on triangles through four other anchors.
After synchronizing a tap it pools estimates from paths through those
anchors and refines the beam parameters by maximizing temporal coherence.

The final fit removes a sine and cosine coefficient per pixel using
variable projection. To separate the unknown wave motion from the
moving reference, it fits the sine basis jointly with the components
of the constant, two tilts and curvature orthogonal to that basis.
The fixed boundary is crucial here. A spatially tilted reference can
imitate low modes in the interior but cannot vanish on all four edges.
The time-independent part is absorbed into the static phase, and an
arbitrary common sign and time origin into the free modal coefficients.
The solver uses the final 20 frames, trying alternative paths when
photometric or mechanical residuals suggest a phase slip. The first
28 frames are reserved for evaluation. No beam, tap or clock log enters
the inverse.

Each unit-peak bare mode has generalized mass one quarter of the bare
mass. Let G be the matrix of sine modes evaluated at load points, divided
by 6.5, and let B contain the squared bare angular frequencies on its
diagonal. The mass and stiffness matrices in these units are

```text
M = I + 0.012 G^T diag(m) G
K = B + (2 pi 60)^2 G^T diag(k) G
K W = M W diag(L)     W^T M W = I
s = -12 + i sqrt(L - 144)
```

The damping matrix is 24 M. The solver estimates the shared frame
times and speed, fits a free sine and cosine coefficient for each
loaded mode and uses eigenvector and frequency derivatives to refine
the loads. Sorting into known grade counts enforces the inventory.
The timing anchor removes an arbitrary time origin. Calibration does
not require observing the piano excitation.

## Calibrating an unknown moving aperture

The 16 nominal translations are integer-valued. A repeat-specific
position error of up to 0.20 pitch along each axis gives a weighted sum
of four neighboring transmissions at each pixel. Weights are areas of
overlap. The vibration at a pixel center represents that pixel. The
flat-field scan reports 4095 units for one full opening, so 16 full
openings fit in 16 bits.

[Registration](../solution/register.py) uses the expected blur only for
initialization. The mean absolute displacement on one axis is 0.10 pitch,
so a cell contributes 0.90 to itself and 0.05 to each neighbor on average.
Deconvolving that separable response gives an approximate aperture count.
Peaks of its autocorrelation suggest differences between the integer
translations. Assemble a consistent set and use single-position changes
to test weak peaks. A missing translation may show up in the correlation
of the estimated pattern with the reprojection residual.

For each candidate support, regularized Fourier division recovers an
approximation to the common binary screen. Alternate binary projection
with estimation of the individual overlap weights. A fit to the nine
neighboring shifts of each translated screen initializes the two
displacements from the horizontal and vertical moments. Refine them
jointly using area derivatives, then use linearized minimax steps for
pixels near the rounding threshold. Require every quantized flat-field
pixel to agree. Absolute origin and repeat order remain unobservable.
Sorting masks by packed bits simply fixes the same order for the switch
rows. [overlap.py](overlap.py) checks the rank and offset sensitivity
independently on the actual flat field.

## Recovering switching and commands

For one mode write z for the complex displacement amplitude at 208 ms.
A velocity impulse contributes its projection on the mass-normalized
mode times exp(s times elapsed time) divided by the damped angular
frequency. The renderer steps forward at 8 kHz. The inverse evaluates
the finite exponential sum, including the final negative sample, for
all 6,144 possible driver, record and tick triples. The last possible
impulse occurs at 207.5 ms.

Uniform independent modal phases remove cross-mode interference.
The expected squared velocity per mode is L times squared amplitude
divided by two, including the decay derivative. Within each mode the
driver inputs still interfere coherently. For a pixel p, repeat r, and
mode j let A[p,r] be the transmitted fraction, B[p,j] the squared mode shape and
u[r,j] the scaled modal power L[j] |z[r,j]|² / 100000000. The expected image
before rounding is

```text
2^24 sum_(r,j) A[p,r] B[p,j] u[r,j].
```

For expected reading m the detector returns round(Poisson(64 m)/64).
This models the average of 64 independent counting acquisitions at a
fixed setting. Here 64 is an effective integration factor, with shot
standard deviation sqrt(m)/8. The noiseless detector expectation and
the 32-bit encoded value need not agree pixel for pixel. A normalized
mean squared residual below 1.25 stops the search. The predicted
variance is m/64 plus 1/12 for rounding. No residual enters grading.

Thus 6,889 pixels jointly constrain 2,304 unknown powers. Using only
the mean aperture would collapse each bundle of 16 columns into one.
The calibrated matrix has full column rank for every installation.
Least squares recovers the individual phase-averaged powers.

The same unknown switch array is used for all twelve installations.
For two repeats, split the complex contributions into U and V according
to whether the driver signs agree or differ. Their power contrast is
4 Re(U conj(V)). A partition with weak modal coupling on either side
tends to have low contrast. The solver scores all 2,048 partitions up
to reversal using the normalized squared driver couplings across 1,728
modes. It combines predictions along paths of length two and refines
the consensus. This is a statistical initializer. A whole row reversal
has no observable effect. The residual choice of one sign per driver
is resolved using the recorded waveforms.

Twelve complex responses in one mode have 23 real degrees of freedom
after removing a common phase. Even with known switches, 16 real powers
cannot identify a general response. The missing constraints come from
using the same two recorded waveforms at each driver in every mode of
the trial, with the same ticks. The scorer asks only for those discrete
commands.

A regularized projection onto the measured radii uses squared driver
couplings to set the prior scale. Its output provides noisy initial
complex amplitudes. For each driver, the solver ranks 496 record pairs
at 31 relative delays over all modes and expands the best candidates to
valid absolute times. A channel pair's real inner product is invariant
to a common rotation and conjugation. A block search fits these inner
products, estimates the remaining column signs by agreement across
installations and refines proposals against all measured powers.

Absolute time is observable because a common one-tick delay multiplies
power by exp(0.012) with fixed gain. The solver tests cyclic offsets as
initializations only. It evaluates every candidate with the actual
nonperiodic response. If one-at-a-time changes stall, it re-estimates
the common offset and exhaustively refits both attacks at a site
conditional on all other sites. The final residual uses the integrated
detector image with the estimated gates. Ground truth never enters the search.
