# Reversal boundaries

Adapted from [Strawberry growth (Video)](https://commons.wikimedia.org/wiki/File:Strawberry_growth_(Video).webm) by Tomas “Frooxius” Mariancik. The edited video and derived annotations are shared under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

## Input

Use source frames 63 through 312 inclusive (one-based). Crop columns 670 through 1269 and rows 318 through 785 (zero-based). Reverse the order within disjoint intervals, preserving every source frame exactly once. Encode each frame independently at 10 fps without audio.

## Ground truth

Recover consecutive runs where the source frame index decreases by one at every step. Report both endpoints of each run using one-based output frame numbers. As an independent check, resize the decoded images and the 250 original crops to 56 × 42 using area interpolation. Every decoded frame has the expected nearest source image by squared pixel distance. The verifier requires the complete, strictly increasing endpoint list and allows one frame of error per endpoint.

## Reference solution

The reference solution tries flipping candidate intervals and compares temporal discontinuities at their boundaries. It uses only the delivered clip and assumes that the original sequence is locally smooth.
