# Grain rearrangements under cyclic shear

A vibrating layer of yellow grains is being sheared back and forth. Reconstruct one interrupted recording, follow 35 individual grains and measure how their neighbors change.

## Recordings

The files `/workspace/clip_01.mp4` through `/workspace/clip_14.mp4` are silent 368 × 368 videos. Twelve belong to one interval of the experiment. The other two come from later cycles and must be excluded. Use the filename stem, including the two digits, as the clip ID. The `anchor` in `/workspace/queries.json` names the first clip of the interval.

Each clip plays forward at 10 frames per second. Between each pair of successive clips in the interval, 5 to 16 frames of that same 10 Hz recording are missing. Count only the missing frames. If the last visible frame is numbered t and the next visible frame is numbered t + 10, the gap is 9.

Each clip shows its own square window of the same fixed camera view. Window origins differ by at most 64 integer pixels along each axis. Each window may be reflected left to right and rotated by a multiple of 90 degrees. Brightness and contrast may vary between clips. Within a clip the window, orientation and exposure settings stay fixed. The pixel scale is the same throughout.

## Grains

The `seeds` in `queries.json` give approximate centers [x, y] for tags P01 through P35 in the first frame of the anchor. Each tag identifies the closest grain. The tags stay visible in all twelve clips. Use the geometric centers of these same grains throughout. Other grains can enter and leave the view.

All coordinates are local to the displayed clip. The upper-left pixel center is (0, 0), x increases to the right and y increases downward. In the last frame of the last selected clip, round each tag's x and y independently to the nearest multiple of 8 pixels, rounding ties up. Use unrounded centers for the neighbor measurements.

## Delaunay neighbor changes

For each tag pair A, B listed under `pairs` (E01 through E36), count how often the pair becomes neighbors and how often it stops being neighbors. Use only the 35 tagged grains. Process every visible frame of the twelve clips in chronological order, with no inserted frames or resets at gaps.

Use the following angular definition of Delaunay adjacency with a margin for nearly tied configurations.

1. For each other tag C, measure the smaller angle ACB in degrees, with vertex at C.
2. On each side of the infinite line AB, take the largest such angle. Use zero for an empty side. A tag exactly on the line contributes its angle to both sides.
3. Add the two maxima. At a sum of **167 degrees or less**, record that the pair is present. At **193 degrees or more**, record that it is absent. Otherwise skip this frame for this pair.
4. In the remaining sequence, count absent-to-present transitions as gains and present-to-absent transitions as losses. The first recorded state contributes neither. For example, absent, skipped, present, present, absent gives [1, 1]. Fewer than two recorded states gives [0, 0].

## Submission

Write one UTF-8 JSON object to `/workspace/answer.json` of at most 65,536 bytes. Use exactly the four keys below. Include every required ID once, respecting case, with no extra or duplicate keys. Object key order is immaterial.

- `ordered_clips` is an array of 12 distinct clip IDs in chronological order, starting with the anchor.
- `gap_frames` is an array of 11 integers from 5 through 16, one for each consecutive pair in that order.
- `terminal_positions` maps all 35 P IDs to rounded integer pairs [x, y] in the last clip.
- `neighbor_changes` maps all 36 E IDs to nonnegative integer pairs [gains, losses].

Each missing-frame count may differ from its true value by at most one. The clip order, all positions and all neighbor counts must match exactly. Meeting every condition scores 1. Any other result scores 0.
