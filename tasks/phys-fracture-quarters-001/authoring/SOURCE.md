# Fracture contacts

Adapted from Henrik Riedel (2024), [hjhriedel/crack-high, v0.1-alpha](https://doi.org/10.5281/zenodo.10821855). The adapted video and derived labels are shared under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Input

The test sequence runs from image 023 to 128 inclusive. Only the first 64 intensity images, `data/Test/X/Camera_11_40_41_023.tiff` through `Camera_11_40_41_086.tiff`, are shown. The video retains the top 220 rows and all 400 columns and plays at 12 fps without audio. No segmentation masks appear in the video.

## Ground truth

Read row 219 (zero-based) from the final annotated mask `data/Test/Y/128.jpg` in grayscale. Each maximal run of pixels below 128 is one contact. For endpoints a and b, assign the run to the zero-based quarter `floor((a+b)/200)`. This counts a run crossing a boundary only once. All four counts must match exactly.

The crop was selected after inspecting the masks. The first contact occurs at sequence frame 76, and the final three masks give the same counts. The target is the observed outcome of one fracture. The visible prefix may admit multiple plausible continuations.

## Reference solution

The reference solution groups the held-out mask spans in `solution/endpoint_spans.json` by midpoint. These spans are excluded from the solver image. The reference verifies the observed result. It does not establish a unique physical continuation of the first 64 frames.
