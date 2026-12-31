# Calibration-only development and transfer

Run `python authoring/crossfit/evaluate.py /path/to/videos` from the
task folder. [summary.txt](summary.txt) records the output. For each of
the seven calibration recordings, set aside the entire recording, fit
on the remaining 17 or 18 pairs and predict the twelve combinations of
start and end times on the held recording. Probe audio uses the two-band
source conditioning before array mixing. The 84 nominal differences are
dependent and were used for development. They do not constitute a test
set or a population estimate.

The original approach estimated the leading motion edge along a linear
trajectory. The revised optical measurement follows an upward path in
each of five strips and measures the centroid of motion near that path.
It suppresses stationary responses from bottle ribs if two moving tracks
are available. The original spectral window spans 100 ms. The wider
variant uses 300 ms and averages nearby resonance trajectories more
broadly. The motion prior of 0.45 rows/frame and wider window were
selected using the seven calibration recordings. The nearest alternative
velocity in the table has the same hit count and a larger worst error.

We also explored a different fit on the seven calibration recordings.
It uses an inverse power of frequency and high-band log spectral flatness.
The 2.5 exponent, 4.5–7 kHz band, clipped standardization and suppression
of spikes in quiet frames were development choices. The high band may
depend on room, microphone and source conditioning. Other explored
features included spectral width, frequency slope and tube corrections.
The table compares representative variants, not a preregistered
exhaustive search. A coding assistant developing the texture model saw
the manifest, including question metadata. Calibration runs used only
IDs 19–25. No query video, test predictions or test answers were used
by that assistant to fit the model.

## Transfer to the fixed session

| Estimate | Calibration combinations within 18 mL | Queries within 18 mL | Query MAE (mL) | Query max (mL) |
| --- | ---: | ---: | ---: | ---: |
| [Original](../legacy_estimator.json) | 49/84 | 11/12 | 9.514 | 18.837 |
| [Moving centroid, wide ridge](../centroid_estimator.json) | 69/84 | 11/12 | 6.289 | 23.691 |
| [Equal average of the two](../average_estimator.json) | — | 11/12 | 7.777 | 21.264 |
| [Texture before spike suppression](../texture_estimator.json) | — | 10/12 | 10.887 | 26.177 |
| [Texture with suppression](../robust_estimator.json) | 84/84 | 11/12 | 10.904 | 25.802 |
| [Independent two-mode estimator](../independent_estimator.json) | — | 10/12 | 9.648 | 50.460 |
| [Midpoint of estimator families](../consensus_estimator.json) | — | 11/12 | 7.283 | 26.485 |
| [Pair-level stacking](../stack_estimator.json) | — | 10/12 | 8.480 | 41.631 |

The calibration table uses isolated sources. The query results include
blind array inversion. The change in room and errors in estimating a
waterline from a resonance limit transfer. Full calibration coverage
does not establish full recovery on the test session. The first five estimates
miss q10. No item-specific correction is applied.

## Additional estimates

A separate coding agent worked from the released video, calibration
audio and separated sounds, without access to the optical labels or
grades. Its [two-mode estimate](independent.py) measures a leading edge
relative to the neck of the bottle and fits two curved sound trajectories.
The second mode contributes only when both estimates of the waterline
agree within seven rows. It misses q05 and q09. Given the original and
centroid predictions, still without feedback, this agent proposed the
[midpoint](consensus.py) between their average and its own estimate.
That combination misses q09. These are blind metrology trials conditional
on successful source separation, not complete independent array solutions.

We then tried [leave-one-pair-out stacking](stack.py) as an exploratory
follow-up after seeing the earlier scores. When image and sound are
synchronous, the implied change should be zero. Hold out each of the
20 reference pairs in turn, fit the three methods to the remaining
19, and minimize mean squared implied change over the 20 held pairs
with nonnegative weights summing to one. The resulting weights, in
original, centroid and two-mode order, are approximately 0, 0.18946
and 0.81054. The same weights apply to all questions. This also misses
q05 and q09. Within-pair calibration does not capture transfer to a
different room or to a later endpoint. Reference pairs can share a
recording, so this diagnostic is distinct from the seven recording folds.
None of these runs is an independent confirmation of generalization.
