## Task

Compare the pre-disaster and post-disaster physical condition of each marked building—accounting for satellite off-nadir angle, illumination shifts, vegetation/flooding changes, roof integrity, wall collapse, and debris fields—and classify its damage severity using the **4-level FEMA / xBD ordinal damage scale**:

- `"no-damage"` — undisturbed structure; no sign of flood inundation, roof/wall damage, or debris impact.
- `"minor-damage"` — partial roof shingle/cladding damage, surrounding floodwater/ash/debris touching the structure, or minor exterior distortion with the primary structure standing intact.
- `"major-damage"` — severe structural compromise (partial roof/wall collapse, heavy flood submersion, or major structural displacement).
- `"destroyed"` — total structural collapse, washed away, burned out, or reduced to rubble/bare foundation.

## Inputs

You are given **12 pairs of pre-disaster and post-disaster high-resolution satellite imagery crops** (`/workspace/bldg_01_pre.png` & `bldg_01_post.png` through `bldg_12_pre.png` & `bldg_12_post.png`, each `320×320`). In every pair, the target structure to assess is marked with a thin cyan bounding box in both the pre-disaster and post-disaster frames.

## Requirements

The 12 buildings are balanced across the 4 grades (3 buildings per grade).

## Output Format

Write `/workspace/answer.json` with the exact schema:

```json
{
  "damage_grades": {
    "bldg_01": "<damage_grade>",
    "bldg_02": "<damage_grade>",
    "...": "...",
    "bldg_12": "<damage_grade>"
  }
}
```

## Scoring

Each grade is mapped to its ordinal index (`no-damage=0`, `minor-damage=1`, `major-damage=2`, `destroyed=3`).
- **Reward = 1** if **all 12/12** buildings match the exact ground-truth FEMA damage grade.
- **Reward = 0** otherwise.
