How much water was added between two observations of each of twelve
pours into the same type of transparent bottle? The first observation
is visual and the second is acoustic. The elapsed intervals vary and
are unknown. Water is at room temperature.

Report nominal milliliters. The bottle is registered vertically at
10 pixels per centimeter. Use a circular bore of diameter 6.5 cm
throughout the measured range. The reference is the change in the
bulk water level at the centers of the two observations, measured
optically from the original recordings. Surface ripples, bubbles and
the ribs of the bottle are included in the measurement uncertainty.

- `/workspace/optics.avi` contains 32 consecutive silent clips of
  43 frames each. Each clip is centered on frame 21, counting from zero.
- The first 20 clips are calibration observations from separate pours.
  Their sounds, in the same order, are consecutive 1.44 s mono excerpts
  in `/workspace/reference.wav`. Each sound is centered on its visual
  observation. Multiple observations may come from one calibration pour.
- The remaining 12 clips are the first observations of q00 through q11,
  in order. Their second observations are recorded together in
  `/workspace/array.wav`. Both WAV files are sampled at 48 kHz.

A digital linear array records twelve simultaneous plane waves
at 48 kHz. Positions, in units of one millisecond of sound travel, are
0, 1, 3, 4, 6, 8, 9, 10, 13, 15, 16, 18, 19, 20, 22, 23, 24, 26,
27, 30, 32, 33, 35, 36, 37, 39, 41, 42.

Channel order is unknown. At mark m, the signal is the equal-weight
sum of twelve recordings, each delayed by (m - 21) d + b samples.
Positive delay shifts a recording later. Shifts use extended audio
without wraparound. The original mono excerpts were equalized in two
frequency bands before mixing. The twelve distinct integer values of d
lie between -48 and +48 inclusive and sum to -9. Each receiver has its
own integer clock offset b between -1200 and +1200 samples inclusive.

Each receiver samples its sum with a constant clock rate error. Sample
n (zero-based) reads position 34560 + (n - 34560) (1 + r / 34560)
in the sum, with fifth-order spline interpolation and half-sample
reflection. Each r belongs to {-9, -6, -3, 0, 3, 6, 9}. Each
channel has an unknown constant nonzero gain of either sign. The
receiver at mark 0 has b = r = 0 and positive gain. Source midpoints
refer to sample 34560 at mark 21 on the reference clock.

Assign sources to q00 through q11 in strictly increasing order of d.

Write `/workspace/answer.json` as a regular UTF-8 file of at most
65,536 bytes containing one JSON object. Use exactly the keys q00
through q11, once each, with finite JSON numbers from 0 to 1000
inclusive as values in mL. An entry looks like `"q00": <number>`.
All twelve absolute errors must be at most 18 mL each, inclusive,
for reward 1. Otherwise the reward is 0.
