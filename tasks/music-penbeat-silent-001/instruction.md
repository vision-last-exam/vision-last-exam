## Task

Watch /workspace/input.mp4. Transcribe the complete sequence of percussive pen strikes using only the silent video. Do not use external media or look up the recording.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

For each strike record [frame, side, type].

- frame is the zero-based index of the first visible contact of the downstroke (50 fps, frames 0 through 449). If contact falls between frames, use the nearest frame at the bottom of the stroke. Follow the motion before and after it.
- side identifies the moving hand by its entry side in the image. L means screen left and R means screen right, even if the pen moves to the center.
- type is one of the following, in priority order.
  - paired — the moving pen comes down at the other pen while that pen is held flat on the table. The two shafts appear together at the landing. You need not infer which surface was struck first.
  - flat — the pen comes down broadside, with the shaft nearly parallel to the tabletop along its length. Include setting a pen down with a strike.
  - end — the pen is tilted and taps the tabletop with one end, with the rear part still elevated. Either end qualifies.

Count another hit only after a visible lift and a new downstroke. Do not count a stationary supporting pen, a finger touching the table, a pass above the table, or vibration during a sustained contact. Use the motion of the whole pen to resolve a blurred landing.

## Output Format

Write exactly one JSON object to /workspace/answer.json with the single key "hits". Give a strictly chronological list, one entry per event, with integer frame numbers and the exact labels above. An illustrative format with fictional values is

```json
{"hits":[[12,"R","end"],[21,"L","paired"]]}
```

## Scoring

The score is 1 only if every strike is present in order, with no extras, the correct side and contact class, and an absolute timing error of at most one frame per strike. For pre-annotated ambiguous views of the shaft, either end or flat is accepted. Submit exactly one type for every strike. Otherwise the score is 0.
