# Can you track a fingertip using only the imprint of a bead?

A small engraved bead is fixed to a bench. An experimenter rocks and twists a transparent robotic fingertip over it. A camera and colored lights sit inside the fingertip and move with it. The pictures show the contact through the soft skin. Recover how the fingertip turns, in three dimensions, throughout six separate motions.

In /workspace, folders A through F contain complete runs. A has 77 frames, B has 106 frames, C has 80 frames, D has 65 frames, E has 69 frames, F has 55 frames. In each folder T000.png is the first tactile photograph. The rest follow in time with consecutive three-digit indices. The corresponding M images show contact in white. The photographs retain the contact and a 12-pixel margin. All other pixels are set to black. Pixel pitch is the same along both axes.

The separate calibration folder contains seven examples from another run of the same sensor, with a matching surface slope map for each. In each 16-bit RGB S image subtract 32768 and divide by 16384 in the red and green channels to obtain the x and y slopes. Blue is 65535 at contact and 0 outside. Use slopes in the contact region and its 12-pixel margin. A local surface normal is proportional to [slope_x, slope_y, -1]. The lights vary across the image. The soft skin can distort the imprint.

For each run, use the orientation at frame 000 as its own identity. The sensor's x axis points to image right, y down and z completes the right-handed system. Express the orientation at each subsequent frame by a rotation taking vectors from that frame's sensor axes into the starting sensor axes of the same run. Ignore translation.

Write /workspace/answer.json as a single object with one key per noninitial frame, 446 keys in all. Use the run letter followed by the three-digit frame index. Each value is a three-element rotation vector [rx, ry, rz] in degrees. Its direction is the right-handed axis and its length is the angle. Each component must be a finite number in [-180, 180].

Error is the angle of the smallest rotation between the submitted orientation and the measured one. Reward is 1 if the maximum error is at most 8 degrees and the root mean square error over all 446 orientations is at most 3 degrees. Otherwise reward is 0.
