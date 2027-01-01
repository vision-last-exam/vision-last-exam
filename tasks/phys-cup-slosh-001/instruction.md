# Which two glimpses of water belong to the same robot trip?

A robot carried an upright, open cylinder of water along 15 paths. A camera moved with the cylinder. On successive frames you see alternating glimpses through a left and a right window. The left windows, right windows and motion logs have been shuffled separately. Reunite each trip's two windows with its motion log.

In `/workspace/strips/`, L01–L15 and R01–R15 are PNG sheets. Each sheet shows twelve 30 × 124 pixel colour frames in reading order, six per row. For each trip the camera recorded 24 consecutive frames at 24000/1001 frames per second, starting at an unknown time in the trip. Number these frames from 0 through 23. The left sheet shows frames 0, 2, …, 22 and its right partner shows frames 1, 3, …, 23.

The cup has a 50 mm inner radius and a resting depth of 70 mm. The resting surface is near row 96 in a frame, with about 2.8 pixels per mm vertically. Each view ends about 10 mm below the resting level. The surface can move outside the view. The strips are centred about 25 mm to either side of the axis, each spanning about 10 mm. The view is from the side. Water at different depths along the line of sight can overlap. The cup's orientation is fixed, with positive y to the right and positive z up.

In `/workspace/motion/`, M01–M15 are CSV files giving time from the start in seconds and commanded x, y and z accelerations in m/s². Each trip starts from rest. Some commands have identical horizontal motion.

Write one JSON object to `/workspace/answer.json`. Use all 30 strip IDs as keys and the corresponding motion IDs as string values, without file extensions. Each motion must occur once among the L keys and once among the R keys. For example, a fictitious pair would contribute `"L97": "M99"` and `"R98": "M99"`. All 30 assignments must be correct.
