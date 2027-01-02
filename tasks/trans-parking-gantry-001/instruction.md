# Three parallel passages through diagonal parking

A gantry has three parallel wheel tracks 12 metres apart, measured perpendicular to travel. It must cross a row of parked vehicles. Each track sweeps out a straight strip of the same width. Remove exactly three vehicles and place the gantry so the strips can be as wide as possible. This is a geometric problem on the horizontal survey map. Ignore other obstacles, the structure overhead and the approach to the row.

## Stereo survey

`/workspace/row.mp4` has 48 frames in display order, indexed from zero. Each stacks synchronized left and right views, left above right, each 560 by 274 pixels. The vehicle carrying the cameras passes fourteen diagonally parked vehicles on its right. Label these A through N in order of increasing survey Z, starting with the first angled car beside the parking sign. Include the red van. There are gaps. The moving car on the road and vehicles beyond this row do not count. Some image detail is blurred for privacy.

`/workspace/rig.json` contains:

- `projections` gives two 3 by 4 matrices, left then right. Multiply a homogeneous column [x,y,z,1] in the instantaneous rig frame (metres) and divide by the third component to obtain local column and row. In each view the top left pixel centre is (0,0).
- `poses` gives one 3 by 4 matrix [R | t] per frame. The survey frame is the rig frame at frame 7, with X right, Y down and Z forward. Map an instantaneous rig point p to survey coordinates by R p + s t. The translations share **one unknown positive scale** s in metres. Their first-to-last displacement has unit length. The projection matrices already use metres. These are measured poses subject to small registration errors.
- `footprints` gives [length, width] in metres for each letter. Each vehicle is a rectangle in the X,Z plane. Infer its centre and heading from the images. Use the entire body including the end facing away from the road. The reference rectangles use the recorded 3D boxes registered over multiple views, with each map corner rounded to the nearest millimetre.

## Geometry and scoring

Choose three nonconsecutive letters in increasing order. A and N must stay, and at least one vehicle must remain between any two removals. The first track passes through the opening left by the first removal, and so on.

Choose the common heading h from 0° to 60° inclusive in steps of 0.1°, measured from +X towards +Z. For every point set u = Z cos(h) − X sin(h), in metres. The three track centre lines are u = b, b + 12 and b + 24. Choose b to the nearest millimetre within [−100,100] metres.

For each opening, every remaining vehicle earlier than its removed letter must lie on the lower-u side. Every remaining vehicle later than that letter must lie on the higher-u side. For a centre line u = c the available half-widths are c minus the greatest u of all earlier remaining corners and the least u of all later remaining corners minus c. Take twice the minimum of these six half-widths as W, the achieved common width. A negative value indicates interference.

Write `/workspace/answer.json` as one UTF-8 JSON object of at most 4096 bytes with exactly these keys:

- `move` — a string of the three uppercase letters without separators, in increasing order.
- `heading` — integer tenths of a degree from 0 to 600 inclusive.
- `offset` — integer b in millimetres from −100000 to 100000 inclusive.

Score 1 if W is at least the maximum attainable W minus **0.55 metres**, inclusive. The comparison uses double precision with 0.000000001 metre numerical slack. All other answers score 0. Missing files, invalid JSON, duplicate or extra keys, a byte order mark, booleans, decimals and scientific notation are invalid.
