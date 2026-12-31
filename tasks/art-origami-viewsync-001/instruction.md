## Task

**Bimanual Origami Cross-View Relinking & Temporal Alignment**

You are given real-world multi-camera recordings of a single person folding identical square cream-colored origami sheets through the same folding sequence inside the same enclosed studio booth on the same matte black desk. All videos are silent, `640x360`, and sampled at **10 fps**.

## Inputs

- `/workspace/manifest.json` — lists all 6 overhead clips and 12 wrist clips with frame counts and frame rate.
- `/workspace/heads/head_A.mp4` through `/workspace/heads/head_F.mp4` — **6 top-down overhead clips from six separate recording sessions**, each **16.0 s** (`160` frames, 0-indexed `0..159`), showing active origami folding intervals.
- `/workspace/wrists/wrist_01.mp4` through `/workspace/wrists/wrist_12.mp4` — **12 shuffled downward macro clips** recorded by wrist-mounted cameras attached to the folder's left and right wrists, each **1.5 s** (`15` frames, 0-indexed `0..14`).

## Requirements

### Correspondence Structure

- Every overhead clip (`head_A` through `head_F`) corresponds to **exactly two** non-overlapping wrist clips: **one** recorded by the `left` wrist camera and **one** recorded by the `right` wrist camera.
- Thus the 12 wrist clips form a strict **1-to-1 bijection** onto the 12 `(head, wrist)` slots across the 6 overhead clips and 2 wrist sides (`left`, `right`).
- Each 1.5-second wrist clip occurs wholly within its matching 16.0-second overhead clip. Its `start_frame` is the 0-indexed integer frame number (`0 <= start_frame <= 145`) in the matching overhead clip that coincides simultaneously with local frame `0` of that wrist clip.
- Because the overhead and wrist cameras are separated by a ~90-degree out-of-plane perspective change and all recordings share the same booth, desk, hands, wristbands, and square cream paper, solve the task by jointly matching 3D bimanual finger grips, raised paper-flap geometry, crease orientations, and folding choreography across views.

## Output Format

Write a regular UTF-8 JSON file (`<= 1 MiB`, no duplicate keys, no `NaN`/`Infinity`) to `/workspace/answer.json` containing a single top-level key `"alignments"`.

The value of `"alignments"` must be a JSON object with exact keys `"wrist_01"` through `"wrist_12"`. Each key must map to a JSON object with exactly three fields:

- `"head"`: string, one of `"head_A"` through `"head_F"`.
- `"wrist"`: string, either `"left"` or `"right"`.
- `"start_frame"`: JSON integer (not boolean, float, or string) in the inclusive range `0` to `145`.

No two wrist clips may share the same `(head, wrist)` pair.

## Scoring

Binary reward (`1` or `0`):
- Reward is **`1`** if and only if `/workspace/answer.json` satisfies all structural and bijection rules AND for every single one of the 12 wrist clips:
  1. `"head"` matches the ground-truth overhead clip exactly,
  2. `"wrist"` matches the ground-truth wrist camera side (`"left"` or `"right"`) exactly, and
  3. `|start_frame - gt_start_frame| <= 10` frames (`+/- 1.0 s`, inclusive).
- Otherwise, reward is **`0`**.
