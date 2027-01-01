Apply the following question separately to `/workspace/video/v4_vid_01.mp4` and `/workspace/video/v4_vid_02.mp4`. In each clip, track the cup lifted above the golden sphere at the start. Its final slot is the numbered position it occupies after the shuffle.

Watch the 18-second 24fps 3D video of 10 identical pure-greyscale matte stone cups on a matching greyscale stone table with continuous zero-pause asynchronous 3D vertical-hopping swaps, opaque greyscale occluder screen(s), and rolling/orbiting camera motion. Slot plaques 1..10 are visible ONLY during the initial golden-sphere reveal and the final settle. Return the exact integer final slot (1..10).

Write a single UTF-8 JSON object to `/workspace/answer.json`. Its only key must be `greyscale_noplaque_video_v4`. The value must be an object with exactly the keys `v4_vid_01` and `v4_vid_02`, each mapped to the corresponding JSON integer from 1 through 10 inclusive.

Both slots must match exactly to score 1. All other submissions score 0, including missing files, invalid JSON, missing, extra or duplicate keys, and values given as strings, booleans, decimals or exponential notation.
