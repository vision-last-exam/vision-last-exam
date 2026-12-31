## Task

By measuring the precise horizontal oscillation frequency of the shake table and resonant roof-drift amplification across all **7 runs**:
1. **`ascending_frequency_order`**: Sort all 7 run IDs (`1` through `7`) in strictly **ascending order of excitation frequency** (lowest Hz first, highest Hz last).
2. **`run_frequencies_hz`**: Report the precise dominant horizontal excitation frequency (in Hz, to 2 decimal places) of each of the 7 runs (`"1"` through `"7"`).
3. **`resonance_runs`**: Identify which run ID (`1`–`7`) corresponds to the peak fundamental resonance of `"tall_right"`, `"medium_center"`, and `"short_left"`.

## Inputs

You are given a silent structural-dynamics laboratory video (`/workspace/input.mp4`, `640 × 480`, 30 fps) containing **7 shuffled 4-second excitation runs** (`Run 1` through `Run 7`) of three single-degree-of-freedom (SDOF) steel-frame model buildings mounted side-by-side on the same horizontal harmonic shake table:
- `"short_left"`: the shortest building frame on the left (highest natural frequency),
- `"medium_center"`: the intermediate-height building frame in the center,
- `"tall_right"`: the tallest building frame on the right (lowest natural frequency).

| Run ID | Active Test Window |
|---|---|
| Run 1 | `0.80 s – 4.80 s` |
| Run 2 | `5.60 s – 9.60 s` |
| Run 3 | `10.40 s – 14.40 s` |
| Run 4 | `15.20 s – 19.20 s` |
| Run 5 | `20.00 s – 24.00 s` |
| Run 6 | `24.80 s – 28.80 s` |
| Run 7 | `29.60 s – 33.60 s` |

## Requirements

Each run applies a distinct horizontal harmonic excitation frequency (all below the 15 Hz Nyquist limit of the 30 fps video). Because total visual motion amplitude peaks separately at each building's fundamental resonance and drops sharply between resonances, naive frame-difference magnitude is non-monotonic with excitation frequency.

## Output Format

Write your final answer to `/workspace/answer.json` using the exact JSON schema below (illustrative placeholder values only):

```json
{
  "ascending_frequency_order": [1, 2, 3, 4, 5, 6, 7],
  "run_frequencies_hz": {
    "1": 2.00,
    "2": 3.00,
    "3": 4.00,
    "4": 5.00,
    "5": 6.00,
    "6": 7.00,
    "7": 8.00
  },
  "resonance_runs": {
    "tall_right": 1,
    "medium_center": 2,
    "short_left": 3
  }
}
```

## Scoring

To pass (`reward = 1.0`), ALL three criteria must hold simultaneously:
- `ascending_frequency_order` is the exact 7/7 permutation;
- Every run's `run_frequencies_hz` is within `±0.20 Hz` of ground truth;
- All three `resonance_runs` (`tall_right`, `medium_center`, `short_left`) match exactly.
