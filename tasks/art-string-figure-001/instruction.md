## Task

For each video clip, mentally track the closed 1D cord topology across every crossing, wrap, pickup, transfer, twist, and release—and predict the resulting planar equilibrium lattice once pulled taut—to identify its unique matching string figure among `figure_A` through `figure_R`. Every clip maps to a distinct figure (strict injection; no figure may be assigned to more than one clip).

## Inputs

Each of the 10 silent overhead videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`) shows a single craftsperson's hands weaving a distinct traditional geometric string figure (Ayatori) from a single closed loop of cord over a uniform tabletop. Every clip follows the complete sequential construction from the initial open loop through all finger pickups, palm wraps, bilateral transfers, loop releases, twists, and Navajo lifts, and terminates strictly on the collapsed, tangled, or pinched cord bundle right before the final bilateral hand extension snaps the figure taut into a planar lattice.

The 18 images (`/workspace/figure_A.png` through `/workspace/figure_R.png`) are standardized interior crops (`480x240`, 8-bit grayscale, contrast-normalized, strictly trimmed inside the left and right hands so no hand or finger pose is shown) extracted from 18 distinct taut string figures woven by the same craftsperson with the same cord and camera setup. Exactly 10 of these 18 images are the true post-extension reveals of `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`; the remaining 8 images are real unused decoys drawn from the same topological families (chained horizontal diamond ladders, dense multi-row diamond/star meshes, and tensioned geometric trusses/frames).

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Candidate string figures: `/workspace/figure_A.png` through `/workspace/figure_R.png`

## Requirements

Return one match per video clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a single UTF-8 JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<figure_A..figure_R>",
    "clip_02": "<figure_A..figure_R>",
    "clip_03": "<figure_A..figure_R>",
    "clip_04": "<figure_A..figure_R>",
    "clip_05": "<figure_A..figure_R>",
    "clip_06": "<figure_A..figure_R>",
    "clip_07": "<figure_A..figure_R>",
    "clip_08": "<figure_A..figure_R>",
    "clip_09": "<figure_A..figure_R>",
    "clip_10": "<figure_A..figure_R>"
  }
}
```

## Scoring

- The top-level JSON object must contain only the key `"matches"`, mapping the exact key set `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact canonical figure IDs `figure_A` through `figure_R` (string values with no leading or trailing whitespace).
- The assignment must be strictly injective: all 10 assigned figure IDs must be distinct (reusing any figure ID earns `0`), and 8 decoy figures remain unassigned.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`), unpaired UTF-16 surrogates, and malformed JSON are rejected.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clip-to-figure matches equal ground truth; otherwise `0`.
