# Find the complete divisions

`/workspace/clips/seq_01.mp4` and `seq_02.mp4` are silent DIC microscopy time-lapses of HeLa cells on glass. Each has 84 frames (0–83), 512 × 512 pixels, played at 10 fps. No seeds or masks are supplied.

Report each complete in-frame division once. One mother must separate into two distinct daughter cells visible before the recording ends. Do not count rounding alone, two cells passing one another, or an incomplete split at the edge. Include a division only when its center falls in the **inclusive** square `[24,488] × [24,488]`.

Write `/workspace/answer.json` as a regular UTF-8 JSON file up to 1 MiB. Its sole key `sequences` maps exactly `seq_01` and `seq_02` to lists of at most 100 events each in any order. Each event has exactly two fields:

- `frame`: the first frame in which the daughters are distinct, a JSON integer from 1 through 83.
- `center`: `[x, y]` in pixels, top-left origin, x rightward and y downward. Estimate the point halfway between the mother's center in the preceding frame and the midpoint of the two daughter centers in the reported frame. Both values must be finite numbers in `[24,488]`.

Do not use booleans as numbers, duplicate or whitespace-colliding keys, or nonstandard JSON constants. In each sequence match all divisions one-to-one with no extras. For the same division, absolute frame error must be at most 3 and Euclidean center error at most 36 pixels, inclusive before rounding. Both sequences must pass for reward 1; otherwise reward is 0.
