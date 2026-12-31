# Rebuild a sealed coupling core

Assemble a 10 by 10 by 10 cube using the entire inventory of 1000
unit modules. Each face is a cap, pin or socket. A pin must mate with
a socket of the same size. The outer surface must consist only of caps.
One feasible assembly is known. **Any** assembly satisfying the rules
is acceptable; there is no hidden reference permutation to reproduce.

## Reading the diagrams

The ten plates /workspace/assets/00.png through 09.png each contain
a 10-row by 10-column array of 120 by 80 pixel cards without gaps.
ID = 100 * numeric plate number + 10 * card row + card column,
counting from the upper left starting at zero. The catalog is sorted
by the visible geometry alone. It is not in assembly order.

Each card contains six 40 by 40 face drawings in two rows of three.
The labels and numeric direction codes in the module's local frame are:

    +X (0)     -X (1)     +Y (2)
    -Y (3)     +Z (4)     -Z (5)

A blank pale square is a cap. A solid orange disk (RGB 222,89,24)
is a pin. A hollow blue ring (RGB 16,75,164) is a socket. Ignore the
light grid lines. A pin or socket has size 1 through 6 as determined
by the **outer** radius r = 4 + 2 * size pixels. With zero-based
column u, row v inside the face drawing, use squared distance
d = (u-20)^2 + (v-20)^2. Disk pixels have d <= r^2. Ring pixels
have (r-3)^2 < d <= r^2. Colors and dimensions are exact.

## Mechanics

Global x increases across columns, y down rows and z through successive
layers. All three coordinates are in 0..9. Use a right-handed system
(+X cross +Y = +Z). Each module may take any of the 24 proper cube
rotations. Reflection is forbidden. Describe its orientation by the
two global directions U and V that its local +X and +Y faces point to.
Use the same codes 0..5 as above. The two directions must be perpendicular.
Local +Z points along U cross V; negative faces point oppositely.
For example, orientation codes 0,2 leave the module unchanged.

Across each of the 2700 interior interfaces the touching pair must be
one pin and one socket of equal size, in either order. Two caps are
not a legal interior joint. All 600 outward-facing sides must be caps.
There are no additional constraints on flow, assembly order or access.

## Deliverable

Write one UTF-8 JSON object without BOM to /workspace/answer.json, at
most 65536 bytes. The only key must be "core". Its value is a flat
list of 1000 [ID,U,V] triples of JSON integers. The entry at index
100*z + 10*y + x specifies the module placed at (x,y,z). Use each ID
from 0 to 999 exactly once, including every copy of identical parts.
No additional or duplicate keys, floats, booleans, numeric strings or
nonstandard constants.

Submit your best complete core even if a few connectors still do not
mate. Reward 1 requires a valid inventory, legal rotations, a sealed
exterior and all internal joins correct. Otherwise reward is 0.
