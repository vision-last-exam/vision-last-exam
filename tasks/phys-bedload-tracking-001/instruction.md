# Dense Multi-Particle Bedload Transport Identity Tracking

You are given two silent laboratory hydraulic-flume videos (`/workspace/clip_a.mp4` and `/workspace/clip_b.mp4`, each 121 frames at 25 fps, resolution `1020x100` px) recording real bimodal glass-bead sediment transport under turbulent right-to-left water flow. Visually identical 5 mm transparent glass spheres roll, saltate, collide, partially bury into a moving bed of 1.5 mm beads, and leapfrog over one another throughout each sequence.

## Provided Files
- `/workspace/clip_a.mp4`: 121-frame experimental flume video (frames `0` through `120`).
- `/workspace/clip_b.mp4`: 121-frame experimental flume video (frames `0` through `120`, disjoint in time from `clip_a.mp4`).
- `/workspace/beads.json`: For each clip (`clip_a` and `clip_b`), exact `(x, y)` pixel centers (`x` rightwards from 0, `y` downwards from 0) of **10 continuously visible 5 mm transparent glass spheres** at `start_frame = 0` (`S01` through `S10`, ordered left-to-right) and the exact `(x, y)` pixel centers of those **exact same 10 spheres** at `end_frame = 120` (`E01` through `E10`, randomly shuffled).

## Task
Track each of the 10 marked spheres `S01`–`S10` continuously from frame `0` to frame `120` in both `clip_a.mp4` and `clip_b.mp4`, maintaining zero identity swaps through dense collisions, bed burial, and saltating overtakings, and map every starting sphere ID (`S01`–`S10`) to its exact ending sphere ID (`E01`–`E10`). Within each clip, the mapping is a strict 1-to-1 bijection.

Write your final answer as valid JSON to `/workspace/answer.json` using the exact schema below (placeholder values shown):

```json
{
  "matches": {
    "clip_a": {
      "S01": "E01",
      "S02": "E02",
      "...": "...",
      "S10": "E10"
    },
    "clip_b": {
      "S01": "E01",
      "S02": "E02",
      "...": "...",
      "S10": "E10"
    }
  }
}
```

## Format & Evaluation Requirements
- The root JSON object must contain only the key `"matches"`, mapping to an object with exact keys `"clip_a"` and `"clip_b"`.
- Each clip object must contain exact keys `"S01"` through `"S10"` mapped bijectively (each value used exactly once) to `"E01"` through `"E10"`.
- Scoring is strict binary pass/fail (`1` if and only if all 20 start-to-end sphere identities across both clips match the ground truth; `0` otherwise).
