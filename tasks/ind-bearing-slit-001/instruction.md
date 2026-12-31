# Two revolution counters from a one-pixel slit

A camera watched a ball bearing speed up and slow down. For the main recording you get just one horizontal line from each retained frame. How many revolutions have the shaft and the ball cage each completed at every reading?

All images in /workspace come from the same fixed high-speed camera. The shaft has a keyway, and the cage carries eight steel balls. Count the orbit of the cage around the shaft, ignoring the spin of individual balls. Both members rotate continuously in the same direction. Count positive turns including fractions. The housing can rock slightly on its springs.

* calibration/C00.png through C89.png show the whole assembly in an earlier interval, every 6 ms. These full views were reduced from 800 by 800 to 480 by 480 pixels.
* reference.png contains the original 800-pixel scan line from each of the 90 calibration frames, in the same order from top to bottom.
* scan.png contains the 274 readings to measure. Row 0 is F000, row 1 is F001 and so on down to F273. The time between readings is 40 ms. The two strips both sample row 426 of the original frames, counting from 0 at the top.

Reset both counters at F000. In each 40 ms interval the mean shaft speed is between 0 and 38 revolutions per second. Successive interval means differ by no more than 3.5 revolutions per second. The nominal cage-to-shaft ratio is between 0.375 and 0.380. Small variations occur during operation.

Write /workspace/answer.json as one JSON object with exactly F001 through F273 as keys. Each value must be [shaft_turns, cage_turns], the two cumulative readings since F000. Return finite numbers between 0 and 500 inclusive.

Across the 273 readings, the maximum absolute errors must be at most 0.035 turn for the shaft and 0.016 turn for the cage. The root mean square errors must be at most 0.017 and 0.008 turn respectively. Reward is 1 if all these conditions hold and 0 otherwise.
