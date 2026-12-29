# Which sheep reached each position?

Four silent drone clips, `/workspace/clips/flock_01.mp4` through `flock_04.mp4`, follow a flock through a narrow pasture corridor. The sheep can move shoulder to shoulder. Do not infer identity from the final order alone.

In `/workspace/seeds.json` each clip lists its frame count `num_frames` and the sheep to follow. For each `sheep_id`, `init_box` is `[left, top, width, height]` in frame 0 and `init_center` is its box center. The clips are 720 × 540 at 9 fps. The origin is the upper left; x points right and y down.

For every listed sheep, estimate the **center of its individual bounding box in the last frame** (`num_frames − 1`). Use the same convention as for the initial box, not the tip of the nose, a paint mark or the center of the surrounding group. Unlisted sheep do not receive an answer.

Write `/workspace/answer.json` as a regular UTF-8 file up to 1 MiB. Its only top-level key is `clips`. Map all four clip IDs to objects containing exactly the corresponding `sheep_id` keys from `seeds.json`. Each value must be `[x, y]` with finite JSON numbers in `[0,720] × [0,540]`. Do not use booleans as numbers, duplicate or whitespace-colliding keys, or nonstandard JSON constants.

Every one of the 29 keyed endpoints must be within **16 pixels** Euclidean distance of the reference box center and inside the reference box expanded by 8 pixels on each side. Both tests are inclusive, before rounding. Only the final positions are graded. All four clips must pass for reward 1, otherwise 0.
