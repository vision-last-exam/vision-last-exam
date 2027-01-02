# The timber receipt

A laser scanner surveyed a stack of logs. Twenty-four logs were marked for a separate check at the sawmill. The mill credited four of them with a net length of 4 m and the other twenty with 4.5 m. **Locate the longest of the four short-lot logs in the original stack. Which near tag and which far cut face belong to this single log?**

The mill's gross lengths for the short lot were 4.05, 4.05, 4.08 and 4.45 m. The other marked logs had gross lengths of at least 4.54 m. Measured straight from one cut centre to the other in this survey, a tagged log spans about 0.08 to 0.24 m more than its gross receipt length. The exact difference varies. A check using both sets of paint marks confirmed that the log in question is fourth shortest by this survey distance as well, with a gap of over 25 mm to the next tagged log. These statements concern the 24 tagged logs only.

## Survey

- `/workspace/near.png` and `/workspace/far.png` are 16-bit single-channel range images from the same terrestrial laser survey. Read the original integer values. In both images, pixel (column, row) and nonzero value d give a measured point at (4 × column, 4 × row, d) in **millimetres**, to the resolution of the grid. The images have common axes, with columns increasing to the right and rows downwards. Both use the same left-right convention. No reflection is needed. Depth increases from the near face toward the far face.
- Each image retains the exterior return in each occupied 4 mm square on its side, with d rounded to the nearest millimetre. Zero means no return. Bark, gaps, the ground and other objects can be visible. The logs are approximately parallel but can lean, taper, bend and rest at different heights. Saw cuts can be oblique. A front position and a back position in the same image column need not belong to the same log.
- `/workspace/tags.csv` gives a tag and a zero-based column and row on or near the middle of its **near** cut face. A tag is a guide to the log, not a precise centre measurement. There are also many untagged logs. The far image contains no tag labels.

Write one UTF-8 JSON object with exactly two keys to `/workspace/answer.json`.

- `tag` is the single uppercase letter on the near end.
- `far` is a two-element array of JSON integers [column, row] near the centre of the corresponding cut in far.png. Use zero-based pixels in the original image. Decimals, scientific notation, strings and booleans are invalid for coordinates.

The exact tag and a point within a Euclidean distance of 20 pixels (80 mm), inclusive, from the surveyed far cut centre together score 1. Everything else scores 0, including a missing or malformed file, duplicate or extra keys, a byte order mark, trailing non-whitespace or files larger than 4096 bytes.
