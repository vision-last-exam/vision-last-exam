# One obstruction on a prairie survey

A field office has lost the map indexes of its horizon surveys. Find where raising **one interior site** by 1.5 m would increase the closed-depression storage of the entire grid the most. The horizon sweeps are a controlled optical simulation from surveyed elevations. Evaluate only the stated discrete terrain model.

## Surviving observations

There are 384 unsigned 16-bit grayscale images /workspace/line000.png through /workspace/line383.png. The terrain is a 192 by 192 square grid. Its rows increase southwards, columns eastwards, both numbered from 0. Elevations are integers in decimetres. Each grid row and each grid column occurs exactly once as a scan, with all 384 scans mixed and each possibly running in reverse. The logger stored each scan in its own circular buffer and discarded the start index. Every scan therefore has its own unknown cyclic shift of the image columns. There are no missing stations or changes to the image rows. Each underlying section is a straight, non-wrapping line with two ends. The only surviving orientation note ranks the four corner elevations in strictly increasing order as northeast, northwest, southeast, southwest. Absolute altitude is irrelevant.

Each image records the shadow at each of its 192 stations under a rising pair of opposing parallel beams. Before reversal and buffer rotation, image columns follow the stations in order along the transect. Only the transect itself can block the beams. At slope s, in decimetres per station interval, a station is clear if **both** beams reach it. That is, for every other station k on the same transect, the elevation at k is no greater than the elevation here plus s times the absolute difference in station indices. Ignore everything outside the section. A nearby obstruction and a distant ridge can both set the horizon.

The bottom image row sweeps slopes from 0 to 1, the next from 1 to 2, and so on up to the top row from 191 to 192. Within each row the slope increases uniformly. Multiply the clear fraction of that interval by 256, round to the nearest integer (ties to even), then multiply by 255 to obtain the stored pixel value. There is no noise or further normalization. Every horizon lies within the measured range.

## Storage and intervention

Water can move north, east, south or west, never diagonally. Every boundary site can discharge freely to the exterior. The spill elevation of a site is the least possible maximum ground elevation along any path from that site to any boundary site, **including both ends**. After filling the terrain and allowing drainage, sum spill elevation minus ground elevation over all sites. Call this storage, in decimetre-cells. This model treats all cells as equal in area. Do not convert to cubic metres.

For each possible single intervention, start again from the original terrain. Raise that one site's ground elevation by exactly 15 decimetres. Recompute the spill elevations and storage, including the changed ground at the obstruction. The gain is the new storage minus the original. Boundary cells cannot be raised. Report the maximum gain and all sites attaining it.

## Output

Write /workspace/answer.json as a regular UTF-8 JSON file of at most 65,536 bytes with exactly two keys. "gain" is the signed integer maximum gain. "sites" is a list of distinct [row, column] pairs, each coordinate an integer from 1 through 190. List order is immaterial. Use literal JSON integers with no decimal points or exponents. No booleans, duplicate keys, extra fields or nonstandard constants. Both the entire set and gain must be exact for reward 1. Otherwise, including an absent file, reward is 0.
