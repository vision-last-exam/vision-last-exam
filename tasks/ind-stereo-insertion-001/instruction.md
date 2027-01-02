# Recover occluded peg insertion geometry

`/workspace/input.mp4` contains eight shuffled 40-frame trials at 30 fps. Each frame is a synchronized stereo pair, left view followed by right view, each 160x120. Three fixture holes are visible. A gold peg marker remains visible while the peg tip is hidden during entry.

Use the stereo calibration in the first two blocks and the known 36-pixel baseline scale to triangulate the marker. Return the hole number (`1`, `2` or `3`), clockwise/counter-clockwise approach (`cw` or `ccw`), contact frame and seating depth in millimeters. Write exactly `{"trials":{"01":{"hole":<int>,"hand":"<cw|ccw>","contact_frame":<int>,"depth_mm":<number>,...}}}`. Hole and hand must match, contact is within 2 frames and depth within 3 mm for every trial. Invalid or extra keys score 0.
