## Task

For each video clip, track which grid intersections and reverse pleats are gathered, skipped, shifted across rows, or cross-linked on the wrong side, and mentally invert and simulate the resulting 3D cloth-buckling relief on the hidden right side to identify its unique finished grayscale patch among `relief_A` through `relief_R`. Every clip maps to a distinct patch (strict injection; no patch may be assigned to more than one clip).

## Inputs

Each of the 10 silent overhead videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`) shows a single textile craftsperson executing traditional Canadian (lattice) smocking on the matte wrong (reverse) side of solid satin fabric marked with a faint square pencil grid. Because the cloth stays wrong-side up throughout every clip, the three-dimensional sculpted right-side surface relief forms face-down against the tabletop and remains completely hidden from the camera. Each clip shows the repeating stitch construction across multiple rows or columns—including both the primary reverse gather pass and any secondary reverse cross-linking or tying pass for multi-pass designs—strictly before the fabric is flipped over.

The 18 images (`/workspace/relief_A.png` through `/workspace/relief_R.png`) are standardized interior crops (`480x480`, 8-bit grayscale, contrast-normalized, aligned with the fabric lattice axes up to an in-plane 90-degree or 180-degree viewing rotation, zero borders or background) taken from the finished right-side 3D relief surfaces of 18 distinct beadless solid-satin Canadian smocking designs made by the same maker. Exactly 10 of these 18 relief patches are the true flipped right-side surfaces produced by `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`; the remaining 8 patches are real unused decoys from the same workshop and geometric relief families (including undulating vertical/diagonal wave, braid, scale, and lozenge pleats; diagonal/staggered diamond, pinwheel, and chevron-leaf lattices; and orthogonal puffed-tile, waffle, rosette, and block grids).

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Candidate relief patches: `/workspace/relief_A.png` through `/workspace/relief_R.png`

## Requirements

Return one match per video clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a single UTF-8 JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<relief_A..relief_R>",
    "clip_02": "<relief_A..relief_R>",
    "clip_03": "<relief_A..relief_R>",
    "clip_04": "<relief_A..relief_R>",
    "clip_05": "<relief_A..relief_R>",
    "clip_06": "<relief_A..relief_R>",
    "clip_07": "<relief_A..relief_R>",
    "clip_08": "<relief_A..relief_R>",
    "clip_09": "<relief_A..relief_R>",
    "clip_10": "<relief_A..relief_R>"
  }
}
```

## Scoring

- The top-level JSON object must contain only the key `"matches"`, mapping the exact key set `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact canonical relief IDs `relief_A` through `relief_R` (string values with no leading or trailing whitespace).
- The assignment must be strictly injective: all 10 assigned relief IDs must be distinct (reusing any relief ID earns `0`), and 8 decoy relief patches remain unassigned.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`), unpaired UTF-16 surrogates, and malformed JSON are rejected.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clip-to-relief matches equal ground truth; otherwise `0`.
