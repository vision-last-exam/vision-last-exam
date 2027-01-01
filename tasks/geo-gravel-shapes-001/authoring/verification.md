# Verification · v0.7.0

Removed both instance-ID exclusions and ranked all 67 eligible outlines with one rule. B/9 ranks 5th and enters as cast 13, A/101 leaves the selected set and D/645 ranks 28th. Rebuilding with the fixed seed changes cast assignments. All 18 must now meet every condition. The numeric bounds remain 11 pixels and 22° inclusive.

## Ground truth

[ImageGrains 2.0](https://zenodo.org/records/17866827) APF_2 photographs and instance masks, D. Mair et al., CC BY 4.0. Locations are rounded visible-mask centroids. Reflection flags and angles are recorded forward transformations of the corresponding original silhouettes.

An independent contour search used 71 candidates, including disconnected labels. All 18 photo IDs, centers and mirror flags matched. Angle deviations were below 1° and an independent rasterization reproduced all cast pixels. Boundary tests eroded or dilated the masks by one or two pixels and applied opposite two-pixel changes across eight directions. They measure sensitivity to annotation placement, without modeling all possible occlusions.

The [rank file](rank.json) includes the full candidate list. [Search and uniform perturbation results](source139.json) and [asymmetric perturbations](stress.json) use cast indices starting at 1. The last two fields of each perturbation are center error in pixels and angular error in degrees. Run the source and perturbation checks described in [README.md](README.md) with the original data.

The checks establish fidelity to the source records. They do not constitute a second expert reading or an independent human solvability study. Model errors did not change this frozen version.

## Grading

Harbor 0.31.0 returned 1 for the reference solution and 0 for the empty agent. 24 verifier cases and 90 single-field mutations were checked. All mutations were rejected. Invalid inputs return zero without a failing process exit. See [case outcomes](cases.json). The shuffled cast order, independent rotation, reflection and scale normalization remove the direct scale cue. Uniform independent guesses of the 18 reflection flags alone have probability 2⁻¹⁸ of a perfect match.

## Reproduction

From the task root run `python3 -B authoring/replay.py` to reproduce the three current rewards, including negative input controls. Run the mask audit separately as above.

[Current xhigh evidence](astra-xhigh/README.md) · [Archived v0.6.0 High and xhigh evidence](previous-v0.6.0/README.md)
