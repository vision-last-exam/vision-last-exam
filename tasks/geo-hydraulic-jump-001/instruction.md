## Task

For the 7 clips (`1` through `7`), determine:
1. `froude_ascending_order`: the permutation of `[1, 2, 3, 4, 5, 6, 7]` ordered from **lowest to highest** inflow Froude number $\mathrm{Fr}_1$.
2. `estimates`: for each jump `"1"` through `"7"`, your estimated inflow Froude number `froude_number` ($\mathrm{Fr}_1$) and theoretical Bélanger conjugate depth ratio `conjugate_depth_ratio` ($y_2 / y_1$).

## Inputs

You are given `/workspace/input.mp4`, a silent 32-second compilation of **7 numbered laboratory open-channel hydraulic jump clips** (`Jump 1` through `Jump 7`) recorded in glass-walled rectangular hydraulic flumes across flow regimes ranging from low-Froude oscillating jumps ($\mathrm{Fr}_1 \approx 2.7$) to strong high-aeration breaking-roller jumps ($\mathrm{Fr}_1 \approx 10.0$).

## Requirements

In a horizontal smooth rectangular channel, the sequent (conjugate) depth ratio $y_2 / y_1$ across a hydraulic jump is governed by the Bélanger momentum equation:
$$\frac{y_2}{y_1} = \frac{1}{2}\left(\sqrt{1 + 8\,\mathrm{Fr}_1^2} - 1\right), \qquad \mathrm{Fr}_1 = \sqrt{\frac{1}{2}\frac{y_2}{y_1}\left(\frac{y_2}{y_1} + 1\right)}$$

## Output Format

Write a JSON file to `/workspace/answer.json` matching this exact schema:

```json
{
  "froude_ascending_order": [1, 2, 3, 4, 5, 6, 7],
  "estimates": {
    "1": {"froude_number": <number>, "conjugate_depth_ratio": <number>},
    "2": {"froude_number": <number>, "conjugate_depth_ratio": <number>},
    "3": {"froude_number": <number>, "conjugate_depth_ratio": <number>},
    "4": {"froude_number": <number>, "conjugate_depth_ratio": <number>},
    "5": {"froude_number": <number>, "conjugate_depth_ratio": <number>},
    "6": {"froude_number": <number>, "conjugate_depth_ratio": <number>},
    "7": {"froude_number": <number>, "conjugate_depth_ratio": <number>}
  }
}
```

## Scoring

The score is 1 if `froude_ascending_order` is exactly right and the median relative error over the seven jumps is at most 25% for `froude_number` and at most 25% for `conjugate_depth_ratio`. Both limits are inclusive. Otherwise the score is 0.
