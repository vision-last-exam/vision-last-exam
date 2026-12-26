# Reproducing the registration

The only solver input beyond the instructions is a lossless PNG. The measurements are from [Oliveri et al., Zenodo 8143464](https://doi.org/10.5281/zenodo.8143464), a University of Bologna experimental painting reconstruction. The four line selections and the loss of registration were constructed for this exercise. They do not describe a historical sampling program. The task concerns signal order, without claims about pigment identity, concentration or layer order.

## Reading one panel

In the T1 Fe panel, follow the four sites in order from the left. For each trace take twice the sum of the central three heights minus the sum of the remaining six. This gives 635, 503, 478 and 562. The corresponding cells must therefore increase in brightness in site order 3, 2, 4, 1. Within T1, Cu requires 1, 2, 4, 3 and Pb requires 1, 2, 3, 4. The three lists must hold on the same four coordinates after registration. No wavelength or vertical calibration is needed beyond the grouping given in the prompt.

## Independent checks

Run these scripts from the task directory with the Dockerfile dependencies.

```sh
python3 authoring/check.py
python3 authoring/replay.py
```

The oracle detects orange markers and estimates the connection of each pair of neighboring columns by minimizing the distances from interpolated segments to visible ink. The independent check instead draws all 24 possible matchings per strip and compares raster pixels away from the endpoints. All 108 strips have a unique exact match with the rendering settings used here. Every competing match differs by at least 145 pixels. In 29 strips the vertical order of the traces changes. The check uses a separate coordinate-based implementation of the map transformations and line enumeration.

The eight reference-grid directions yield 1,736 ordered segments. For each of the 384 assignments and orientations, four independent path counts are multiplied. This counts intersections and repeated directions without adding any unstated restrictions. Summing over the registrations gives exactly one solution.

| Data used | Complete fits for the listed scans |
|---|---:|
| T1, T2, T3, T4 separately | 208, 41, 22, 76 |
| Omit T1, T2, T3, T4 respectively | 3, 2, 3, 2 |
| Only Fe and Cu | 107,784 |
| Only Fe and Pb | 7,152 |
| Only Cu and Pb | 82,528 |
| All four scans, all three elements | 1 |

The smallest gap between twice-net values in any one plot is 25. For fixed trace identities, moving each measured data marker vertically by at most one pixel can change a twice-net value by at most 12 and a difference by at most 24. The offset from the zero point cancels. Separately, all selected map comparisons differ by at least five gray levels. Even allowing any competing order that might become possible after changing each cell by one gray level still leaves just one solution. The experiment assumes the original raster geometry and intact connectivity.

## Shortcut checks and limits

The tallest bin, the central integral without background subtraction and total area across all bins each yield no full match under the same search with stable tie breaking. Sorting markers by height instead of following the traces gives 20 candidate fits. A fixed text-only guess fails. The exact search is small after the visual measurements have been recovered. A separate coding agent solved the full task with the supplied files in about 90 seconds by rendering alternative connections and searching the registrations. This successful tool-assisted trial should be considered when assessing difficulty. The task was selected for a unique, robust fit and ambiguity when any one scan is omitted.

## Source reconstruction

Download vermeer.HDF5 from the linked deposit for this optional step. With Python 3.11, h5py, NumPy, SciPy and Pillow, run

```sh
python3 authoring/build.py /path/to/vermeer.HDF5 /path/to/font.ttf /tmp/plate.png
```

The source hash is verified first. The field is XRF/Spectra[24:41, 0:17, :]. For each energy, a 45-channel window is centered on the closest channel in XRF/EnergyVector. The map uses the central 15-channel integral corrected by the flanking bands, then an independent empirical rank stretch. The plot bins pool five adjacent channels. The gains keep markers distinct and preserve the raw signal order on the selected lines. The published PNG was rendered with Pillow 10.2 and Arial Bold. Alternate sans-serif fonts can change text pixels. No font is redistributed.

## Blind development trials

Both clients received the full instruction, a newline, their respective delivery note and the same original PNG. The clients ran in separate empty directories, with high effort requested and no code, file, search or reference tools. Each returned a legal answer. DeepSeek V4.1 Flash assigned one element correctly and Claude Opus 5.6 assigned all three. Neither recovered any alignment or complete transect. These are single direct image trials. They do not estimate performance with tools. Image preprocessing is client-dependent.

An earlier Opus run produced only a reasoning event before the client wrapper stopped automatic recovery. It is excluded. The completed retry included a textual request to fit reasoning and output into 3,000 tokens. No such budget was requested of DeepSeek. The exact notes and final answers are in trials.json. The separate tool-assisted success above used the same plate before two minor wording edits to remove an orientation hint and a leftover reference to bars.
