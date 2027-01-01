# Restore a displaced drainage

These three co-registered 2048 × 2048 rasters show a rotated, unreflected bare-earth lidar survey of a strike-slip fault. Pixel centres have integer coordinates (x right, y down), starting at (0, 0) in the upper left. Each pixel spans 1 m.

* `/workspace/assets/dem.png` is unsigned 16-bit grayscale. Multiply DN by 0.004 m for height above the tile minimum.
* `/workspace/assets/hillshade_a.png` and `/workspace/assets/hillshade_b.png` are 8-bit grayscale relief views. Light directions are −125° and −35° clockwise from image right, both 35° above the surface plane.

The **upstream thalweg at U = (1143, 1169)** has a displaced, beheaded downstream counterpart across the fault. Recover that older pairing and its cumulative slip sense. The present runoff route can differ from the former continuation. Consider how the channel trends, grades and incision profiles would join after undoing fault-parallel motion. Nearby drainages may record different amounts of slip.

Report the downstream thalweg where it intersects this survey section. Let T = (−cos 46.9°, −sin 46.9°) and N = (T_y, −T_x). The section is P(s) = U + 32 N + s T for all signed s in metres inside the tile. Sample the DEM bilinearly at integer s and smooth that profile with a Gaussian of standard deviation 1 sample, truncated at ±4 samples. Use the local elevation minimum of the matched channel, breaking ties toward smaller s. Round the two coordinates of P(s) to the nearest integers (half up). This section specifies a reporting location, not how far the fault slipped.

Stand on the upstream block facing the downstream block. Motion of the opposite block to your right is `right_lateral`, motion to your left is `left_lateral`. Report the geological motion, not the restoring translation.

Write only `/workspace/answer.json`, a UTF-8 JSON object of this form (replace placeholders).

```json
{"downstream_channel_xy": [<integer x>, <integer y>], "slip_sense": "<enum>"}
```

Both coordinates must be JSON integers from 0 through 2047. The two keys must each occur exactly once, with no other keys. No coercion, non-finite constants or nulls are accepted. Reward is 1 only for the correct exact slip enum and a Euclidean distance at most 18.0 pixels from the reference point, inclusive. Otherwise it is 0.
