## Task

Start with one square sheet. Predict the theoretical yield if both cuts go through every layer exactly as demonstrated. At the edit around 74.5 seconds all complete first-round shapes have been unfolded and aligned in one stack. Assume none were added or removed. The second round processes this entire stack.

## Inputs

Use only the silent video at `/workspace/input.mp4`.

## Requirements

Count only intact, physically separate finished shapes, including both the retained inner cutouts and their surrounding frames. Ignore peripheral scrap. A folded outline still connected across its fold counts as one piece when opened. Count each physical product only once.

Use integers to express the derivation and final counts:

- `layers` is the thickness in paper layers where the first shape is cut. `layers_per_shape` counts how many of those layers stay joined in one complete first-round shape.
- `first_round` counts the complete shapes after the first cut and unfolding.
- `products_per_shape` counts final products made from one first-round shape.
- `solid`, `frames` and `total` give final counts of solid cutouts, hollow frames and all finished pieces. Do not add intermediate shapes to the final total.

## Output Format

Write a single UTF-8 JSON object to `/workspace/answer.json` with exactly these fields:

- `layers` (nonnegative integer)
- `layers_per_shape` (nonnegative integer)
- `first_round` (nonnegative integer)
- `products_per_shape` (nonnegative integer)
- `solid` (nonnegative integer)
- `frames` (nonnegative integer)
- `total` (nonnegative integer)

Use JSON integers for all counts. Do not include prose, alternative guesses or additional keys.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "layers": <int>,
  "layers_per_shape": <int>,
  "first_round": <int>,
  "products_per_shape": <int>,
  "solid": <int>,
  "frames": <int>,
  "total": <int>
}
```

## Scoring

Every field must match for a reward of 1. Partial matches earn 0.
