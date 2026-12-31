## Task

The footage stops before unfolding. Reconstruct the single design on the retained paper, ignoring offcuts. Use a short English noun or noun phrase for each feature, such as the name of a part of the motif, not a description of the tool. Express the cutting evidence through the feature fields below.

## Inputs

Use only the silent video at `/workspace/input.mp4`.

## Requirements

- `motif` names the repeated subject and the part of it that is depicted. `copies` counts complete instances. `layout` is one of `radial`, `grid`, `linear`, `irregular`.
- `inward` names the most prominent feature toward the center of the sheet. `outward` names the main projecting feature at the outer edge.
- `center` is `solid` or `open`. `joined_at_center` indicates whether all units connect through the central paper. `pieces` counts physically separate finished pieces.
- `round_holes`, `oval_holes` and `crescent_holes` count internal features of those shapes across all instances. Exclude spaces between instances and openings to the exterior.
- `punch_feature`, `fold_feature` and `branch_feature` name the finished detail produced by the round punch, one of the paired cuts along a fold, and the branching cuts at the wide end, respectively. For the fold give just one feature.

## Output Format

Write a single UTF-8 JSON object to `/workspace/answer.json` with exactly these fields:

- `motif` (string)
- `copies` (nonnegative integer)
- `layout` (string)
- `inward` (string)
- `outward` (string)
- `center` (string)
- `joined_at_center` (boolean)
- `pieces` (nonnegative integer)
- `round_holes` (nonnegative integer)
- `oval_holes` (nonnegative integer)
- `crescent_holes` (nonnegative integer)
- `punch_feature` (string)
- `fold_feature` (string)
- `branch_feature` (string)

Use short labels in the singular or plural as appropriate. Case, repeated whitespace, hyphens and underscores are normalized in label values. Use JSON booleans and integers for non-text fields. Do not include prose, alternative guesses or additional keys.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "motif": "<string>",
  "copies": <int>,
  "layout": "<radial|grid|linear|irregular>",
  "inward": "<string>",
  "outward": "<string>",
  "center": "<solid|open>",
  "joined_at_center": <boolean>,
  "pieces": <int>,
  "round_holes": <int>,
  "oval_holes": <int>,
  "crescent_holes": <int>,
  "punch_feature": "<string>",
  "fold_feature": "<string>",
  "branch_feature": "<string>"
}
```

## Scoring

Every field must match for a reward of 1. Partial matches earn 0.
