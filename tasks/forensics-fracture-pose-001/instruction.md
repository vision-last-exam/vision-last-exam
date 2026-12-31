## Task

Reconstruct the layout of broken pottery from real photographs.

## Inputs

`/workspace/E01.png` through `/workspace/E17.png` and `/workspace/I01.png` through `/workspace/I17.png`

E01.png through E17.png show the exterior faces of 17 fragments. I01.png through I17.png show the other faces. In E order their corresponding I numbers are [1, 15, 4, 13, 11, 6, 16, 8, 17, 10, 14, 5, 3, 2, 9, 12, 7]. The images share a scale. Some have been turned in their own plane. The reverse faces can help identify the same break, but the answers must use only the coordinate frames of the displayed exterior images.

An archaeological refit confirms a direct fracture join for each of these ordered pairs of exterior numbers, in the order to report:
[[2, 6], [4, 3], [4, 12], [6, 7], [7, 5], [9, 1], [10, 1], [10, 9], [11, 8], [12, 3], [14, 10], [15, 11], [16, 13], [17, 16]]

## Requirements

For each [a,b], keep exterior a exactly as shown. Place exterior b against it as in the original vessel, with both exterior faces towards you. Move b only by rotation and translation. Do not flip either exterior. Account for chipped edges, wall curvature and projection differences. Small overlaps and gaps in projection are normal. Consider the matching lengths and contours of the break, marks and surface features that continue across it, and the other pieces in the same assembly. The expert placements were recorded separately for each pair, so exact closure around a cycle is not required.

Report [rotation,bearing] in integer degrees for each pair. Rotation is how far clockwise to turn b from the displayed orientation. Bearing is the direction from the center of a to the center of b after placement, measured clockwise from right. The centers are the centroids of the visible exterior silhouettes with pixel weights equal to alpha. Right is 0, down is 90, left is 180 and up is 270. For example, if b is placed directly above a after a quarter turn clockwise, report [90,270].

## Output Format

Write /workspace/answer.json as one JSON array of fourteen two-integer arrays in the given pair order. Use numbers from 0 through 359, with no extra fields.

## Scoring

Every rotation must be within 15 degrees and every bearing within 20 degrees of the expert refit, by shortest circular distance, inclusive. File size at most 1048576 bytes.
