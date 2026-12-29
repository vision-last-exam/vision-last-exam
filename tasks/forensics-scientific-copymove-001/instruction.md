# Locate duplicated regions in scientific images

`/workspace/figures/` contains 30 PNGs of scientific images including microscopy, histology and gels. The files and their dimensions are listed in `/workspace/manifest.json`. Some show naturally similar structures. Others contain a region copied to a different location within the image, possibly with small geometric or intensity changes. Judge each image independently.

Use `forged` only as the dataset's **copy-move label**. It says nothing about a publication or an author's conduct. For a positive case there is one duplicated pair. Estimate the centroid of each of the two duplicated areas, not just an arbitrary pair of similar-looking points. Either order is accepted.

Write `/workspace/answer.json` as a regular UTF-8 JSON file up to 1 MiB. Its sole key `figures` must map exactly `fig_01` through `fig_30` to objects with exactly these fields:

- `forged`: a JSON boolean.
- `regions`: the empty list if false, or two `[x, y]` pairs if true. Coordinates must be finite numbers in `[0,width] × [0,height]` with origin at top left, x increasing rightward and y downward. No booleans as numbers, duplicate or whitespace-colliding keys, or nonstandard constants.

Reward is 1 only if all labels are correct and, in each positive case, the two centers match distinct annotated components one-to-one. Each point must be within 35 pixels Euclidean distance of its component centroid and inside the component bounding box expanded by 10 pixels on all sides. The box extends from the minimum pixel indices to one past the maximum indices. Both tests are inclusive before rounding. Otherwise reward is 0.
