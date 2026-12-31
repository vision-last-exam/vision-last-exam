## Task

Match each crease pattern (`1` through `8`) one-to-one to its corresponding folded model (`A` through `H`).

## Inputs

Each image in `/workspace/crease_patterns/` (`cp_1.png` through `cp_8.png`) shows the flat unfolded square crease pattern of a complex single-sheet origami model. Each image in `/workspace/models/` (`model_A.png` through `model_H.png`) shows one of the 8 corresponding final 3D folded origami models.

- Crease pattern images: `/workspace/crease_patterns/cp_1.png` through `/workspace/crease_patterns/cp_8.png`
- Folded 3D model images: `/workspace/models/model_A.png` through `/workspace/models/model_H.png`

## Requirements

Use each model letter exactly once.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema, where every model letter `A` through `H` is assigned to exactly one crease pattern `1` through `8`:

```json
{
  "matches": {
    "1": "<A|B|C|D|E|F|G|H>",
    "2": "<A|B|C|D|E|F|G|H>",
    "3": "<A|B|C|D|E|F|G|H>",
    "4": "<A|B|C|D|E|F|G|H>",
    "5": "<A|B|C|D|E|F|G|H>",
    "6": "<A|B|C|D|E|F|G|H>",
    "7": "<A|B|C|D|E|F|G|H>",
    "8": "<A|B|C|D|E|F|G|H>"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
