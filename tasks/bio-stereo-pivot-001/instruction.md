# A point that stays with the backpack during a head turn

A pigeon wears two small rigid marker sets, one on its head and one on its back. The head logger kept its rotations but saved position only twice per second. Only the initial position and a few rotations survive in the back log. **Which point fixed to the head frame moves least relative to the backpack over this recording?** The point can be anywhere in space. It need not lie on a marker or a joint.

## Measurement

Start with all 120 synchronized pairs. The head logger sometimes reports an isolated flipped orientation. Exclude an interior frame if the head rotation differs by more than 90 degrees from **each** of its two immediate neighbours. Use the shortest 3D rotation angle in world coordinates and apply this rule once, using the original neighbours. Keep the endpoints. Give all retained pairs equal weight. In world coordinates let H_i h + t_i be the position of a fixed head-frame point h at frame i, and B_i b + p_i that of a fixed backpack-frame point b. Find h and b jointly minimizing the sum of squared Euclidean distances between those positions. Report only **h in the head frame**, in millimetres. The two frames can move relative to one another even at the optimum.

## Available records

- `/workspace/stereo.mp4` contains simultaneous views side by side at 50 Hz. Each half is 384 pixels wide by 280 high. Frame numbers run from 0 through 119. The small pale markers on the dark backpack can be foreshortened, covered by feathers or hidden behind one another.
- `/workspace/rig.json` uses millimetres and right-handed frames. Quaternions have order [x,y,z,w], scalar last. Normalize before use. Both body rotations map local column vectors into world coordinates.
- `head[i]` contains the four components of H_i as a quaternion for every video frame. Each row of `fixes` gives a frame number and the three components of t_i for that frame. The world z axis points up. `head_markers` gives the four marker centres in head coordinates. They are hard to distinguish from the silhouette of the feathers and bill. The rig need not be at the top of the silhouette in either view. `initial_mm` is p_0. Each row of `attitudes` contains a frame number and four components of the corresponding B_i quaternion. The rotations between those readings must be estimated.
- `markers` gives all four backpack marker centres in the backpack frame. `cameras` lists left then right. For a world point X form (x,y,z) = U (X − P). Its predicted pixel location within that half is o + f [x/z,y/z]. The pixel origin is the top left, with u right and v down. This pinhole calibration is approximate. Small residual lens and marker offsets of a few pixels are possible.

## Answer

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key `mm`. Its value must be an array of three finite JSON numbers [x,y,z] in millimetres. The reference uses the full motion capture log at the retained frame pairs, with the result rounded to three decimal places. Euclidean error at most 7 mm inclusive scores 1. Everything else scores 0, including malformed or missing files, duplicate keys, strings in place of numbers, booleans, extra keys, a byte order mark, trailing non-whitespace or files larger than 4096 bytes.
