## Task

**Light on silk**

A white silk cloth carries a grid of 15 by 15 faint marks. Imagine four
colored circles fixed on the camera screen while the cloth moves. Whenever
the center of a mark enters a circle, the mark takes that circle's color.
A later color replaces an earlier one. A mark that never enters any circle
stays white.

**If you spread the silk flat at the end, what color is each mark?**

## Inputs

The 150 ordinary-light photographs in /workspace/cam02/ run from 000.jpg
through 149.jpg in time order. The circles and the color changes are
imaginary. They do not appear in the photos.

In /workspace/calibration.json, first_frame_xy lists the centers of all
225 marks in frame 000. The first 15 entries form the first row of the
flat grid, the next 15 form the second row, and so on. Keep that order
even as the fabric bends and turns. The marks may be hard to see.

## Requirements

### How to apply the lights

All four circles have radius **135 pixels**. The file also gives their
centers and color codes in lights, and the common radius in radius_px.

| Code | Color | Center [x, y] |
| --- | --- | --- |
| 1 | Red | [460, 375] |
| 2 | Blue | [430, 790] |
| 3 | Green | [885, 565] |
| 4 | Yellow | [705, 855] |

The top-left pixel center is [0, 0]. The x coordinate increases to the
right and y increases downward. At each recorded frame, including 000 and
149, count a mark if its center is at most 135 pixels from a circle's
center. The circles do not overlap. Ignore the width of the marks and
motion between photographs. Each mark keeps its last color when it
leaves a circle. For example, a mark that goes from red to blue and then
leaves both circles ends up blue.

## Output Format

Write /workspace/answer.json as a regular UTF-8 file of at most 16 KiB,
without a byte order mark or a symlink. The JSON object must have exactly
one key, "dyed". Its value must be an array of 15 rows of 15 integer
codes in the order defined above. Use 0 for white and 1 through 4 as in
the table. Only these five literal integers are accepted. Duplicate or
extra keys, booleans, floats and strings are invalid.

## Scoring

The score is 1 if all 225 colors are correct and 0 otherwise.
