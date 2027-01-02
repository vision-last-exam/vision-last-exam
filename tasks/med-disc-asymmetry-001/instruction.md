Determine inter-eye optic cup asymmetry in six paired optic nerve examinations. The photographs in `/workspace/assets/` are P1_OD.jpg and P1_OS.jpg through P6_OD.jpg and P6_OS.jpg. OD denotes the right eye and OS the left.

For each eye find four integer row coordinates in this order: superior disc edge, inferior disc edge, superior cup edge, inferior cup edge. Use the vertical extrema of the entire contours, not the intersections with one column. The top row is 0 and the bottom row is 1343. The cup interval must have positive height and be contained in the disc interval.

Return keys P1 through P6. For each key the value must be `["<larger eye>",[<disc top>,<disc bottom>,<cup top>,<cup bottom>],[<disc top>,<disc bottom>,<cup top>,<cup bottom>]]`. The first array belongs to OD, the second to OS. The first element must be OD or OS as a string.

Compute each vertical cup-to-disc ratio as (cup bottom minus cup top) divided by (disc bottom minus disc top), without rounding. The larger side must be correct and must also have the strictly higher ratio in your answer. Compared with the rounded mean extrema of two readers, absolute errors in the four rows must be at most 32, 46, 32 and 40 pixels respectively. Each ratio must be within 0.10 of the ratio derived from those reference rows. The signed OD minus OS ratio difference must be within 0.10 of its reference value. All tolerances are inclusive.

Submit a single UTF-8 JSON object at `/workspace/answer.json`. Use the exact case-sensitive keys and array lengths specified. No extra, missing or duplicate keys. Integers must use integer JSON notation. Floats, booleans, non-finite numbers and null are invalid. A single failure scores 0. A fully correct submission scores 1.
