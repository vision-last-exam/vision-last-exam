# Which balls made the two loudest clacks?

After the break, a ball rebounds at the side pocket. During the return, **which two balls collided at each of the two loudest clacks, loudest first**?

`/workspace/table.mp4` shows the table at 60000/1001 frames per second. `/workspace/room.wav` is the matching 48 kHz stereo recording. They start together.

Use the interval from 3.60 to 4.50 seconds. Measure loudness by the sum of squared samples over both channels in a 20 ms window entirely within that interval. Find the strongest window, then the strongest window whose start is at least 120 ms away from the first in either direction. Name the balls that caused those sounds.

Use 0 for the white cue ball and 8 for black. In the order yellow, blue, red, purple, orange, green, maroon, the solids are numbered 1 through 7 and the stripes 9 through 15.

Write `/workspace/answer.json` as a JSON object with just the key `pairs`. Its value must be an array of two arrays in descending loudness order. Each inner array contains two different integer ball numbers in either order. A ball can appear in both collisions. Both pairs and their loudness order must be correct to score 1. All other answers, including duplicate keys and malformed JSON, score 0.
