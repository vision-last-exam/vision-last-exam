# The span of a support when two orientation records are missing

A conservator wants to build a support spanning two distant fragments of a sculpted forearm. The fifteen pieces were scanned separately. **Recover the three-dimensional vector from the origin of piece M to the origin of piece A in the original assembly, expressed in the local axes of M.** The origins are defined below. Recover the full span, including any intervening pieces.

The scans share only their scale and handedness. Each is in its own three-dimensional frame with unknown rotation and translation. **For M and N, there is no orientation information at all.** For the other thirteen pieces, approximate direction readings are available. In `/workspace/directions.json`, each of those thirteen letters gives the coordinates, in that piece’s own frame, of the **same unit vector** in the original assembly. Each component was rounded to the nearest 0.05. The readings need not have unit length after rounding. M and N must be placed using their surfaces. Fragment labels are arbitrary. The endpoints M and A have the most widely separated vertex centroids in the original registration. Their scan origins are different from those centroids. Some locally promising contacts lead to overlapping volumes. Fracture relief, small gaps and incomplete sampling can make placement uncertain.

## Measurements

Use the 90 single-channel, 16-bit PNGs in `/workspace`. Each letter A through O denotes one fragment. Each fragment has three opposing pairs of depth maps. For each axis, the maps give the least (`lo`) and greatest (`hi`) observed coordinate in each populated bin. A zero sample means no measurement. For nonzero samples the depth is (value − 32768) / 200 in scan units. Convert to a signed or floating type before subtraction.

Pixel columns and rows both count from zero at the top left, increasing right and down. Convert either index i to (i − 239.5) / 2 in scan units. The axes are local to that fragment and right-handed. Use these assignments for column, row and depth, respectively.

| File suffix | Column | Row | Depth |
|---|---|---|---|
| `_x_lo.png`, `_x_hi.png` | y | z | x |
| `_y_lo.png`, `_y_hi.png` | z | x | y |
| `_z_lo.png`, `_z_hi.png` | x | y | z |

The origin of each local frame is the midpoint of that piece's tight axis-aligned bounding box, found in its local axes on the original vertices before binning. These are surface measurements. More than one vertex may share a bin and some concavities are hidden. Assume rigid assembly.

## Answer

Write one UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `span`. Its value must be an array of three finite JSON numbers [dx, dy, dz] in scan units along M's positive x, y and z axes, each between −2000 and 2000 inclusive.

The independently registered reference vector is rounded to 0.00001 scan unit. Euclidean error at most 5 scan units inclusive earns 1. All other answers earn 0, including malformed files, a byte order mark, extra or duplicate keys, trailing non-whitespace, numeric strings, booleans and nonstandard constants. Use a regular file no larger than 4096 bytes.
