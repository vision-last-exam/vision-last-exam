# Which part of the match was playing?

A viewer watched a continuous excerpt of a table tennis match at normal speed. Locate the excerpt and identify the last service toss whose highest point the viewer saw.

Both inputs are silent. In /workspace/reference.mp4 the first displayed frame is time zero. In /workspace/eyes.mp4 you see the viewer's eye region during playback. Screen reflections have been suppressed. The match has been reframed, with its event timing preserved. There are no viewer pauses, seeks or speed changes. Cuts made by the video editor remain part of the timeline.

Use eye motion to locate the excerpt. You may compensate for head motion using surrounding anatomy. A gaze shift towards image right corresponds to screen right in the match. The viewer may glance away, lead the ball or react late. Do not assume a constant reaction delay.

Write /workspace/answer.json as one UTF-8 JSON object with exactly these two keys and finite JSON numbers in seconds. Do not include units, extra keys, duplicate keys or prose.

* `start_seconds` is the time on the reference timeline at the first eye frame.
* `last_apex_seconds` is the reference time of the final service toss apex inside that viewing interval. Count the server's upward toss before contact, excluding balls passed between points and high returns. Use the frame with the smallest image y coordinate of the ball centre in free flight during that toss. Use the earlier frame on an exact tie.

Compute durations as frame count divided by frame rate. The viewing interval starts at the submitted start and lasts for the eye video's duration. It must fit within the reference. The submitted apex must lie in that interval, including its start and excluding its end.

The binary score is 1 if all of the above hold, the absolute start error is at most 1.10 seconds, and the absolute apex error is at most 0.10 seconds. Both tolerances include equality. Comparisons use the submitted numbers without rounding. Every other response scores 0.
