# Footstep reconstruction audit

## Positioning

D07 Competitive Sports, III. Super-Decoding. This is a gait mechanics task.
A stationary heel is largely out of view from its own shank. Turning the
other shank changes both the visible floor motion and the opposite shoe's
trajectory. Each new heel position depends on every preceding shoe heading.

- [#569, wrist odometry](https://github.com/vision-last-exam/vision-last-exam/pull/569)
  uses a fixed view of two robots and their link kinematics to recover 3D
  wrist paths and running distances. Here both cameras move on the subject,
  each sensor packet has a new coordinate frame, and the output is one
  alternating ground track through several turns.
- [#830, lift wiring](https://github.com/vision-last-exam/vision-last-exam/pull/830)
  assigns simultaneous sensor channels to body sites across repeated lifts.
  Here the sensor sites are known. Temporal registration determines which
  relative translation and rotation advance the walking pose.
- [Rover slip](../../trans-rover-slip-001/instruction.md) associates wheel
  clips with independent instrument readings. Here exchanging two packets
  can rotate the entire intervening trajectory. The grader evaluates the
  resulting metric trajectory. A near-equivalent association can pass.

## Solvability reason

The order of the motion records determines both the heel trajectory and
the times at which the shank motion must agree with the video. Visible
floor seams, furniture and wall edges shift as each shank rotates. The
two shanks have separate camera mounts. Calibrate each mount using the
first twelve footfalls, then evaluate an unused record at the time implied
by its frame gap and the cumulative gaps of the current prefix.

The visual solver recovers 46 of 48 packet identities. It exchanges
footfalls 22 and 44. It still recovers the path with 43.601 mm RMS and
84.487 mm maximum error. The requested quantity is the path. Packet
identity is a diagnostic only.

## Source and ground truth

[WMCG v2](https://doi.org/10.25452/figshare.plus.29328746.v2), CC BY 4.0,
Participant 01, overground obstacle walk. See [NOTICE](../NOTICE) for credits
and license and the [dataset paper](https://doi.org/10.1038/s41597-026-07657-7)
for acquisition and processing. The paper describes a 100 Hz Vicon rig and
manual video synchronization using heel strikes. The released marker data
are processed trajectories in the OpenSim frame, with Y vertical. The source
does not guarantee sub-frame synchronization.

The protocol uses one unbroken sequence of 60 moving footfalls after the
initial standing intervals. No events were removed on the basis of
reconstruction error. We take maximal heel plateaus below 100 mm height and
120 mm/s smoothed speed, lasting at least 120 ms. Gaussian smoothing of the
3D position with a 20 ms standard deviation precedes differentiation. For
each plateau we take the median heel position and median heel-to-toe vector,
then project to X,Z. The scoring reference comes directly from these
absolute heel measurements, translated and rotated once by the final
calibration shoe pose. The video and solver never enter the reference
calculation.

The calibration heel-to-toe spans range from 269.18 to 272.66 mm with a
271.12 mm median. Rounding this scale to 270 mm defines a one-shoe maximum
and half-shoe RMS tolerance. A local imperfection can pass while substantial
course drift fails. The marker records also supply metric displacement, so
the solver need not estimate absolute scale from uncalibrated video.

Each pair of soles has its own local floor frame, centred halfway between
the two heels with its first axis along the step. The two shanks have
independent local frames fixed at the central sample of each record.
The public measurements are directions from the medial to the lateral
ankle and from the ankle midpoint to the knee midpoint. No absolute
marker positions, exact limb lengths or shared lab headings are retained.
Dropping four 100 Hz samples at either end leaves only the stance interior.
The frame gap is a difference of rounded midpoints on the 30 fps grid.

The silent video contains source frames 44 through 1268 inclusive, with
no cuts. Each camera is resized to 512 × 288 and placed beside the other.
The first and final nominal footfalls occur at frames 15 and 1209 of
the result. The permutation is fixed in `permutation.json` to allow
reproduction. Only the video and public records reach the solver.

## Rebuild

Download [Participant 01.zip](https://ndownloader.figshare.com/files/62048386)
from the versioned release. The archive MD5 reported by Figshare is
`d915a1ff3c21778e297a707479006339`. Extract only these three files from
`Participant 01/Participant 01/Overground/`. From the task directory, point
`base` at that extracted Overground directory and run the following with
NumPy, SciPy, OpenCV and FFmpeg with libx264 available.

```sh
python3 authoring/build.py \
  "$base/Markers/P01_overground_obstacles.trc" \
  "$base/Video/P01_overground_obstacles_left.mp4" \
  "$base/Video/P01_overground_obstacles_right.mp4" \
  "$out"
```

Set `out` to a fresh output directory. The build used the original marker
file and the needed prefixes of the camera streams with their original MP4
sample tables. A repeat build with NumPy 2.2.6, SciPy 1.15.3, OpenCV
4.12.0 and FFmpeg 7.0.2 reproduced both assets and the reference byte for
byte. Codec versions can affect the encoded bytes.

| File | SHA-256 |
| --- | --- |
| Source TRC | `af3a923b45cb006726f1505dcbfce7fdce1559eb6ad8f13bb75468cef1ad7d28` |
| records.json | `388373b67a74dbba764404ea6bcc3e271da40b314ddcedae68077e3faf4d5b4f` |
| walk.mp4 | `33e0cc8d89e2b4a8b2ddb9decca2acd631b1ccafda3a3520cc89743957f6495a` |
| gt.json | `5e1b85e80bbf24b3c4772168ca5112448307875cdddb8f75656029be58be8b23` |

## Reference and controls

Run `python3 -B authoring/audit.py` from the task directory. The solver
tracks corners in both directions and fits a robust affine field for each
camera at every video transition. For each leg, orthonormalize its two
anatomical directions into a triad. The rotation between consecutive triads
cancels the unknown local frame. Convert these rotations to angular rates.
Interpolate video features at the 100 Hz sample times and fit the linear
relation between visual motion and rates on calibration data alone.

The search sums the cosine distances between the predicted and measured
three-axis rate histories on both legs. Each path alternates feet and
uses each record once. Prefixes with the same set of used packets imply
the same elapsed time and remaining choices, so retain only the lowest
cost for each such set. Keep up to 2,048 sets at each step. Finally
express each step in the preceding shoe basis and compose its planar
translation and turn. The search is approximate. The best two costs in
the last expansion were 7.664 and 7.821. These are conditional on paths
retained in earlier expansions.

| Method | Packet hits / 48 | RMS mm | Max mm | Reward |
| --- | ---: | ---: | ---: | ---: |
| Repeat origin | — | 1686.221 | 3024.206 | 0 |
| File order | 0 | 4478.627 | 8317.805 | 0 |
| Interleave by foot in file order | 1 | 4984.311 | 10255.934 | 0 |
| Median image drift alone, both cameras | 32 | 679.933 | 1245.259 | 0 |
| Left camera alone | 36 | 378.351 | 893.050 | 0 |
| Right camera alone | 31 | 1325.288 | 2786.783 | 0 |
| Both cameras, greedy | 24 | 621.708 | 1388.943 | 0 |
| Both cameras, width 512 | 44 | 142.750 | 331.299 | 0 |
| Both cameras, widths 1024, 2048 or 4096 | 46 | 43.601 | 84.487 | 1 |
| Next retained finalist at width 2048 | 38 | 619.844 | 1550.115 | 0 |
| Integrate in known sensor order | 48 | 0.010 | 0.018 | 1 |

Of 10,000 seeded alternating random orders, zero passed. The best RMS
error was 977.440 mm. Minor differences in tracked corners are possible
across OpenCV builds.

## Could the records alone establish the order?

Run `python3 -B authoring/sensor_only.py` to test continuity across gaps
without reading video. Fit one-sided endpoint models to the two shanks'
angular rates, the dot products of anatomical directions, or both.
For each signal, try three smoothing and endpoint-window combinations
and four costs for extrapolation across the elapsed time. Each cost matrix
is optimized as a single alternating path by integer programming with
subtour elimination. The reporting code opens the permutation and ground
truth only after all 36 orders are fixed.

All 36 variants failed. The best by RMS recovered 3 of 48 packet identities
and had 1745.53 mm RMS and 2724.28 mm maximum error. Together with the
visual controls these results quantify the tested shortcuts. They do not
establish that every possible sensor-only method must fail.
