# Provenance and checks

**Source.** ArTe-Lab Medium Barcode 1D Collection, Dataset2 (camera without autofocus), CC BY 3.0. `source_map.json` gives the photo, crop, scale and rotation of every image.

**Processing.** Each crop covers the bars between their upper ends and the printed digits. It was reduced by area averaging to about 0.7 px per module, and half of the crops were turned by 180 deg. The blur, lean and lighting are those of the original photos.

**Ground truth.** The digits printed under the bars in the original photos, read by eye and equal to the data set's label files. All twelve check digits are valid. One label file elsewhere in the data set is wrong (5322825005431 for a label that prints 7321925005431); that photo is not used.

**Uniqueness.** `solve_from_images.py` uses only the PNG files. It models the bars, geometry, blur and light level, finds the exact best code by dynamic programming over all digit strings with a valid check digit, and tries both orientations. It returns all twelve codes. The next best code fits more than 1.6 times worse in squared error for every image.

**Off-the-shelf decoders.** On the full-size photos of Dataset2, zxing-cpp and the OpenCV detector together leave more than half of the 215 photos unread, all twelve source photos included.

## Blind run

Claude Opus 5.6, run as a Claude Code subagent with default effort, on 2026-12-28. It got only `instruction.md` and the images, with local Python (numpy, scipy, scikit-image, OpenCV). Web use was forbidden by instruction. The run was not in an airgapped container.

Result: **solved, reward 1**, in about 14 minutes and 8 tool calls. It built its own blur and geometry model with a dynamic-programming decoder.
