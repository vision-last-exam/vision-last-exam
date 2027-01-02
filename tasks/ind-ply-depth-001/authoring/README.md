# Reading the cover thickness from a wave

## Reading the drawing

The [fabrication drawing](Specimen2_251x251.png) shows all four inserts on the same panel. The actuator appears on the right in the left section and at the top in the bottom section. Measure from the opposite face in both. The vertical pair occupies the outer two depth ranks. The horizontal pair sits between them.

| Site | Site in the drawing | Array rotation | Depth rank from the exposed face |
|---|---|---:|---:|
| A | North | 270° CCW | 4 |
| B | West | 180° | 2 |
| C | South | 90° CCW | 1 |
| D | East | 0° | 3 |

On the 783 × 774 drawing the south and north marks lie at columns 79–80 and 100–101, measured from the face around column 73. The west and east marks lie at rows 759–760 and 753–754, measured from the face around row 773. Only their order is used. These are drawing coordinates, with the origin in the upper left.

Keep the first MATLAB matrix row at the top, as in the deposit's RMS view. The other panel, specimen 1, provides a useful orientation check. In `497x497p_5HC_200kHz_Specimen1.mat`, the four RMS patches going clockwise from the top show a circle, square, wide rectangle and ellipse, in the order on `Specimen1_497x497.png`. The code reads the HDF5 axes as time, column and row before transposing the last two.

## Why the two middle sites separate

Inspect the disk in columns 19–28 of each frame, particularly during frames 128–255 when the incoming front passes through. All four sites respond strongly. The missing bond lets the cover move relative to the rest of the panel. A thinner cover supports shorter flexural waves at fixed frequency. In the thin-plate limit, bending stiffness varies as thickness cubed and mass per unit area varies linearly, so squared wavenumber varies approximately inversely with thickness.

For each Fourier component, fit minus the spatial Laplacian to the complex surface velocity. The real inner product divided by field energy gives a local squared-wavenumber estimate. Pool the well sampled lower band (15–100 kHz). Use a second estimate 9–14 pixels from the same center as a local reference for the incident field. The ratio cancels the common sampling scale and reduces sensitivity to the propagation direction in the weave.

| Site | Disk / reference |
|---|---:|
| C | 1.356 |
| B | 1.309 |
| D | 1.278 |
| A | 1.164 |

B and D differ by 0.030. Both temporal halves keep B above D when tapered separately. The nine combinations of radii 4, 5, 6 pixels and reference annuli 8–13, 9–14, 10–15 pixels recover the same order. Each 10 kHz interval from 10 to 110 kHz also agrees. At shorter wavelengths the finite-difference curvature loses sensitivity and several modes can contribute. Pooling the entire drive band swaps B and D.

### Independent measurements

The same panel was also scanned with five-cycle tone bursts. For an independent check, apply the same disk and annulus estimator within half to one and a half times each nominal frequency. At 100 kHz it recovers C, B, D, A with ratios 1.341, 1.289, 1.262 and 1.150. At 50 kHz the two intermediate depths swap. The broadband scan supports a consistency check across frequencies and across time that a single tone lacks. Neither tone-burst acquisition is included in the solver inputs.

### Simpler controls

Rank the four sites by velocity magnitude, first difference in time, or either component of the spatial gradient. For each field use peak, mean, median, RMS and 95th percentile over radii 3, 5, 10 and 50 pixels. None of the 80 descending orders matches the drawing. Two match if reversed. The full disk's velocity RMS puts D first. File sizes increase in alphabetic order.

[shortcuts.py](shortcuts.py) also compares integrated contrast, gradient energy and squared Laplacian over five disk radii. It evaluates each directly and relative to three surrounding annuli. The gradient and curvature tests also divide by the local velocity power. Among the time-integrated image statistics in this second control, only the normalized curvature ratio sorted in ascending order succeeds in any region. It gives the correct order for seven of fifteen regions, including all three at radius 3. At the physical insert radius of 5 pixels, two of three annuli swap the middle pair. [shortcuts.json](shortcuts.json) records descending orders, with radius increasing first and annulus changing within each radius.

### Does the shortcut transfer?

We used the same ascending curvature rule on the two tone bursts, keeping the five radii and three annuli fixed. The table counts exact orders in each direction. The last column is the order from the original phase-sensitive estimate with the 15–100 kHz band held fixed across all three recordings.

| Excitation | Sharpness, ascending | Sharpness, descending | Fixed band |
| --- | ---: | ---: | --- |
| Chirp, released | 7/15 | 0/15 | C B D A |
| 50 kHz | 0/15 | 0/15 | C D B A |
| 100 kHz | 0/15 | 8/15 | C B D A |

The winning direction reverses between the chirp and the 100 kHz acquisition. At the nominal radius with the 9–14 reference, the ascending rule gives the correct chirp order and its exact reverse on the 100 kHz recording. The 50 kHz observation alone leaves the two middle ranks fragile even with the wave model. [All windows](transfer.json) include the four measured ratios for direct inspection.

### Does the ranking depend on the part of the wave that is measured?

Compare the two operators on identical disks and reference annuli. Sharpness sums squared Laplacian magnitude. The wave estimate instead compares the complex Laplacian with the velocity at the same frequency, retaining their relative sign. Each divides by local velocity power. [bands.py](bands.py) uses Parseval weighting so the whole-record sharpness calculation reproduces [shortcuts.py](shortcuts.py).

| Time interval | Full spectrum, sharpness ascending | Full spectrum, sharpness descending | 15–100 kHz, sharpness descending | 15–100 kHz, signed wave fit descending |
|---|---:|---:|---:|---:|
| All frames | 7/15 | 0/15 | 8/15 | 9/15 |
| First 200 µs | 5/15 | 0/15 | 9/15 | 9/15 |
| Tapered first half | 8/15 | 0/15 | 8/15 | 9/15 |
| Tapered second half | 0/15 | 8/15 | 11/15 | 9/15 |

On the full spectrum the successful sharpness direction reverses between halves. Within the lower band, ordinary descending sharpness is competitive. The 15 settings here cover radii 3–7 and three annuli, extending beyond the nine near the measured radius above. [Orders for every setting](bands.json)

## Evaluation

Two independent image runs both returned A, D, C, B. Each placed no site at its correct rank and recovered one of the six pairwise comparisons. The repeat used identical sheets, instructions and scoring. The prompt-only answer D, B, A, C also failed. There are no auxiliary files. The file checksums, predictions, command counts and network settings are recorded in [runs.json](runs.json). Before the agent began solving, the Windows MXC sandbox reported network isolation and rejected an outbound socket with WSAEACCES (10013). Local Python and image analysis remained available.

## Reproduction

Download the two drawings and the experimental MAT files from [Radzieński and Zhu](https://doi.org/10.5281/zenodo.15640329). The input is the complete chirp scan at all four sites on specimen 2. No numerical simulation enters the task.

Run these commands from this directory. Rebuilding the sheets also needs h5py.

```sh
python rebuild.py /path/to/zenodo /tmp/ply
python diagnose.py /tmp/ply
python shortcuts.py
python bands.py
python transfer.py /tmp/ply
VLE_WORKSPACE_DIR=/tmp/ply python ../solution/compute.py
VLE_WORKSPACE_DIR=/tmp/ply VLE_LOG_DIR=/tmp/check python ../tests/evaluate.py
```

The deposited [controls](controls.json) include the other excitations. With no argument, `diagnose.py` uses just the four supplied sheets. See the [study](https://doi.org/10.1016/j.ymssp.2025.112696) for the experimental context.

## Replay the archived grades

From the task directory, run `python authoring/regrade.py` with Python 3.11. It verifies the question, each run's input set and all three answer files against [runs.json](runs.json), then invokes the shipped grader and compares every metric.
