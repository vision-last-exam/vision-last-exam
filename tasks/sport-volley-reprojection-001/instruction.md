# Restore the third camera's ball track

Three fixed cameras recorded the same volleyball rally. In `/workspace`, B.mp4 contains all 212 frames. C.mp4 ends after its first 92 frames. Camera A has a two-second gap. A1.mp4 contains frames 0 through 119 of A and A2.mp4 contains frames 180 through 211 of A. No other A frames are supplied. Recover the centre of the ball as it would appear in the **missing continuation of C**, through several changes of direction.

All four clips use 1920 by 1080 pixels at a nominal 30 frames per second. Count frames from zero in display order separately for each camera. Frame zero of the three cameras corresponds to approximately the same instant. The recorder clocks are not locked. Allow for small offsets and timing jitter. The cameras keep their original framing. Frame numbers below are on C's own timeline, continued at the same nominal rate.

Write `/workspace/answer.json` as a single UTF-8 JSON object of at most 4096 bytes, with exactly one key `trail`. Its value must be an array of 14 pairs [x,y] in chronological order, one for each frame **102 + 8j**, with j from 0 through 13 inclusive. Use integer pixel coordinates of the ball's centre in camera C. The top left pixel centre is (0,0), x increases rightwards from 0 to 1919 and y downwards from 0 to 1079.

Your score is 1 if the square root of the mean of the 14 squared Euclidean distances to the recorded centres is at most **18 pixels**, inclusive. This is one error for the entire track. The comparison uses double precision with 0.000000001 pixel numerical slack. All other answers score 0. Missing files, invalid JSON, extra or duplicate keys, a byte order mark, booleans, decimals and scientific notation are invalid.
