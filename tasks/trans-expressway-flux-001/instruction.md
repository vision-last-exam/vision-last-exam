# Which vehicles passed both gates?

`/workspace/clips/hwy_01.mp4` through `hwy_06.mp4` are six silent overpass recordings, each 220 frames (0–219) at 25 fps, 960 × 540 pixels. Reconstruct the complete list of journeys through two virtual gates on the monitored carriageway in each recording. Count vehicles, not axles or disconnected foreground blobs.

Each entry of `clips` in `/workspace/gates.json` gives a polygon `roi_polygon`, an axis `gate_axis` (`x` or `y`) and two coordinates `gate_1` and `gate_2` on that axis. Travel is from gate 1 to gate 2, which can mean **decreasing** coordinates. Use the center of the vehicle's image bounding box, excluding its shadow. Both crossings must be inside the polygon and in that order, by the same vehicle, within the recording. Exclude opposite traffic, vehicles already beyond gate 1 at frame 0 and incomplete journeys. Interpolate between successive centers bracketing a gate. Report the nearest integer frame for each crossing and the interpolated center at gate 2, not the position several frames later.

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its only key, `clips`, maps exactly `hwy_01` through `hwy_06` to lists of up to 80 events each in any order. For no passages use `[]`. Each event has exactly three fields:

- `entry_frame`, `exit_frame`: JSON integers with `0 ≤ entry_frame`, `entry_frame + 3 < exit_frame ≤ 219`.
- `exit_center`: `[x, y]`, finite numbers in pixels, origin top left, x rightward (`0 ≤ x < 960`), y downward (`0 ≤ y < 540`).

Do not use booleans as numbers, duplicate or whitespace-colliding keys, or nonstandard JSON constants.

Reward is 1 only if every clip admits a one-to-one matching with no missed or extra journeys. For a match, the **same journey** must have both crossing frames within 5 frames of their references and its exit center within 40 pixels Euclidean distance. Bounds are inclusive; errors are compared before rounding. Otherwise reward is 0.
