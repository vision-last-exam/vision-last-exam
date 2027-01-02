You are given a silent optical-tactile video at `/workspace/input.mp4` (`640×520`, `30 fps`, `450` frames = `15.00 s`, `0` audio streams).

The upper `640×480` region records the internal camera view of a single **GelSight Mini** vision-based tactile sensor (`9×7` black tracking marker array embedded in a reflective elastomer gel under tri-color RGB photometric-stereo LED illumination) during real physical contact trials, synchronized to a calibrated **ATI 6-axis industrial Force/Torque transducer**. The lower `40 px` strip displays only the clip ID (`CAL_00`..`CAL_02`, `CLIP_01`..`CLIP_05`), local frame index, and global frame index.

**Clip Layout and Calibration Anchors (all from the same GelSight Mini sensor pad):**

| Clip ID | Global Frames | Duration (`s`) | Role | Peak Compressive Normal Force $F_{n,\text{peak}} = \max(-F_z)$ |
| :---: | :---: | :---: | :--- | :---: |
| `CAL_00` | `0 – 29` | `1.00` | Unloaded rest baseline | `0.00 N` (no contact) |
| `CAL_01` | `30 – 89` | `2.00` | Calibration reference 1 | `5.12 N` |
| `CAL_02` | `90 – 149` | `2.00` | Calibration reference 2 | `26.65 N` |
| `CLIP_01` | `150 – 209` | `2.00` | Unseen test contact 1 | *to predict* |
| `CLIP_02` | `210 – 269` | `2.00` | Unseen test contact 2 | *to predict* |
| `CLIP_03` | `270 – 329` | `2.00` | Unseen test contact 3 | *to predict* |
| `CLIP_04` | `330 – 389` | `2.00` | Unseen test contact 4 | *to predict* |
| `CLIP_05` | `390 – 449` | `2.00` | Unseen test contact 5 | *to predict* |

For the **5 unseen test contact clips (`CLIP_01` through `CLIP_05`)**, recover:
1. `ascending_normal_force_order`: the exact permutation of `["CLIP_01", ..., "CLIP_05"]` sorted from **lowest to highest** peak compressive normal force $F_{n,\text{peak}}$ (`N`), AND
2. `peak_normal_forces_n`: a JSON object mapping each clip ID (`"CLIP_01"` through `"CLIP_05"`) to its calibrated peak compressive normal force $F_{n,\text{peak}}$ in Newtons (`N`).

Write your final answer to `/workspace/answer.json` using the exact JSON schema below (synthetic placeholders shown):

```json
{
  "ascending_normal_force_order": [
    "<clip_rank_1>",
    "<clip_rank_2>",
    "<clip_rank_3>",
    "<clip_rank_4>",
    "<clip_rank_5>"
  ],
  "peak_normal_forces_n": {
    "CLIP_01": 10.00,
    "CLIP_02": 10.00,
    "CLIP_03": 10.00,
    "CLIP_04": 10.00,
    "CLIP_05": 10.00
  }
}
```

Requirements and Pass Rule:
- Binary pass/fail (`1` or `0`): reward is `1` if and only if ALL of the following hold simultaneously:
  1. `ascending_normal_force_order` matches the true strictly ascending peak normal-force ranking on all `5/5` positions,
  2. Mean Relative Error (`MRE`) across all 5 predicted `peak_normal_forces_n` values `<= 10%` (`0.10`), AND
  3. All `5/5` clips satisfy `relative_error <= 20%` (`0.20`) OR `abs_error <= 2.00 N`.
- Extra, missing, duplicate, or non-finite (`NaN`/`Infinity`) JSON keys or values receive reward `0`.
- Detailed diagnostics are written to `/logs/verifier/report.json`.
