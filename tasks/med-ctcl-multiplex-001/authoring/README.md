# Multiplex geometry

Eight different subjects with original registered channels, five CTCL and three controls. This is a measurement task, not a histopathologic diagnosis. Reference and tile channels have no duplicated marker. To simulate reorienting and magnifying a smaller field, sample CD3 and CD8 by bilinear interpolation on a circular aperture with a known continuous similarity transform. Use the recorded transform to evaluate near-keratin signal on the acquired CK14 channel. No cell-level ground truth is claimed. The 3-degree and 3-percent allowances correspond to about 10 and 6 pixels at the edge. Tissue-level spatial gradients and fine shared lymphocyte locations can constrain angle, centre and scale jointly. This development set reuses the same patients as the first pilot, without removing cases. In the second pilot many solvers aligned CD3 with CD45 at a displaced maximum on one field. The third pilot provides CD4 instead of the nuclear channel for every field. All original crops, transforms, percentages, tolerances and ground truth are unchanged. A raw-image check against the original CD3 field across three spatial scales found a CD4 correlation peak within one pixel of the acquisition origin in all eight cases. This establishes an independent geometric cue, without establishing cell-level co-localization.

## Source checks

Use Python 3.12, Pillow, NumPy and SciPy. Use the extracted sample directories from the archive. Install tifffile. The same random seed independently regenerates all geometry before any measurement.

```sh
python authoring/replay.py /path/to/data
```
