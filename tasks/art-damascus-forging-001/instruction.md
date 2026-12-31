## Task

For each video clip, mentally track the hidden 3D internal layer stratigraphy across every irreversible forge-weld, rotation, cut, restack, twist, wedge split, and flattening step to identify its unique acid-etched steel patch among `patch_A` through `patch_R`. Every clip maps to a distinct patch (strict injection; no patch may be assigned to more than one clip).

## Inputs

Each of the 10 silent videos (`/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`) shows a bladesmith forging a distinct pattern-welded or mosaic Damascus steel billet from alternating layers of dark-etching high-carbon steel and bright-etching nickel steel. Every clip documents the blind internal construction stages--initial bar stacking, forge-welding, drawing out, W-stack compression, cutting and restacking (such as `2x2` four-way tiles or multi-bar bundles), 45-degree V-die squaring, diagonal tile cutting and flipping, multi-bar spiral twisting (with or without interleaved nickel shim strips), or blunt vertical wedge splitting--and terminates strictly on raw hot or unetched gray steel before any ferric chloride acid etching.

The 18 images (`/workspace/patch_A.png` through `/workspace/patch_R.png`) are standardized interior flat-steel crops (`480x240`, 8-bit grayscale, contrast-normalized, aligned with the longitudinal blade axis horizontal) extracted from 18 distinct acid-etched Damascus steel blades or billets by the same workshop. Exactly 10 of these 18 patches are the true post-etch reveals of `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`; the remaining 8 patches are real unused decoys drawn from the same forging families (multi-stage mosaics, multi-bar twists, and feather Damascus).

- Input videos: `/workspace/clip_01.mp4` through `/workspace/clip_10.mp4`
- Candidate steel patches: `/workspace/patch_A.png` through `/workspace/patch_R.png`

## Requirements

Return one match per video clip.

## Output Format

- Output file: `/workspace/answer.json`

Write a single UTF-8 JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<patch_A..patch_R>",
    "clip_02": "<patch_A..patch_R>",
    "clip_03": "<patch_A..patch_R>",
    "clip_04": "<patch_A..patch_R>",
    "clip_05": "<patch_A..patch_R>",
    "clip_06": "<patch_A..patch_R>",
    "clip_07": "<patch_A..patch_R>",
    "clip_08": "<patch_A..patch_R>",
    "clip_09": "<patch_A..patch_R>",
    "clip_10": "<patch_A..patch_R>"
  }
}
```

## Scoring

- The top-level JSON object must contain only the key `"matches"`, mapping the exact key set `clip_01` through `clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact canonical patch IDs `patch_A` through `patch_R` (string values with no leading or trailing whitespace).
- The assignment must be strictly injective: all 10 assigned patch IDs must be distinct (reusing any patch ID earns `0`), and 8 decoy patches remain unassigned.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`) and malformed JSON are rejected.
- Strict all-or-nothing binary grading: reward is `1` if and only if all 10 clip-to-patch matches equal ground truth; otherwise `0`.
