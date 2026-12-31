## Task

During standardized animal-shelter food-bowl temperament evaluations (using a prosthetic **Assess-a-Hand** dummy arm), dogs exhibit subtle pre-strike behavioral signals (`0.4–1.5 s` before any overt lunge or bite): micro-freezing, postural stiffening over the bowl, subtle weight shift, ear pinning, hard staring, or rapid tension changes—while many non-aggressive dogs also glance sideways ("whale eye"), pause momentarily, or eat intently without ever snapping.

## Inputs

- `/workspace/input.mp4`: A single silent video (`854×480`, `25 fps`) containing **8 sequential clips** (`Clip 01` through `Clip 08`) of **8 distinct dogs** undergoing standardized food-bowl evaluations.
- A 20-frame title card (0.80 s) precedes each clip. The footage of each dog lasts 125 frames (5.00 s), except for Clip 04, which lasts 124 frames (4.96 s).
- Each clip ends before the outcome. In positive cases, the snap, lunge, or bite begins 0.4–0.65 s after the cut.

## Requirements

For each clip (`clip_01` through `clip_08`), predict what happens 0.4–2.0 s after the footage of that dog ends.

- `"attack_snap"` means the dog makes an overt defensive or aggressive snap, lunge, or bite at the approaching dummy hand. A lunge counts even without a bite.
- `"no_attack"` means none of these events occurs during that window. For example, the dog may keep eating, back away, or settle down.

## Output Format

Write your predictions to `/workspace/answer.json` as a UTF-8 JSON object mapping each clip ID (`"clip_01"` .. `"clip_08"`) to `"attack_snap"` or `"no_attack"`:

```json
{
  "predictions": {
    "clip_01": "no_attack",
    "clip_02": "attack_snap",
    "clip_03": "no_attack",
    "clip_04": "attack_snap",
    "clip_05": "no_attack",
    "clip_06": "attack_snap",
    "clip_07": "no_attack",
    "clip_08": "attack_snap"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
