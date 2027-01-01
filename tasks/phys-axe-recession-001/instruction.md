A replica stone axe was repeatedly worked on wood and scanned at 1,800-stroke intervals. Reconstruct its early wear sequence and measure how the distribution of stone at the working edge changed. The changes can include chips and reworking of the edge.

- `start.png` precedes use. `A.png` through `I.png` are the nine other surviving records, shuffled. The first four intervals (1 through 4) are all documented. Interval 5 is missing. Treat the five later records (6 through 10) as a group. No ordering within that group is requested.
- Each 16-bit grayscale PNG holds two 600-column panels. At zero-based column i **within a panel** and row j, x = (i − 300)/10 mm and z = 1 − j/10 mm. A nonzero value v gives y = (v − 16000)/500 mm. The left panel gives the smallest y along that ray, the right the largest. Zero means no intersection. The two panels use the same viewing coordinates.
- The upper edge of each plate faces the working end. The scans have independent rigid frames. The tool can be rolled by half a turn about its long axis. Compare them in the frame of `start.png`. The part farthest from the edge is a reference for the original shape.

Use the fixed region −10 ≤ z ≤ 1 mm in the **start** frame. For each record, measure the volume of stone in its left half (−22 ≤ x ≤ 0 mm) and right half (0 ≤ x ≤ 22 mm), integrating the separation of the outer surfaces along y. An empty ray contributes zero. For the late group use the median volume on each side separately.

Report five successive pairs of **signed net decreases** in cubic millimetres. For each side subtract the new volume from the preceding one, starting at the unused tool and ending with the change from interval 4 to the late group. A small apparent increase is possible from scanning and alignment uncertainty. Keep its negative sign if observed.

Write `/workspace/answer.json` with just two keys.

- `order` is a string of four distinct uppercase letters A through I in time order for intervals 1–4.
- `loss` is a list of five lists of two finite numbers each, left then right, in time order as defined above.

The order must be exact. The sum of absolute errors across all ten numbers must be at most **120 mm³**. The references use the complete scans including the unseen shaft for registration.
