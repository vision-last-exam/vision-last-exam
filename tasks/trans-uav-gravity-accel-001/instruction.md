## Task

For each of the 10 clips, estimate the UAV's **95th-percentile 3D horizontal linear acceleration magnitude** $a_{h,95}$ (in `m/s²`) over that `4.50 s` clip.

## Inputs

You are given a silent monochrome onboard video at `/workspace/input.mp4` (`720×448`, `20 fps`, `45.0 s`, `0` audio streams).

The video consists of **10 consecutive, non-overlapping `4.50 s` flight clips** (`CLIP_01` through `CLIP_10`, `90` frames each, contiguous from `t = 0.0 s` to `t = 45.0 s`) recorded from a rigidly mounted forward-looking global-shutter pinhole camera on an indoor multirotor UAV flying across two rectangular laboratory rooms:
- Frames have been undistorted to an ideal **square-pixel pinhole** model (`fx = fy`, principal point at image center `(360, 224)`).
- The camera optical axis is rigidly pitched **`20.5°` downward** relative to the airframe's level thrust plane (zero roll offset).
- **No camera focal length, no room dimensions, no stereo pair, and no IMU/telemetry** are provided.
- Standard gravitational acceleration is `g = 9.81 m/s²`.

**Clip Windows in `/workspace/input.mp4`:**

| Clip | Time Window (`s`) | Frame Range |
| :---: | :---: | :---: |
| `CLIP_01` | `0.0 – 4.5` | `0 – 89` |
| `CLIP_02` | `4.5 – 9.0` | `90 – 179` |
| `CLIP_03` | `9.0 – 13.5` | `180 – 269` |
| `CLIP_04` | `13.5 – 18.0` | `270 – 359` |
| `CLIP_05` | `18.0 – 22.5` | `360 – 449` |
| `CLIP_06` | `22.5 – 27.0` | `450 – 539` |
| `CLIP_07` | `27.0 – 31.5` | `540 – 629` |
| `CLIP_08` | `31.5 – 36.0` | `630 – 719` |
| `CLIP_09` | `36.0 – 40.5` | `720 – 809` |
| `CLIP_10` | `40.5 – 45.0` | `810 – 899` |

## Requirements

Report one estimate per clip.

## Output Format

Write your final answer to `/workspace/answer.json` as a JSON object mapping each clip ID (`"1"` through `"10"`, or `"CLIP_01"` through `"CLIP_10"`) to its predicted $a_{h,95}$ in `m/s²`:

```json
{
  "accelerations_m_s2": {
    "1": 2.50,
    "2": 2.50,
    "3": 2.50,
    "4": 2.50,
    "5": 2.50,
    "6": 2.50,
    "7": 2.50,
    "8": 2.50,
    "9": 2.50,
    "10": 2.50
  }
}
```

## Scoring

- Binary pass/fail (`1` or `0`): reward is `1` if and only if:
  1. Mean Relative Error (`MRE`) across all 10 clips `<= 15%`, AND
  2. All `10/10` clips satisfy `relative_error <= 20%` OR `abs_error <= 0.35 m/s²`, AND
  3. Spearman rank correlation `rho >= 0.90`.
- Continuous diagnostics (`mre_pct`, `mae_m_s2`, `spearman_rho`, `clips_within_tol`, `per_clip`) are written to `/logs/verifier/report.json`.
