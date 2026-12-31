## Task

Classify each query specimen (`q_01` through `q_09`) into its corresponding species group (`"A"`, `"B"`, or `"C"`).

## Inputs

You are given microscopic specimen photographs of three closely related, morphologically cryptic insect species belonging to the same genus, anonymized as `A`, `B`, and `C`. Four labeled reference specimens are provided for each species, along with nine unlabeled query specimens.

- Labeled reference images:
  - Group A: `/workspace/reference/A_1.jpg` through `/workspace/reference/A_4.jpg`
  - Group B: `/workspace/reference/B_1.jpg` through `/workspace/reference/B_4.jpg`
  - Group C: `/workspace/reference/C_1.jpg` through `/workspace/reference/C_4.jpg`
- Unlabeled query images: `/workspace/queries/q_01.jpg` through `/workspace/queries/q_09.jpg`

## Requirements

Assign one species group to each query specimen.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "predictions": {
    "q_01": "<A|B|C>",
    "q_02": "<A|B|C>",
    "q_03": "<A|B|C>",
    "q_04": "<A|B|C>",
    "q_05": "<A|B|C>",
    "q_06": "<A|B|C>",
    "q_07": "<A|B|C>",
    "q_08": "<A|B|C>",
    "q_09": "<A|B|C>"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
