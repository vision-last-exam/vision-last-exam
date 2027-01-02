# Bimanual Robotic Assembly Cell Wrist-to-Overhead 3D Kinematic Relinking

You are analyzing hardware-synchronized multi-camera video recordings from an enclosed industrial bimanual robotic assembly cell (`ALOHA` dual ViperX-300s 6-DoF manipulators) performing repeated AA-battery insertion cycles on the same matte-black workbench. All videos are silent, have resolution `480x360`, and are sampled at **25.0 fps** (`0.04 s` per frame).

## Workspace Assets

- `/workspace/exo/exo_A.mp4` through `/workspace/exo/exo_P.mp4` — **16 top-down overhead cell-camera recordings** from 16 separate assembly episodes, each **8.40 s** long (`210` frames, 0-indexed `0..209`, spanning elapsed clip time `0.00 s` to `8.36 s`). Because individual recordings begin at staggered offsets into each assembly cycle, identical elapsed clip timestamps do not imply identical assembly phases across different overhead clips.
- `/workspace/wrist/wrist_01.mp4` through `/workspace/wrist/wrist_12.mp4` — **12 shuffled egocentric wrist-camera snippets**, each **1.80 s** long (`45` frames, 0-indexed `0..44`). Each snippet was recorded by a wrist-mounted camera rigidly attached to **either the left or the right** manipulator gripper (which gripper recorded a given snippet is not disclosed).

## Physical Correspondence

- Each of the 12 wrist snippets (`wrist_01`..`wrist_12`) comes from a **distinct** episode among `exo_A`..`exo_P`, forming a strict **12-to-16 injective mapping** (the remaining 4 overhead clips are unmatched distractors from the same robot cell and battery-insertion task).
- Every `1.80 s` wrist snippet occurs wholly within its matching `8.40 s` overhead clip. For each `wrist_i`, let `exo_offset_sec` (`0.00 <= exo_offset_sec <= 6.60`) denote the elapsed timestamp in seconds inside its matched overhead clip that coincides simultaneously with frame `0` (`0.00 s`) of `wrist_i` (where frame `k` of a clip is at `0.04 * k` seconds).
- Because the wrist cameras undergo continuous 6-DoF 3D translation and pitch/roll/yaw reorientation at ~90 degrees to the overhead optical axis while both grippers share identical parallel white jaws, resolve the correspondence and synchronization offsets by jointly reasoning over 3D arm-side perspective, workpiece table placement, jaw actuation, partner-arm interaction inside the battery compartment, and approach/retraction timing.

## Output Specification

Write a single UTF-8 JSON object (`<= 1 MiB`, no duplicate keys, no `NaN`/`Infinity`) to `/workspace/answer.json` with **exactly two top-level keys**:

1. `"wrist_to_exo"`: a JSON object mapping each of the 12 keys `"wrist_01"` through `"wrist_12"` to a distinct overhead clip identifier string from `"exo_A"` through `"exo_P"` (12 unique values, injective).
2. `"exo_offset_sec"`: a JSON object mapping each of the 12 keys `"wrist_01"` through `"wrist_12"` to a finite JSON number (`float` or `int`, not boolean or string) in `[0.0, 6.6]` giving the synchronization start timestamp in seconds inside the matched overhead clip.

Structural template (replace placeholders; do not copy placeholder tokens):

```json
{
  "wrist_to_exo": {
    "wrist_01": "<exo_ID>",
    "wrist_02": "<exo_ID>"
  },
  "exo_offset_sec": {
    "wrist_01": "<number_in_0.0_to_6.6>",
    "wrist_02": "<number_in_0.0_to_6.6>"
  }
}
```

*(Include all 12 keys `"wrist_01"` through `"wrist_12"` in both objects, using real JSON numbers without quotes in `"exo_offset_sec"`.)*

## Evaluation Criteria

Scoring is binary (`1` or `0`):
- Reward is **`1`** if and only if `/workspace/answer.json` satisfies all schema and injectivity constraints, **every** `"wrist_to_exo"` assignment matches ground truth (`12/12`), and **every** `"exo_offset_sec"` value is within **`+/- 0.28` seconds** (`+/- 7` frames at `25.0 fps`, inclusive exact decimal comparison) of ground truth (`12/12`).
- Otherwise, reward is **`0`**.
