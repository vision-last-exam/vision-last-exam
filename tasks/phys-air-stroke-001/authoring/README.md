# A sweep across the palm

A listener on the midline sees the focus twice on every round trip. A listener on one side sees a single visit. Those two clocks are easy to confuse in the presence of a wake. Figure 7D and the accompanying [human hand results](https://pmc.ncbi.nlm.nih.gov/articles/PMC9977172/) describe a crossing every 8 ms and a complete cycle every 16 ms.

## Independent key

[Reardon and colleagues](https://doi.org/10.5281/zenodo.7686561) recorded an ultrasound focus travelling on a zigzag over the same hand. The file names label the drive conditions in the deposit README. A is 4 m/s from fingertip towards wrist. B is 2 m/s in the other direction. The transverse velocity is ±2.5 m/s across a 20 mm path. One cycle travels 40 mm transversely, giving 2.5 / 0.040 = 62.5 Hz. The goal is to infer the programmed scan, so propagation of a shear wave ahead of or behind the focus is a source of error.

These are two runs of the same device sharing one transverse drive. They are the two files examined in development, in acquisition conditions with opposite directions and different longitudinal speeds. Both were retained. Each contributes the first 180 ms after the reference onset, including all 298 sites and both repetitions. No other hand scans were ranked by reconstruction error.

## What the laser measures

In each source file a 125 kHz scan at each site has a reference channel and a normal velocity channel. Align each trace to the first reference sample above −0.09 V. At B site 70 (zero-based), the second repetition has a flat reference. The onset index for that one trace falls back to zero. Removing that site from B leaves the recovered values unchanged at the displayed precision.

Average the two repetitions, low-pass and decimate by 25. Project the scanner locations on the best-fit plane of the hand and round each position to the nearest mm. All 298 map to distinct pixels. The PNGs store only the measured velocities and the fixed sampling pattern. No trigger channel, pressure command, time annotations or coordinate sidecars are supplied.

## Recovering the stroke

1. Band-pass the velocity traces and divide by each site's median absolute signal. Saturate large excursions to keep a small number of dropouts from dominating the result.
2. Accumulate arrival votes in t − x/v. Each run shows a coherent sloping ridge. Fit the oblique centre line to the active locations within the travelling strip. Its slope converts column velocity to speed along the hand.
3. Keep the sign of the transverse distance of each site. Compute its activity-weighted first moment within the strip. Multiplying the two amplitude spectra favours a common repetition rate. Require the two cycles across the hand specified in the question. Slower drift includes differences in sampling density between wrist and fingers.

The public images give **−4.345 m/s, +2.131 m/s and 61.5 Hz**. The next joint peak at 109 Hz is 75.3% of the strongest. At 125 Hz the joint response is just 17.9%. At the two candidate frequencies the signed signal favours 62.5 over 125 by factors of 1.82 in A and 2.98 in B. The strongest raw energy peaks above 12 Hz are 17 and 14 Hz. A global FFT of unsigned activity misses the crossing distinction.

### Simple time and frequency estimates

[shortcuts.py](shortcuts.py) uses the first crossing of a fraction of each site’s maximum to fit arrival time against distance. It estimates the common frequency from the product of the two pooled activity spectra. The [36 settings](shortcuts.json) cover amplitude or power, three smoothing widths, three threshold fractions and two low-frequency cutoffs. None recovers both speeds, and neither the peak nor half its frequency meets the common frequency tolerance.

## Resolution and repeatability

The two reference speeds cover the 215 mm projected length in about 54 and 108 ms. The sampling pitch along the irregular mesh is about 7.4 mm on average to the nearest neighbour. A shift of one site at each end of an effective 160 mm track and a 1 ms shift at its endpoints give a speed uncertainty on the order of 0.4–0.5 m/s for the fast pass. One time step is 0.2 ms. The frequency allowance covers half a Fourier bin over an 80 ms useful interval on the slower sweep (6.25 Hz). Zero padding only interpolates the peaks.

The six single-parameter changes in [controls.json](controls.json) vary frequency band, strip width or station weighting. All meet both tolerances, with 60.0–62.5 Hz recovered. With B site 70 removed, the two single-repetition estimates are (−4.292, 2.134, 60.5) and (−4.415, 2.133, 40.5). The second repetition on its own loses the common frequency. The supplied maps average both, as in the full reconstruction.

## Cross-check on four other scans

The device made a second pair of passes over the same hand at the task speeds with the directions reversed. A slower pair at 1 m/s in both directions completes the set of speed conditions with at least two full cycles over the hand. All three pairs use the first 180 ms from the reference pulse and the same sampling, normalization and motion fit. Every pass uses the same 62.5 Hz command.

| Pair | Programmed m/s | Estimated m/s | Lateral moment | Symmetric window |
| --- | --- | --- | ---: | ---: |
| Released | −4, +2 | −4.345, +2.131 | 61.5 Hz | 63.0 Hz |
| Directions reversed | +4, −2 | +4.156, −2.147 | 49.0 Hz | 68.5 Hz |
| Slow | +1, −1 | +1.040, −1.086 | 10.0 Hz | 66.0 Hz |

The original lateral moment locates the frequency on the released pair but loses it in the other two. After observing the reversal result we checked a different physical signature. Half a cycle later the focus visits the opposite side of the moving strip. A window symmetric about that strip responds similarly to both visits. Sum the signed, clipped velocities inside a Gaussian window travelling down the fitted axis, using the same 14 mm scale as the strip. Evaluate the joint spectrum at twice each candidate rate. On the released images that peak is 126 Hz, consistent with the two crossings per cycle.

We fixed this check before evaluating the slow pair. Its 66.0 Hz estimate is 3.5 Hz above the controller setting. The first repetition at site 36 in the slow proximal scan has no trigger crossing and uses the same sample-zero fallback. The [full results](transfer.json) retain all three pairs. The reference solver continues to use the signed lateral moment on the released pair.

### What repeats when the beam changes sides?

The lateral moment uses the side of the strip. The symmetric window gives similar weight to both sides, so its response can recur twice during one return trip. On the released maps these measurements give 61.5 and 63.0 Hz respectively after accounting for that factor of two. Both are within 1 Hz of the programmed rate.

We kept the symmetric readout fixed and separated the repeated traces of the six source files. Each row below uses the first repeats together, then the second repeats together. The repeats share the same hand and drive settings.

| Direction pair | Repeat 1, Hz | Repeat 2, Hz | Averaged traces, Hz |
|---|---:|---:|---:|
| Released | 63.0 | 62.5 | 63.0 |
| Reversed | 68.5 | 62.5 | 68.5 |
| Slow | 66.5 | 62.5 | 66.0 |

All six separate estimates also recover both signed speeds within 0.5 m/s. On the second repeat of the released pair, the original lateral peak falls to 40.5 Hz while the symmetric window gives 62.5 Hz. [Both readouts and speeds](periods.json)

## Reproduction

Run from the task directory with Python, NumPy, SciPy and Pillow. Source reconstruction also uses h5py.

~~~sh
python authoring/rebuild.py SOURCE_DIR output
python authoring/repeats.py SOURCE_DIR
python authoring/diagnose.py
python authoring/shortcuts.py
VLE_WORKSPACE_DIR=output python solution/compute.py
VLE_WORKSPACE_DIR=output VLE_LOG_DIR=report python tests/evaluate.py
~~~

For the transfer check, add the 04 Distal, 02 Proximal, 01 Distal and 01 Proximal MAT files from the same deposit to SOURCE_DIR. The script checks each source against its original MD5 hash. The first command writes aligned samples to a temporary directory and the second estimates the motion.

~~~sh
python authoring/transfer.py SOURCE_DIR /tmp/palm-records
python authoring/transfer.py /tmp/palm-records
python authoring/periods.py
python authoring/periods.py SOURCE_DIR /tmp/palm-repeats
python authoring/periods.py /tmp/palm-repeats
~~~

The rebuild verifies the two deposit checksums. With no arguments, periods.py compares both readings on the ten published sheets. Its two-argument form extracts individual repeats and its one-argument form analyzes those traces.

## Blind evaluation

The two independent visual runs reported (−4.15, 2.06, 125) and (−4.2, 2.1, 125) on identical inputs. Each recovered both speeds and doubled the cycle frequency. The alternating direction of consecutive passes through the midline separates the cycle from its second harmonic. The independent prompt-only attempt reported (1.5, −1.5, 100), missing all three. All three earned zero. With no auxiliary files the nonvisual agent sees the same information as the prompt-only agent.

Each GPT-6.3 Astra High attempt used a fresh context with local code execution, disabled web search and a Windows MXC workspace sandbox with outbound networking disabled. The agent verified the sandbox flag and WSAEACCES (10013) on an outbound connection probe before reading the task. [runs.json](runs.json) records these checks, hashes, timing and grade for each attempt.

## Replay the archived grades

From the task directory, run `python authoring/regrade.py` with Python 3.11. It verifies the question, each run's input set and all three answer files against [runs.json](runs.json), then invokes the shipped grader and compares every metric.
