# Recover a tangent traverse

Which straight traverse was laid out **tangent to the 105 cm survey circle on the positive y side of its centre**? Report its file number.

A ground-penetrating radar survey around a tree used two layouts in the same horizontal plane. Use a Cartesian map with positive x to the right and positive y up. The root collar is at (180, 180) cm.

* `/workspace/Y01.png` through `/workspace/Y22.png` are 22 straight passes parallel to the x axis, each from x = 0 to x = 360 cm in the positive direction. Their fixed y coordinates are 0 through 150 cm and 210 through 360 cm, inclusive, in steps of 15 cm. Each occurs once. The files are in shuffled order.
* `/workspace/R030.png` through `/workspace/R180.png` are clockwise circular passes centred on the root collar, at radii 30 through 180 cm in steps of 15 cm. The digits in each R filename give the radius in centimetres. The bearing of the starting ray is unavailable.

Use the nominal survey layout to define tangency. Individual paths can deviate from their layout. The 1600 MHz instrument recorded successive traces left to right in each B-scan. The encoder pitch was nominally 5.08 mm per trace. Allow for run-in, overrun and wheel scale error. Neither image edge marks a known location.

Rows run from early to late two-way time. The instrument recorded 512 slots in 17 ns for each straight trace and 16 ns for each circular trace. Timing offsets can differ between acquisitions. Two control slots were removed from the top of every trace. The 16-bit unsigned readings are unchanged. The straight scans retain their first 740 traces. Circular recordings retain all traces.

Write `/workspace/answer.json` as a JSON object with exactly one field, `line`. Its value must be a number equal to an integer from 1 to 22, the digits after Y without leading zeros. The score is 1 for the exact surveyed line and 0 otherwise.

```json
{"line": <integer>}
```
