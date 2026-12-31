## Task

For each video clip, track the radial tonal layout of the strands and mentally simulate the 3D braid-group permutation across every over-under crossing, track swap, and cycle repetition to identify its unique finished grayscale cord patch among `cord_A` through `cord_R`. Every clip maps to a distinct patch (strict injection; no patch may be assigned to more than one clip).

## Inputs

Each of the 10 silent overhead videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`) shows a single kumihimo braider working on a traditional Japanese wooden marudai (round braiding stand) with 8 to 24 silk strands radiating into the dark central hole. Because the braided cord forms straight downward inside the hollow center beneath the wooden mirror, the emerging woven surface is hidden from the overhead camera throughout every clip. Each clip displays the radial strand arrangement and one to three complete braiding cycles of hand-executed strand transfers, over-under crossings, lateral passes, or directional reversals across the marudai.

The 18 images (`/workspace/cord_A.png` through `/workspace/cord_R.png`) are standardized longitudinal surface crops (`480x160`, 8-bit grayscale, contrast-normalized, aligned with the cord axis horizontal, zero background) taken from 18 distinct finished silk kumihimo cords made by the same braider. Exactly 10 of these 18 cord patches are the true finished braids produced by `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`; the remaining 8 patches are real unused decoys from the same workshop and braiding families (including 8-to-12-strand round/square cords, 12-to-16-strand beaded and tubular braids, alternate color-slot setups of the same braid structures, and 20-to-24-strand wide multi-track bands).

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Candidate cord patches: `/workspace/cord_A.png` through `/workspace/cord_R.png`

## Requirements

Return one match per video clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a single UTF-8 JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<cord_A..cord_R>",
    "clip_02": "<cord_A..cord_R>",
    "clip_03": "<cord_A..cord_R>",
    "clip_04": "<cord_A..cord_R>",
    "clip_05": "<cord_A..cord_R>",
    "clip_06": "<cord_A..cord_R>",
    "clip_07": "<cord_A..cord_R>",
    "clip_08": "<cord_A..cord_R>",
    "clip_09": "<cord_A..cord_R>",
    "clip_10": "<cord_A..cord_R>"
  }
}
```

## Scoring

- The top-level JSON object must contain only the key `"matches"`, mapping the exact key set `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact canonical cord IDs `cord_A` through `cord_R` (string values with no leading or trailing whitespace).
- The assignment must be strictly injective: all 10 assigned cord IDs must be distinct (reusing any cord ID earns `0`), and 8 decoy cord patches remain unassigned.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`), unpaired UTF-16 surrogates, and malformed JSON are rejected.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clip-to-cord matches equal ground truth; otherwise `0`.
