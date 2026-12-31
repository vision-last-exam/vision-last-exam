## Task

Identify the source barrel of each of 64 questioned land impressions on fired 9 mm bullets.

## Inputs

The silent video `/workspace/inspection_reel.mp4` contains 112 consecutive one-second microscope views at 18 frames per second.
Each view shows a stationary patch of a different land impression under 18 unordered flashes of unknown direction, elevation and intensity.
The exposures simulate oblique lighting and surface contamination on confocal measurements of real bullets.
The field of view and stage orientation can vary. All ten barrels were consecutively rifled and belong to the same model.

## Requirements

The first 48 views are references. In order, barrels `A` through `H` each have six consecutive views from one test bullet.
The remaining 64 views are the questioned impressions, in order from `Q01` through `Q64`. They come from other bullets.
For example, `Q01` occupies frames 864 through 881 inclusive, counting from frame zero.
For each question, report the corresponding reference barrel or `OUT` if it was fired through either of the two barrels absent from the references.

## Output Format

Write a JSON object to `/workspace/answer.json` with the single field `assignments`.
Include each key from `Q01` through `Q64` exactly once. The only allowed values are the strings `A` through `H` and `OUT`.
A partial example illustrates the format.

```json
{"assignments": {"Q01": "A", "Q02": "OUT"}}
```

## Scoring

All 64 labels must be correct for reward 1. Any other result scores 0.
