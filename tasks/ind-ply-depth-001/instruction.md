# Which separation lies just under the skin?

One glass-fibre panel hides four circular PTFE inserts, each interrupting the bond between two plies. Their diameters are identical. They are at four different depths. Order the four sites from **least to greatest thickness of material between the laser and the insert**.

A 500 mm square, 2 mm thick panel has 12 woven glass-fibre plies with alternating 0° and 90° orientations. A bonded actuator on the back launches a broadband ultrasonic chirp. A scanning laser on the opposite face measures out-of-plane surface velocity. All four 20 mm inserts lie 125 mm from the actuator axis on the same panel.

Each of `/workspace/A.png` through `/workspace/D.png` is a real scan of one site. Read the single 16-bit grayscale channel without converting to 8 bits. Each sheet is a 32 by 32 array of 47 by 47 pixel frames, in row-major time order, with no gutters. Consecutive frames are 0.78125 microseconds apart. Subtract 32768 to obtain signed velocities in a common linear scale. Pixel pitch is about 2 mm. The crops have been turned so the actuator is to the left. In every crop the nominal insert center is (23.5, 23) in zero-based (column, row) coordinates.

Write `/workspace/answer.json` with exactly one key, `order`. Its value must be an array containing the four uppercase site letters once each, shallowest first. The entire order must be correct for reward 1. Every other answer scores 0.
