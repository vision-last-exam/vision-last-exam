## Task

Match each of the eight indoor walkthrough videos (`walk_01.mp4` .. `walk_08.mp4`) uniquely to its corresponding architectural floor plan chosen from `plan_01.png` .. `plan_12.png` (each video maps to a distinct floor plan; the four distractor floor plans remain unused).

## Inputs

- `/workspace/videos/walk_01.mp4` .. `walk_08.mp4` — eight silent, subtitle-free first-person indoor walkthrough videos (448 x 448 px, 1 frame per navigation step) recorded inside eight distinct buildings.
- `/workspace/floorplans/plan_01.png` .. `plan_12.png` — twelve unlabeled monochrome architectural floor plans (768 x 768 px): eight correspond to the eight walkthrough buildings, and **four are near-isomorphic distractor floor plans** from unrelated buildings. Every floor plan has been randomly rotated in the 2D plane (proper rotation only, preserving true top-down left/right chirality) and shuffled independently of the videos.

## Requirements

Use each selected floor plan only once.

## Output Format

Write your predictions to `/workspace/answer.json` using this exact JSON structure (all 8 video keys required, mapped to 8 distinct floor plans from `plan_01.png` .. `plan_12.png`; illustrative placeholder example only):

```json
{
  "matches": {
    "walk_01.mp4": "plan_01.png",
    "walk_02.mp4": "plan_02.png",
    "walk_03.mp4": "plan_03.png",
    "walk_04.mp4": "plan_04.png",
    "walk_05.mp4": "plan_05.png",
    "walk_06.mp4": "plan_06.png",
    "walk_07.mp4": "plan_07.png",
    "walk_08.mp4": "plan_08.png"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
