# Provenance and checks

**Source.** `nickel_ebsd_large/patterns_v2.h5` from pyxem/kikuchipy-data (Zenodo 3265037, CC BY 4.0): 55 x 75 raw EBSD patterns, 60 x 60 px, step 1.5 um, with refined orientations and pattern centres. `source_map.json` gives the scan point of every image. Pixel values are unchanged.

**Selection.** Neighbouring points within 3 deg were merged into grains. Boundary points were kept when the pattern is well described by a sum of the two neighbours' mean interior patterns, with at least a third of the weight on the weaker grain. The mixed images were picked for different angles, with three twin boundaries (60 deg). The 20 clean images come from other orientations than the grains in the mixed images.

**Ground truth.** The disorientation of the two neighbouring grains, from the orientations shipped with the data set, taken at least two scan points inside each grain. It does not use the mixed pattern itself.

**Independent check.** `solve_from_images.py` uses only the PNG files. It indexes the clean patterns with a kinematical band model, fits the pattern centre, merges the clean patterns into one master pattern through the cubic symmetry, and fits each mixed image as a sum of two projections.
It finds the pattern centre at (0.425, 0.216, 0.500) in units of the screen width, close to the data set's own mean of (0.423, 0.214, 0.502), and all 16 angles within 1.0 deg of the reference. One of the 20 clean patterns is indexed wrongly in the first step; it does not fit the master pattern and is left out automatically.

**Why 2.0 deg.** The largest error in the two image-only solutions so far is 1.0 deg. The pattern centre moves by up to 1.6% of the screen width over the scan, which changes the angles by a few tenths of a degree.

**Trial over the scan.** With the known pattern centre and the same method, 127 of 134 boundary points reproduced both grain orientations to within 1.5 deg. Points that did not were not used.

## Blind run

Claude Opus 5.6, run as a Claude Code subagent with default effort, on 2026-12-28. It got only `instruction.md` and the images, with local Python (numpy, scipy, scikit-image, OpenCV). Web use was forbidden by instruction. The run was not in an airgapped container.

Result: **solved, reward 1**, in about 6 minutes and 12 tool calls. Largest error 0.93 deg. It used the same chain as the reference solution. It reported that the images resembled a public nickel EBSD data set and that it took its first guess of the pattern centre from memory, then fitted it from the images.
