# Recover shuttle rotation and contact timing

`/workspace/input.mp4` is a 16-block silent high-speed recording at 160x120 and 30 fps. Each block has 32 consecutive frames. Blocks 0--3 are calibration passages. Blocks 4--15 are shuffled query passages with IDs `01` through `12` in block order. A white shuttle body carries one blue feather marker. A dark racket occluder hides the shuttle near impact.

Use the calibration blocks to estimate the marker radius and frame scale. For every query recover the shuttle direction (`up` or `down`), the frame whose body center is nearest row 60, the signed spin rate in revolutions per second as a positive magnitude (`spin_rps`), and the horizontal launch speed in pixels per second (`speed_px_s`). The body centroid and marker phase are visible before and after the occlusion.

Write `/workspace/answer.json` with exactly `{"passes":{"01":{"direction":"<up|down>","frame":<integer>,"spin_rps":<number>,"speed_px_s":<number>},...}}`. Use one record for each ID. Reward is binary. Direction must match, frame must be within 2 frames, spin rate within 0.8 rps and speed within 8 px/s for every query. Invalid or extra keys score 0.

The render is a controlled physical proxy for a planned high-speed capture. The closed inference chain is temporal centroid tracking plus signed feather phase, calibrated on the four visible passages.
