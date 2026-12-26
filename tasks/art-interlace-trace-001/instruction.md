# Trace the interlace

The file `/workspace/detail.png` shows a detail of a woodcut. Recover the crossing pairs of the single closed pale cord on the dark ground. Ignore the paper outside the dark ornament and the stray decoration at the edges.

Start on the pale cord at pixel (105, 193) and head to the right. Coordinates are zero-based (x, y) from the upper left, with y increasing downwards. At each crossing follow the same strand through, without switching to the transverse strand. A strand drawn underneath is interrupted on both sides of the continuous strand. Bridge this short gap along the smooth continuation. Ignore ink flecks, hairline scratches and the thin parallel shading along the cord.

Number the crossing visits consecutively from 1 until you return to the start in the same direction. Count both overpasses and underpasses. A crossing gets two visit numbers, one on each pass. Count all crossings as printed, including those around the tiny loops. Do not simplify the knot.

There are 36 crossings, each with one odd and one even visit. For the odd visits 1, 3, 5, …, 71 in that order, report the even visit at the same physical crossing. Use the specified start and direction. Do not rotate or reverse the numbering.

Write `/workspace/answer.json` as a JSON object with exactly one key, "partners". Its value must be an array containing each even integer from 2 through 72 exactly once, with no floats or booleans. Use unique object keys and UTF-8 JSON of at most 4096 bytes. The entire array must be correct for credit. Use only the supplied image and this instruction.
