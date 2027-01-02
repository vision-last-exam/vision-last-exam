# Put the fingers back on the warm objects

Someone put down a cup, a wine glass, a telephone and a hammer. From the residual heat on each object, recover where the five fingertips were at the time of the grip.

There are 33 sets of recorded right-hand poses, S01 through S33. A set contains one grip for each object, recorded from the same participant. All four heat maps belong to one of these sets. For each grip the tracker retained the shape of the hand but lost its position and orientation relative to the object. Find the correct set and restore each grip. The targets are the last measured joint centers of the digits in the object coordinate system, not the nearest points on the object's surface.

In /workspace each object directory has six orthographic views of the surface. For example, xp_heat.png shows the measured contact intensity viewed from positive x and xp_z.png gives the corresponding surface coordinate. The first letter is the viewing axis. The suffix p shows the largest coordinate along that axis in each pixel, n the smallest. All views use the following data convention.

* Each heat image uses 8-bit intensity. Higher values indicate more residual warmth. Background thermal levels can vary by object. Some patches are unmeasured.
* Each registered _z.png is an unsigned 16-bit PNG. A zero depth code means no sample. At a valid sample the coordinate along the viewing axis is (code minus 32768) times 0.01 mm for either view.
* Pixel centers have column c and row r, both from 0 to 255. For x views, y = c minus 127.5 and z = 127.5 minus r in millimeters. For y views use these expressions for z and x, respectively. For z views use them for x and y. There is no additional mirroring.
* In hands.json each set ID maps to 21 [x,y,z] joint positions in millimeters in a wrist-centered coordinate frame. Each hand is expressed in its own local axes. Its position and three-dimensional orientation relative to the object are unknown. Recovering a physical fit may require rotation about any axis. The hands retain their original size and articulation. No reflections are involved. The wrist is followed by five groups of four joints, thumb through little finger, ordered from palm to tip. The same set IDs apply across objects. Each pose may have a different rigid transformation.

Write /workspace/answer.json as a single JSON object with exactly five keys. Set "set" to one of the recorded set IDs. For each of the four object directory names give a list of five [x,y,z] positions in millimeters, ordered thumb, index, middle, ring, little. Each coordinate must be a finite number from -300 to 300. The coordinate axes are those of the corresponding object views.

The five reported tips for each object must describe the same rigid grip as the selected hand. Use the centers of the recorded terminal joints, including the offset of each joint from the object. Report coordinates to the nearest millimeter or finer.

Reward is 1 if the set ID is correct and all three checks pass. All bounds are inclusive.

* Position. Across the 20 tips the largest Euclidean distance to a recorded center must be at most 20 mm and the root mean square (RMS) distance at most 12 mm.
* Hand shape. For each object compare all ten distances between pairs of reported tips with the corresponding distances between recorded joint centers. Each distance may differ by at most 1.75 mm. The distances can be obtained from the selected hand in hands.json up to coordinate rounding.
* Surface separation. For each object take the Euclidean distance from each reported tip to the nearest valid 3D sample in the union of that object's six original depth views. The RMS of these five distances must be at least 1 mm. Individual tips can be closer.

All other answers score 0.
