Can ocean waves fill a missing line in a depth survey?

Estimate the water depth along a shore-parallel transect from a single coastal recording. The images show the water surface, including waves that cross the transect. They have already been rectified onto a horizontal square grid. The depth is the vertical distance from the mean water level during the recording down to the bed, in metres, positive down. Use g = 9.81 m/s^2.

The files /workspace/sea0.png through /workspace/sea3.png are consecutive parts of one uninterrupted sequence of 1024 grayscale frames at 2 frames per second. Each sheet contains 16 rows of 16 frames in reading order, left to right then top to bottom. Each frame has 201 rows and 85 columns. Pixel (row r, column c), zero based, samples (x, y) = (80 + 5c, 5r) metres. The x axis points out to sea and the y axis runs along the shore.

Report a single depth profile at x = 300 m, at y = 50, 100, ..., 950 m in increasing order, omitting the pier station at y = 500 m. For each station report the mean depth across its 40 m survey aperture, defined as the arithmetic mean of the depths at x = 280, 290, 300, 310 and 320 m at that y.

Write /workspace/answer.json as a JSON object with exactly one key "depth_m" containing an array of 18 positive finite numbers. Repeated keys and whitespace-padded keys are invalid. The score is 1 if the root mean square error of the profile against the field survey is at most 0.30 m. Otherwise it is 0.
