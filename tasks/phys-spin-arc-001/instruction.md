# A spinning ball leaves the field of view

A ball is flying towards an event camera. Estimate its **three-dimensional angular velocity vector** during this free-flight interval. Use a single approximately constant vector. The camera is stationary. The ball has small surface markings. Its apparent size and viewing direction change substantially during the approach.

## Reading the recording

`/workspace/pulses.mp4` shows two panels of the same sensor side by side. Each panel covers columns 120 through 181 inclusive and rows 0 through 89 inclusive of the original 320 by 320 array. Both have the same axes. The left panel records decreases in light, the right panel increases. No ordinary intensity images are available.

Each frame contains **2 milliseconds** of events on the sensor clock. The movie plays slowly. Each pixel is the count registered at that position and polarity during that interval multiplied by 30, identically in all three colour channels. Zero means no reported change. Events occupy their original pixel locations in the crop. The ball is partly clipped near the end. Some sensor pixels fire repeatedly. The last visible arc can carry moving surface marks.

## Coordinates

Work in a right-handed room frame, x roughly right, y roughly down and z roughly forward from the camera into the scene. Apply the right-hand rule to the physical rotation of the ball. Positive z spin appears clockwise. Report radians per second.

For each panel use zero-based (column, row) from its own top left. The optical axis passes near (40, 160), outside the crop. A pinhole with focal length about 185 pixels in both axes is a useful approximation. The active rotation taking camera vectors to room vectors is approximately the Rodrigues rotation vector (0.03, 0.05, 0.08) radians. These estimates are uncertain by several degrees in orientation and several percent in scale. The ball is approximately spherical. Treat the surface marks as lying on or just above it.

## Submission

Write a single UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `omega`. Its value is an array of three finite JSON numbers [x, y, z] in radians per second. Each component must lie between −1000 and 1000 inclusive. Strings and booleans are invalid. Euclidean error at most 2.5 rad/s inclusive from the separately motion-captured vector scores 1. Everything else scores 0, including a missing or malformed file, extra or duplicate keys, a byte order mark, trailing non-whitespace or more than 4096 bytes.
