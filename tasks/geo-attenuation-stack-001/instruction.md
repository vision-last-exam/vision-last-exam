# Six-view forest light sculpture

Build a stack of 64 transparent sheets that produces six prescribed
optical thickness maps. The target drawings were derived from the same
aerial laser survey, so at least one stack is feasible. Your task is
to construct **any** matching stack, not to guess which original
configuration the survey happened to contain. The grader compares
only the six projected images.

Each sheet has 64 rows and 64 columns. Each site is either empty (0)
or contains one equal unit of attenuating material (1). Rays accumulate
the number of occupied sites, without occlusion or perspective. In
particular, a diagonal step also contributes one unit. No fractional
material, other geometric restrictions or connectivity constraints apply.

## Measurements

Read the single-channel 8-bit PNGs in /workspace/assets/. Each detector
pixel is displayed as a constant 8 by 8 block, with no gaps. Its gray
level is exactly three times its required count. All detector and volume
coordinates are zero-based and increase in the same direction; column
zero is left and row zero is top. No axes are reversed.

Let V[z,y,x] be the occupancy at column x, row y of sheet z, with all
three indices in 0..63. Each occupied site adds one to the detector
bin given below, in (row,column) order:

| File | Detector shape before enlargement | Bin for V[z,y,x] |
| --- | --- | --- |
| A.png | 64 by 64 | (y,x) |
| B.png | 64 by 64 | (z,x) |
| C.png | 64 by 64 | (z,y) |
| D.png | 64 by 127 | (z,x+y) |
| E.png | 64 by 127 | (y,x+z) |
| F.png | 64 by 127 | (x,y+z) |

There is no wraparound. All six sums count the same material from
different directions. The drawings are exact integers, not noisy
estimates. A match of only the support, the total quantity or the
three orthogonal views is not enough.

## Submission

Write a UTF-8 JSON object without a BOM to /workspace/answer.json,
at most 524288 bytes. The only key must be "sheets". Its value must
be a list of 64 strings ordered by increasing z. Each string must
contain exactly 4096 ASCII digits, each 0 or 1, no separators.
Character 64*y+x is V[z,y,x]. No duplicate keys, extra fields or
nonstandard constants.

Submit your best binary reconstruction even if some residuals remain.
Reward 1 requires all 36672 detector counts across the six images to
match exactly. Invalid files or a mismatch anywhere receive 0. Any
volume meeting the projection constraints is equally acceptable.
