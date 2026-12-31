# Restore a bilateral wing collection

A morphometrics collection lost the links between its photographs and its records of mean wing shape and unsigned bilateral asymmetry. Restore the **unordered pair of photographs** behind each of 90 records. These are separate microscope photographs of the two forewings of each individual. All belong to the same species and sex.

## Evidence in /workspace

* `w001.jpg` through `w180.jpg` are the shuffled survey photographs. Both sides have the same anatomical handedness in the images. Scale, position and tilt vary. White padding lies outside the original camera field. Their labels, including which side they came from, have been removed.
* `ref001.jpg` through `ref028.jpg` are calibration photographs of other individuals. In `records.json`, entry 1 of `calibration` belongs to ref001, and so on. Each entry has 13 ordered pairs [x, y] locating the same 13 anatomical landmarks. Use these examples to identify the homologous vein junctions and margin points. Some veins end in faint or diffuse patches. Use multiple junctions and the shape of adjoining veins.
* Every photograph is 1344 pixels wide by 864 high. Pixel centres use zero-based coordinates with the origin at upper left, x rightward and y downward. The calibration coordinates are in this original image frame. The same numbered points on the survey images must be inferred visually.

## How the register was made

Landmarks are numbered from 1. Before comparing two wings, the surveyor registered each wing independently by translating landmark 2 to the origin, rotating the ray from 2 to 10 onto the positive x-axis, and scaling both axes by the same positive factor to give that segment length 480 pixels. No reflection or shearing is involved. In particular, the perpendicular coordinate is positive on the downward side of that directed line.

Two measurements survive for each landmark. Row numbers match across the two tables in `records.json`. Each row describes one specimen. Both tables use the registered frame and list all 13 landmarks in order.

* **Mean shape.** Each entry in `midpoints` is an [x, y] position. Average the two registered positions of the same landmark, one from each wing. Round each coordinate of this midpoint to the nearest multiple of 12 registered pixels using `12 * round(value / 12)`, with ties to even. Coordinates can be negative.
* **Asymmetry.** Each entry in `differences` is a straight-line distance. At each landmark the surveyor measured the Euclidean distance between its two registered positions, one from each wing. Thus a displacement with components dx and dy contributes `sqrt(dx*dx + dy*dy)`. Only the length survives. The direction is unknown. Round each length once to the nearest whole registered pixel, with ties to even. Compute both tables from the unrounded registered positions. Never use the rounded midpoint to calculate the distance.

The original landmarks were digitized by the source investigator before the images were reduced. Expect several pixels of uncertainty in a fresh visual reading. Use multiple homologous features together. The two registration points have zero separation for every individual.

Each individual contributes one photograph from each side. No image can be used twice. The task concerns the original specimen identities, not estimates of the landmark coordinates.

## Submission

Write a regular UTF-8 JSON file at `/workspace/answer.json`, at most 65,536 bytes. Its only key must be `"pairs"`, with 90 unordered pairs in the row order shared by `midpoints` and `differences`. The order of the two photos within any pair is immaterial. You need not identify the side of either wing. Use each integer from 1 through 180 exactly once. Photo numbers are the decimal suffixes of the w filenames. Do not use strings, floats, booleans, nonfinite values, extra or duplicate keys.

```text
{"pairs": [[<first photo>, <second photo>], ...]}
```

Reward is 1 only if all 90 unordered pairs are correct, and 0 otherwise.
