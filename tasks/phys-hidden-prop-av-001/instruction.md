## Task

Using both the visual vessel geometry/height and the synchronized `48 kHz` pouring acoustics, rank all 7 clips (`Clip 1` through `Clip 7`) in **strictly ascending order of liquid fill fraction $\alpha$ (percentage of vessel height filled with water) at the end of each clip** — from the **least full (lowest fill percentage)** to the **most full (highest fill percentage)**.

## Inputs

You are given a synchronized audio-visual video at `/workspace/input.mp4` (`270×480`, nominally 30 fps, `22.4 s`, native `48,000 Hz` mono audio).

The video contains **7 shuffled mid-pour excerpts** (`Clip 1` through `Clip 7`), each about 2.4 s long and preceded by a dark title card. Each clip is taken from an independent trial pouring room-temperature water at constant flow rate into one of three completely **opaque** vessels resting on the same kitchen countertop:
- an opaque cylindrical ceramic mug (`height = 10.2 cm`, open top),
- an opaque semi-conical paperboard cup (`height = 11.0 cm`, open top),
- an opaque stainless-steel bottleneck water bottle (`total height = 24.0 cm`, body height `20.5 cm`, narrow neck).

Count decoded frames from zero at the start of the file, including title cards in the count. The table lists only the footage between cards. Frame ranges include both endpoints. Video times are truncated to milliseconds and exclude the end time. Use the original stream timestamps for audio and video alignment. The video has two gaps in its nominal 30 fps cadence, just before clips 5 and 7. Count frames in presentation order without resampling.

| Clip | Video frames | Video interval (s) |
| --- | ---: | --- |
| 1 | 24–95 | `[0.800, 3.200)` |
| 2 | 120–191 | `[4.000, 6.400)` |
| 3 | 216–287 | `[7.200, 9.600)` |
| 4 | 312–383 | `[10.400, 12.800)` |
| 5 | 408–478 | `[13.633, 16.000)` |
| 6 | 503–574 | `[16.800, 19.200)` |
| 7 | 599–669 | `[20.033, 22.400)` |

## Requirements

Because every vessel is opaque, the liquid surface is completely invisible; every clip begins mid-pour and ends before the water reaches the rim.

## Output Format

Write your final answer to `/workspace/answer.json` as a JSON object with a single key `"ascending_fill_fraction_order"` containing a permutation of all 7 clip labels:

```json
{
  "ascending_fill_fraction_order": [
    "Clip 1",
    "Clip 2",
    "Clip 3",
    "Clip 4",
    "Clip 5",
    "Clip 6",
    "Clip 7"
  ]
}
```

## Scoring

- Binary pass/fail (`1` or `0`): reward is `1` if and only if all 7 clips match the exact verified ascending fill-fraction order (`7/7` exact match).
- Continuous diagnostics (`exact_positions`, `kendall_tau`, `spearman_rho`) are recorded in `/logs/verifier/report.json`.
