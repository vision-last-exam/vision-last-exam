# Recovering cropped, staggered telemetry

This is one controlled data-loss experiment on a real JunoCam pass. The crop offsets and gaps were introduced during packaging, not observed hardware faults. No detector samples are synthesized. The archived EDR includes the instrument's own lossy compression. Each PNG re-encodes the retained bytes losslessly. See NOTICE for the public archive and instrument kernel.

## Source and recovery

The PDS label gives 16,128 rows, 1,648 samples per row, 8-bit samples and a blue, green, red filter sequence. Exposure zero of the task is exposure 9 in the zero-based PDS array. The three views of scene slot t are taken from source exposures 11+t, 10+t and 9+t. A nominal window starts at zero-based column 302. The builder uses a constrained pseudorandom erasure schedule (seed 178152), a separate window draw (seed 324287), and packet relabelling (default seed 46842057). Three surviving window tags fix otherwise arbitrary sensor origins, without identifying colour or slot. The original order, draw and export ledger define the answer independently of the image solver.

Each 128-row strip comes from a different part of the same moving cloud scene. Averaging raw responses does not separate the acquisition times. Match high-frequency structure at equal detector rows across horizontal offsets first. Cluster the resulting correlations and label the groups by the documented mean response. Combining offset estimates through other members of a group corrects isolated wrong displacement peaks. The single known offset in each group fixes its absolute origin.

Subtract detector-fixed patterns in those coordinates before looking for the moving signal. The centre shift for a cross-filter step in one slot is about 120−155 rows. Comparing to the previous slot changes this by about 120 rows. Use these two windows separately. One non-bipartite matching pairs packets within slots, and a directed path over those pairs restores the full order. The path problem includes a dummy endpoint and the stated gap restriction. Cuts exclude isolated cycles. Excluding the winning solution measures the margin to the next admissible path.

## Controls and rebuilding

Use the detached source IMG from NOTICE. The source digest is checked. From the task directory with Python 3.12, NumPy, Pillow, SciPy and OpenCV

```sh
python authoring/build.py /path/to/JNCE_2016346_03C00111_V01.IMG /tmp/rebuilt
python authoring/check.py
```

The control permutes packet identifiers and carries the three public anchors with them. All 40 PNGs have identical lengths. The direct and horizontally aligned raw controls each match 3/20 pairs even with correct group labels. Six ordered blue displacement comparisons are wrong before consensus. After correction the pairing is 20/20 with a 0.0932 separation in summed correlations. The best single-path score is separated by 0.0307 with the default correlation floor, and fresh IDs give 20/20 slots and 40/40 origins at all three tested floors (0.05, 0.075 and 0.10). A uniform guess of just the order of the correct pairs succeeds with probability 1/20! before either colour labels or window origins.

The design explores a limited field of view. During development multiple widths were tried on this same pass, including weaker narrow crops. No individual strips were dropped on the basis of error. These margins check this packaged case, not a held-out generalization rate. The ground truth comes from the export, not the solver. The most important review question is whether scene reconstruction and dual coordinate frames require enough understanding beyond routine registration.

## Distinguishing correct pairs from a correct order

The High-effort Luna run recovered the offsets, filters and all 20 within-slot pairs. It output three intact blocks in the order 10–19, 3–9, 0–2, expressed here in zero-based true slot indices. Thus 17 of 19 directed adjacencies survived even though no absolute positions matched. Its alternate links are 19→3 and 9→0 instead of 2→3 and 9→10. At the default floor the summed overlap score of the two recorded joins is 0.15244, compared with 0.01866 for the proposed joins. The recorded joins also score higher at 0.05 and 0.10. This post-hoc diagnostic in authoring/check.py uses the stored slot labels only after the unconstrained image-only reconstruction. The observation is a global ordering failure with near-perfect local continuity, not forty independent errors.
