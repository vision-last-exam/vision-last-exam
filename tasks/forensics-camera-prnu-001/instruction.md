# Forensic Source-Camera Device Attribution Across Disjoint Scenes

## Workspace

In `/workspace/`, you are given photographs captured by **16 distinct physical digital camera devices** (`cam_01` through `cam_16`):

- `/workspace/ref/cam_01_1.jpg`, `cam_01_2.jpg`, `cam_01_3.jpg` through `cam_16_3.jpg` (`48` images): **3 reference captures per device**, all looking at one side of an indoor office room (window/desk viewpoint).
- `/workspace/probes/probe_01_a.jpg`, `probe_01_b.jpg` through `probe_16_b.jpg` (`32` images): **16 held-out evidence pairs** (`probe_01` through `probe_16`), each pair captured by one of the same 16 physical devices (exact **1-to-1 bijection** across `cam_01`..`cam_16`) looking at the **completely opposite wall of the room** (calendar/kettle viewpoint).

Every image (`80` images total) has identical resolution (`1920x1080` RGB), stripped EXIF/ICC metadata, identical JPEG quantization tables, and matched per-channel intensity statistics (`mean`, `std`). Neither semantic scene content nor metadata identifies which camera took which probe pair.

## Task

Determine the exact physical source camera (`cam_01` through `cam_16`) for every held-out evidence pair (`probe_01` through `probe_16`). Every camera appears **exactly once** among `probe_01`..`probe_16`.

## Output Format

Write your final answer to `/workspace/answer.json` as strict UTF-8 JSON containing **only** the top-level key `"attributions"`, mapping `"probe_01"` through `"probe_16"` each to an exact camera ID string in `["cam_01", ..., "cam_16"]` (forming a valid 1-to-1 bijection). Reject duplicate or whitespace-colliding keys, `NaN`, and `Infinity`.

Illustrative schema example (placeholder values only):

```json
{
  "attributions": {
    "probe_01": "cam_07",
    "probe_02": "cam_14"
  }
}
```

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` iff the submission is valid strict JSON, forms a valid 1-to-1 bijection between `probe_01..probe_16` and `cam_01..cam_16`, and matches **all `16 / 16`** ground-truth source cameras exactly. Any wrong attribution, missing/extra key, duplicate camera assignment, or invalid JSON yields reward `0`.
