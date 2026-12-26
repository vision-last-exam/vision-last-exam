# Flock neighborhoods

Adapted from [Flying Birds 1 2022-12-05](https://commons.wikimedia.org/wiki/File:Flying_Birds_1_2022-12-05.webm) by Fastily. The adapted video and derived annotations are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Input

The clip retains rows 600 through 1739 (zero-based) of every other frame starting with frame zero of the first 212 source frames. It contains 106 silent frames at 30 fps. No tracks or labels are drawn.

## Ground truth

Track the selected silhouettes at the original 60 fps. Subtract grayscale intensity from its 45 × 45 local mean, threshold above 23, close with a 5 × 5 square and retain components of 11 to 749 pixels. Associate centroids to predicted positions by minimum total distance, discarding assignments at or above 15 pixels. Start with zero velocity and update velocity with 25% of each new displacement. Forward and backward tracking agree on the twelve selected birds.

For each retained frame, add one to both birds' totals for every unordered pair of these birds separated by at most 450 pixels. This measures projected distance in the image plane. Repeating the measurement on the delivered clip at contrast thresholds 18, 23 and 28 changed totals by at most one. The verifier allows a difference of five per bird.

## Reference solution

The reference solution starts from the prompt coordinates and tracks the birds in the delivered clip. Its input is independent of the full-rate annotations.
