You are given 32 synchronized-camera silent video clips from 16 distinct real-world execution episodes of the same humanoid robot performing the exact same pink-plate transfer in the same kitchen workspace (grasping the pink plate from the stainless-steel sink with its right dexterous hand, lifting it, and transferring it to the open dishwasher rack).

Every clip is aligned to the plate-grasp onset (`t_grasp ≈ 0.5 s`) and is exactly `4.0 s` long (`40` frames at `10 fps`, `480×360`, silent):

- **Head-camera clips (16 files):** `/workspace/head/head_01.mp4` through `/workspace/head/head_16.mp4` (left stereo head camera looking down at the sink, dishwasher, and right arm).
- **Right-wrist-camera clips (16 files):** `/workspace/wrist/wrist_01.mp4` through `/workspace/wrist/wrist_16.mp4` (camera mounted on the robot's right wrist in an identical mount configuration across all 16 episodes).

Each `head_XX.mp4` was recorded simultaneously (frame-aligned from `t = 0.0 s` to `t = 4.0 s`) with exactly one `wrist_YY.mp4`. Both directories have been independently shuffled and anonymized.

Determine the exact 1-to-1 bijection matching every head clip (`"head_01"` through `"head_16"`) to its simultaneously recorded wrist clip (`"wrist_01"` through `"wrist_16"`).

Write your final answer to `/workspace/answer.json` using the exact JSON schema below:

```json
{
  "matches": {
    "head_01": "<wrist_XX>",
    "head_02": "<wrist_XX>",
    "head_03": "<wrist_XX>",
    "head_04": "<wrist_XX>",
    "head_05": "<wrist_XX>",
    "head_06": "<wrist_XX>",
    "head_07": "<wrist_XX>",
    "head_08": "<wrist_XX>",
    "head_09": "<wrist_XX>",
    "head_10": "<wrist_XX>",
    "head_11": "<wrist_XX>",
    "head_12": "<wrist_XX>",
    "head_13": "<wrist_XX>",
    "head_14": "<wrist_XX>",
    "head_15": "<wrist_XX>",
    "head_16": "<wrist_XX>"
  }
}
```

Requirements and grading rules:

- The top-level JSON object must contain only the `"matches"` key, mapping all 16 keys `"head_01"` through `"head_16"` to a permutation of `"wrist_01"` through `"wrist_16"` (each wrist ID used exactly once; no missing, extra, or duplicate keys).
- Strict binary pass/fail (`{0, 1}`): reward is `1` if and only if **all 16 out of 16** head-to-wrist pairings exactly match ground truth; otherwise reward is `0`.
- Per-clip match count (`matched / 16`) is logged in `/logs/verifier/report.json`.
