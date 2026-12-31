## Task

Sort all **8 samples** (`1` through `8`) in strictly **ascending order of applied bending load** (from lowest stress/load first to highest stress/load last).

## Inputs

You are given a silent polariscope laboratory video (`/workspace/input.mp4`, `800 × 360`, 30 fps) containing **8 shuffled macro video samples** (`Sample 1` through `Sample 8`) of the exact same V-notched transparent polycarbonate bending specimen observed under crossed polarizers at **8 strictly increasing applied bending loads**.

Count decoded frames from zero at the start of the file, including title cards in the count. The table lists only the footage between cards. Frame ranges include both endpoints. Video times are truncated to milliseconds and exclude the end time.

| Sample | Video frames | Video interval (s) |
| --- | ---: | --- |
| 1 | 24–50 | `[0.800, 1.700)` |
| 2 | 75–101 | `[2.500, 3.400)` |
| 3 | 126–153 | `[4.200, 5.133)` |
| 4 | 178–205 | `[5.933, 6.866)` |
| 5 | 230–256 | `[7.666, 8.566)` |
| 6 | 281–307 | `[9.366, 10.266)` |
| 7 | 332–359 | `[11.066, 12.000)` |
| 8 | 384–410 | `[12.800, 13.700)` |

## Requirements

Because birefringent optical retardation $\delta \propto (\sigma_1 - \sigma_2) h$ cycles periodically through the Michel-Lévy rainbow color sequence (zero-order dark -> first-order yellow/magenta/blue -> second-order -> third-order -> higher-order washed pink/green bands), global image brightness, mean saturation, and average hue are non-monotonic with applied load. Accurate ordering requires counting isochromatic fringe orders radiating outward from the V-notch stress concentration and tracking fringe spacing compression across the beam depth.

## Output Format

Write your final answer to `/workspace/answer.json` using the exact JSON schema below (illustrative placeholder example only):

```json
{
  "ascending_load_order": [1, 2, 3, 4, 5, 6, 7, 8]
}
```

Provide a permutation of integers `1` through `8`, ordered from lowest applied load to highest applied load.

## Scoring

- Exact permutation match across all **8 / 8** positions is required for `reward = 1.0` (`1 / 40,320` chance); otherwise `reward = 0.0`.
