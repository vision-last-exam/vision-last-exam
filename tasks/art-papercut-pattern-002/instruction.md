## Task

The clip starts with a circular sheet. Predict the complete design after unfolding the retained paper. Describe the two main motifs, how they alternate or align, and which cuts form their features. Ignore scraps. Orientations are relative to the center, so rotating or turning over the paper makes no difference.

## Inputs

Use only the silent video at `/workspace/input.mp4`.

## Requirements

- `inner_motif` names the central subject. `inner_lobes` counts its main repeated lobes, ignoring interior decorative slits or outlines.
- `outer_motif` names one complete subject at the rim. `outer_count` counts those subjects.
- `alignment` is `aligned` if the rim motifs lie on the axes of the main lobes, `between` if they lie in the intervening directions, or `irregular` otherwise.
- `join` names the part of a rim subject that touches the adjacent main lobes, or `none` if detached. `pieces` counts physically independent finished pieces.
- `wide_end` and `inner_arc` name the parts of the finished design formed by the wide-end profile and the inner curved cut, respectively.

Use short English nouns or noun phrases for subjects and parts, one per field.

## Output Format

Write a single UTF-8 JSON object to `/workspace/answer.json` with exactly these fields:

- `inner_motif` (string)
- `outer_motif` (string)
- `inner_lobes` (nonnegative integer)
- `outer_count` (nonnegative integer)
- `alignment` (string)
- `join` (string)
- `pieces` (nonnegative integer)
- `wide_end` (string)
- `inner_arc` (string)

Use short labels in the singular or plural as appropriate. Case, repeated whitespace, hyphens and underscores are normalized in label values. Use JSON booleans and integers for non-text fields. Do not include prose, alternative guesses or additional keys.

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "inner_motif": "<string>",
  "outer_motif": "<string>",
  "inner_lobes": <int>,
  "outer_count": <int>,
  "alignment": "<string>",
  "join": "<string>",
  "pieces": <int>,
  "wide_end": "<string>",
  "inner_arc": "<string>"
}
```

## Scoring

Every field must match for a reward of 1. Partial matches earn 0.
