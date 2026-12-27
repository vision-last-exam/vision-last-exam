# Polyphonic Active-Voice Attribution in Live String Quartet Fugue Performance

## Workspace

In `/workspace/clips/`, you are given **32 shuffled 2.0-second live audio-visual concert excerpts** (`clips/seg_01.mp4` through `clips/seg_32.mp4`, `640x360 @ 30 fps` video with `48 kHz` mixed ensemble audio) from a four-voice string quartet fugue.

In every clip, the same four musicians are seated in a fixed row from **left to right**:

1. `"violin_1"` (far left)
2. `"violin_2"` (center-left)
3. `"viola"` (center-right)
4. `"cello"` (far right)

Because the piece is a contrapuntal fugue, individual voices enter and rest independently across excerpts (spanning solo, duet, all four 3-voice trio combinations, and 4-voice tutti passages). Within every excerpt, each musician is either **continuously playing** (`true`) or **resting silently** (`false`).

## Task

For every clip (`seg_01` through `seg_32`), determine which of the four musicians (`violin_1`, `violin_2`, `viola`, `cello`) are actively playing (`true`) versus resting (`false`).

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"segments"`, mapping `"seg_01"` through `"seg_32"` each to an object with **exact boolean keys** `"violin_1"`, `"violin_2"`, `"viola"`, and `"cello"`. Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "segments": {
    "seg_01": {"violin_1": true, "violin_2": false, "viola": true, "cello": true},
    "seg_02": {"violin_1": true, "violin_2": true, "viola": true, "cello": true}
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Every clip (`seg_01` through `seg_32`) and every musician (`128` total boolean decisions) must match the isolated-stem studio ground truth exactly (`100%` exact clip bitmask accuracy). Any single false positive, false negative, extra/missing key, or invalid JSON yields reward `0`.
