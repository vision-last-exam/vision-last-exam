## Task

**Reconnect a split neurite in serial electron microscopy**

A proofreader has confirmed one membrane-bounded nerve-cell process on section 01. On section 12, a proposed edit would attach several separate profiles to this process. Select every review point belonging to the seeded process in the supplied volume. A false attachment would merge unrelated structures. A missed branch would leave the reconstruction split.

## Inputs

- `/workspace/assets/section01.png` through `section31.png` are consecutive, registered 640 × 640 sections in depth order. The spacing between sections is coarser than the in-plane sampling. The sequence represents space, not time.
- The white region in `/workspace/assets/seed.png` marks the confirmed profile on section 01 only.
- `/workspace/assets/sites.csv` contains 74 numbered interior points on **section 12**. The first pixel is (x, y) = (0, 0) at the upper left. Columns increase to the right, rows downwards. IDs have been shuffled. Some profiles have no point.

## Requirements

Follow the interior bounded by the plasma membrane. A branch can leave a section and return to it. Connections may pass through sections on either side of section 12, including profiles with no point. A visible intervening membrane separates processes even where their projections overlap. Do not assume any connection outside the supplied volume.

## Output Format

Write `/workspace/answer.json` as a UTF-8 JSON object of at most 8192 bytes. Its only key, `join`, must occur once and contain an unordered list of distinct JSON integers in the range 1 through 74. Do not include coordinates or explanations.

## Scoring

The score is 1 exactly when the set matches the seed-connected points in the archived expert segmentation of this crop, and 0 otherwise. In that segmentation paths use face-adjacent interior voxels, so a corner contact alone does not join components.
