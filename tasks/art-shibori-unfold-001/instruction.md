## Task

For each clip, mentally trace the fold/roll symmetry, resist-clamp boundaries, and dye-contact edges, vertices, or faces to predict the global unfolded indigo-and-white pattern, and match each video clip to its unique resulting swatch image.

## Inputs

Each of the 10 silent videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`) shows a craftsperson preparing and indigo-dyeing an identical standard rectangular white cotton cloth (Japanese *tenugui*) using resist-folding or rolling techniques (*itajime* / *sekka* / roll *shibori*). Every clip shows the cloth's folded or rolled geometry (including pleats or spiral layers), any clamping boards or bindings, and the exact dye-application step (immersion orientation, depth, multi-side flipping, or edge brushing), and is truncated strictly before unclamping, rinsing, or unfolding.

The 10 images (`/workspace/swatch_A.jpg` through `/workspace/swatch_J.jpg`) show interior fabric crops of the 10 resulting unfolded indigo-and-white dyed cloths in shuffled order. Every clip corresponds to exactly one unique swatch image (a strict 1-to-1 bijection).

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Target swatches: `/workspace/swatch_A.jpg` through `/workspace/swatch_J.jpg`

## Requirements

Return one match per video clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<swatch_A..swatch_J>",
    "clip_02": "<swatch_A..swatch_J>",
    "clip_03": "<swatch_A..swatch_J>",
    "clip_04": "<swatch_A..swatch_J>",
    "clip_05": "<swatch_A..swatch_J>",
    "clip_06": "<swatch_A..swatch_J>",
    "clip_07": "<swatch_A..swatch_J>",
    "clip_08": "<swatch_A..swatch_J>",
    "clip_09": "<swatch_A..swatch_J>",
    "clip_10": "<swatch_A..swatch_J>"
  }
}
```

## Scoring

- The top-level JSON object must contain only the key `"matches"`, mapping the exact key set `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact canonical swatch IDs `swatch_A` through `swatch_J`.
- The assignment must be a strict 1-to-1 bijection (each of `swatch_A` through `swatch_J` used exactly once; duplicate assignments receive `0`).
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`) and non-string or whitespace-padded values are rejected.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clip-to-swatch matches equal ground truth; otherwise `0`.
