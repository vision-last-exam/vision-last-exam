You are given a continuous 30-second video with synchronized 48 kHz audio (`/workspace/input.mp4`) showing **two conspecific black crows** perched side-by-side on a metal beam outdoors:
- `"left"`: the crow perched on the **left** side of the frame (lower on the tilted beam).
- `"right"`: the crow perched on the **right** side of the frame (higher on the tilted beam).

Throughout the clip, the two birds vocalize intermittently (along with ambient background wind and occasional head-bobbing or silent bill movements). Because both birds belong to the same species and share similar vocal acoustics, audio alone cannot distinguish which individual produced a given call, while silent head/beak movements create visual distractors.

For each of the **12 specified vocalization events** listed below, bind the acoustic call in the given time window to the exact vocalizing individual (`"left"` or `"right"`):

| Call ID | Peak Timestamp | Search Window |
|---:|---|---|
| 1 | `1.00 s` | `[0.65 s, 1.35 s]` |
| 2 | `3.29 s` | `[2.94 s, 3.64 s]` |
| 3 | `5.28 s` | `[4.93 s, 5.63 s]` |
| 4 | `8.38 s` | `[8.03 s, 8.73 s]` |
| 5 | `10.07 s` | `[9.72 s, 10.42 s]` |
| 6 | `11.16 s` | `[10.81 s, 11.51 s]` |
| 7 | `13.83 s` | `[13.48 s, 14.18 s]` |
| 8 | `17.04 s` | `[16.69 s, 17.39 s]` |
| 9 | `19.31 s` | `[18.96 s, 19.66 s]` |
| 10 | `20.13 s` | `[19.78 s, 20.48 s]` |
| 11 | `22.35 s` | `[22.00 s, 22.70 s]` |
| 12 | `26.41 s` | `[26.06 s, 26.76 s]` |

Write your final answer to `/workspace/answer.json` using the exact JSON schema below:

```json
{
  "calls": [
    {"call_id": 1, "caller": "left"},
    {"call_id": 2, "caller": "right"}
  ]
}
```

Provide exactly one entry per call, using each integer `call_id` from 1 through 12 exactly once (as a JSON integer, not a string, boolean, or a number written with a decimal point or exponent), in any order. Each `"caller"` must be a string equal to `"left"` or `"right"`.

Requirements:
- Exact match across all **12 / 12** calls is required for `reward = 1.0`; any error yields `reward = 0.0`.
