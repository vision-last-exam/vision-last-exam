## Task

For each case, identify the aerodynamic configuration and flow state of the hidden upstream airfoil from the following five labels:

- `zero_lift_plain`: plain airfoil (trailing-edge flap retracted) at zero-lift attitude
- `zero_lift_flap`: airfoil with trailing-edge flap deflected, pitched to zero-lift attitude
- `attached_lift_plain`: plain airfoil (trailing-edge flap retracted) at moderate positive angle of attack before stall
- `high_lift_flap`: airfoil with trailing-edge flap deflected at positive angle of attack before stall
- `stalled_plain`: plain airfoil pitched past stall

## Inputs

The video shows six wind-tunnel smoke-streamline clips (`Case 1` through `Case 6`) with airflow moving from left to right. In every case, the entire upstream region containing the airfoil is covered by a black mask on the left, leaving only the downstream wake visible on the right.

- Input video: `/workspace/input.mp4`

## Requirements

Labels may be used zero, one, or multiple times across the six cases.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "cases": {
    "1": "<label>",
    "2": "<label>",
    "3": "<label>",
    "4": "<label>",
    "5": "<label>",
    "6": "<label>"
  }
}
```

Example format:

```json
{
  "cases": {
    "1": "zero_lift_plain",
    "2": "attached_lift_plain",
    "3": "high_lift_flap",
    "4": "stalled_plain",
    "5": "zero_lift_flap",
    "6": "attached_lift_plain"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
