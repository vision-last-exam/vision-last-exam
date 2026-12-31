# Recover the two wrist paths

A workbench camera recorded two arms manipulating cables in 30 takes. The last 20 takes lost their motion logs. Recover both wrist trajectories from video so that a distance counter driven by your reconstruction also follows the original motion. A sequence of small position errors can accumulate into a large distance error.

## Video and calibration

`/workspace/input.mp4` is silent. It contains 30,808 frames at 10 fps in presentation order. Frame indices start at zero. In `/workspace/recorder.json`, `starts` lists the first frame of each take followed by 30808 as the exclusive end. The first ten takes, frames 0 through 15379, are for calibration. The camera and bases stay fixed.

The `calibration` rows are [frame, aL, bL, cL, aR, bR, cR]. The angles a, b, c are base yaw, shoulder pitch and elbow pitch in **millionths of a radian**. L and R refer to the arm rooted on the left and right of the image respectively, even if a link crosses the center or leaves the image. Each row gives measured angles at the stated frame. Use these examples to infer the view and the appearance of the moving links and joints.

## Reference points

Use a separate local coordinate system for each arm. The base is at (0, 0, 0), z points up, and the horizontal direction of the rotating base is h = (cos a, sin a, 0). The zero yaw direction of each base in the camera view is fixed but unknown. Convert angles to radians. In millimeters, with k = (0, 0, 1) and d = b − c, the nominal joint centers are

```
shoulder S = 20 h + 113.5 k
elbow    E = S − 264 cos(b) h + 264 sin(b) k
wrist    W = E + (245 cos(d) + 60 sin(d)) h + (60 cos(d) − 245 sin(d)) k
```

Track W. It is a pivot, not the tips of the fingers. The gripper has further rotational joints. Camera projection and visible housing offsets do not alter this definition.

## Output

Within each of the last 20 takes split the frames into consecutive non-overlapping blocks of ten, starting at that take's first frame. Discard the final incomplete block of each take. For each full block take the arithmetic mean of the ten three-dimensional W positions for each arm separately. The reference coordinates are rounded to the nearest integer millimeter (ties to even) after averaging.

Write `/workspace/answer.json` in UTF-8. Use an object with the single key `"path"` containing **1,535 rows**, in take order and then time order. Each row must be a list of six JSON integers `[xL, yL, zL, xR, yR, zR]` in millimeters from −1000 through 1000 inclusive. Maximum file size 131,072 bytes. No duplicate keys, booleans, extra fields, or trailing data.

## Scoring

The score is 1 only if all the following tests pass, otherwise 0.

1. A block is accurate if **both** predicted wrists are each within 25 mm Euclidean distance of their respective rounded reference means. At least 90% of all blocks must be accurate, and at least 75% of the blocks in **every** take must be accurate. Use the exact fractions, without rounding percentage values.
2. In each take and for each arm separately, start a counter at zero at the first block. At each following block add the Euclidean distance from the preceding block's position in millimeters. Use the submitted positions for your counters and the rounded reference means for the reference counters. Do not round individual distances or counter values. At every block the absolute difference of the two counters for the same take and arm must be at most the larger of 250 mm and 5% of the **final reference counter** of that arm in that take. Reset only at take boundaries.

Every tolerance is inclusive. All blocks contribute to the counters, including blocks outside the 25 mm position tolerance.

