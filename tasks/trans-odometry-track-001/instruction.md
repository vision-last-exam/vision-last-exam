The silent front-facing driving video contains 3 unrelated drives, each preceded by a 1-second title card (`Drive 1`, `Drive 2`, `Drive 3`).

The 8 map images are unlabeled bird's-eye road trajectories (black polyline on white, no start/end markers), each randomly rotated in-plane (no reflection) and scaled. Exactly 3 maps are the true trajectories of the 3 drives; the other 5 are distractors, including mirrored and proportion-warped versions with the same turn sequence.

Match each drive to its map.

- Input video: `/workspace/input.mp4`
- Candidate maps: `/workspace/map_01.png` .. `/workspace/map_08.png`
- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "matches": {
    "drive_01": { "map_id": "<map_XX>" },
    "drive_02": { "map_id": "<map_XX>" },
    "drive_03": { "map_id": "<map_XX>" }
  }
}
```

The 3 `map_id` values must be distinct. Reward is 1 only if all 3 drives are matched correctly.
