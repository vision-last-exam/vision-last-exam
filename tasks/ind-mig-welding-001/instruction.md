## Task

By jointly analyzing the arc plasma geometry/spatter ejections and the temporal regularity & acoustic transient spectrum of each weld, classify all **8 clips** into `"too_high_voltage"`, `"optimal_voltage"`, or `"too_low_voltage"`.

## Inputs

You are given an industrial GMAW (MIG) welding inspection video with synchronized 48 kHz RMS-normalized audio (`/workspace/input.mp4`, `760 × 400`, 30 fps) containing **8 shuffled live welding arc clips** (`Weld 1` through `Weld 8`) recorded through a dark welding filter at constant wire-feed speed (`~375 ipm / ~172–180 A`) on mild steel. The digital welder voltage/amperage readout has been cropped out completely.

Count decoded frames from zero at the start of the file, including title cards in the count. The table lists only the footage between cards. Frame ranges include both endpoints. Video times are truncated to milliseconds and exclude the end time. Use the original stream timestamps for audio and video alignment.

| Weld | Video frames | Video interval (s) |
| --- | ---: | --- |
| 1 | 26–91 | `[0.866, 3.066)` |
| 2 | 117–182 | `[3.900, 6.100)` |
| 3 | 208–273 | `[6.933, 9.133)` |
| 4 | 299–364 | `[9.966, 12.166)` |
| 5 | 390–455 | `[13.000, 15.200)` |
| 6 | 481–546 | `[16.033, 18.233)` |
| 7 | 572–637 | `[19.066, 21.266)` |
| 8 | 663–728 | `[22.100, 24.300)` |

## Requirements

Each clip operates in one of **three instrumented arc-voltage regimes**:
- `"too_high_voltage"` (`~25.2–25.5 V`): excessively high voltage — tall/wide diffuse globular-spray arc cone, hiss/irregular long-arc crackling with minimal stubbing;
- `"optimal_voltage"` (`~20.7–21.0 V`): recommended short-circuit transfer voltage — compact steady arc plasma with uniform, dense, rhythmic high-rate short-circuit crackling ("steady frying bacon" acoustic texture);
- `"too_low_voltage"` (`~16.7 V`): excessively low voltage — wire stubbing into the puddle, violent sporadic popping/banging transients, and long bright radial spatter streaks ejecting across the frame.

## Output Format

Write your final answer to `/workspace/answer.json` using the exact JSON schema below:

```json
{
  "welds": [
    {"weld_id": 1, "regime": "<too_high_voltage|optimal_voltage|too_low_voltage>"},
    {"weld_id": 2, "regime": "<too_high_voltage|optimal_voltage|too_low_voltage>"}
  ]
}
```

Provide all 8 entries (`weld_id` 1 through 8), each with `"regime"` equal to `"too_high_voltage"`, `"optimal_voltage"`, or `"too_low_voltage"`.

## Scoring

- Exact match across all **8 / 8** welding clips is required for `reward = 1.0` (`1 / 6,561` chance); otherwise `reward = 0.0`.
