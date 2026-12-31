Each of the 10 silent monochrome time-lapse videos (`/workspace/clips/clip_01.mp4` through `/workspace/clips/clip_10.mp4`, 25 frames at 5 fps, `384x384` px) records an isolated solar active region observed nearly face-on in extreme-ultraviolet coronal emission (`195 Å`, ~1.5 MK Fe XII plasma) over an 8-hour window centered on a reference epoch `t_0` (20-minute cadence). Every video is co-rotated with the solar differential synodic rotation rate so the photospheric core stays centered while tall three-dimensional coronal magnetic loops exhibit real rotational parallax (~4.4° of solar rotation) and dynamic plasma flows along magnetic field lines. All clips share the same physical field of view (`384" x 384"` at `1.0"/px`), clip-global percentile contrast normalization, and heliographic orientation: **Solar North is UP**, **Solar South is DOWN**, **Solar West is RIGHT**, and **Solar East is LEFT**.

The 18 standardized monochrome images (`/workspace/candidates/cand_A.png` through `/workspace/candidates/cand_R.png`, `480x225` px, 8-bit grayscale, contrast-normalized, zero labels or borders) are simultaneous off-limb side-on coronal elevations captured at `t_0` from a second space telescope stationed in near-90° orbital quadrature looking tangentially across the solar West Limb in `171 Å` extreme-ultraviolet emission (~0.63 MK Fe IX plasma). Every candidate image is rotated around the solar limb so **radial altitude points strictly UP**, **Solar North points strictly LEFT**, and **Solar South points strictly RIGHT**, matching the exact `384"` North–South span of the query clips (`0.8"/px`). To exclude bright chromospheric limb emission, the lowest `30"` above the photosphere is occulted, displaying strictly off-limb coronal structures from `z = 30"` to `z = 210"` (~22,000 to ~152,000 km).

Exactly 10 of the 18 elevations (`cand_A` through `cand_R`) are the simultaneous 90°-orthogonal views of `/workspace/clips/clip_01.mp4` through `/workspace/clips/clip_10.mp4` at `t_0`; the remaining 8 are unreferenced hard decoys from disjoint active regions observed with the identical twin-telescope setup across the same coronal morphological families (concentric closed-loop domes, wide-angle radial starbursts, unilateral sweeping curved arcades, and twin-pillar/split-cavity canopies).

For each query video, reconstruct the 3D magnetic loop topology—loop closure vs. open-fan divergence, North–South lean, dark coronal cavities, apex curvature, arcade span, and dynamic brightening geometry—to match it to its unique off-limb elevation among `cand_A` through `cand_R`. Every clip maps to a distinct candidate (strict injection; no candidate may be reused).

- Input videos: `/workspace/clips/clip_01.mp4` through `/workspace/clips/clip_10.mp4`
- Candidate elevations: `/workspace/candidates/cand_A.png` through `/workspace/candidates/cand_R.png`
- Output file: `/workspace/answer.json`

Write a single UTF-8 JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "matches": {
    "clip_01": "<cand_A..cand_R>",
    "clip_02": "<cand_A..cand_R>",
    "clip_03": "<cand_A..cand_R>",
    "clip_04": "<cand_A..cand_R>",
    "clip_05": "<cand_A..cand_R>",
    "clip_06": "<cand_A..cand_R>",
    "clip_07": "<cand_A..cand_R>",
    "clip_08": "<cand_A..cand_R>",
    "clip_09": "<cand_A..cand_R>",
    "clip_10": "<cand_A..cand_R>"
  }
}
```

Grading rules:
- The root JSON object must contain only `"matches"`, mapping exact keys `clip_01`–`clip_10` (no missing, extra, duplicate, or whitespace-padded keys) to exact canonical IDs `cand_A`–`cand_R` (strings with no surrounding whitespace).
- Strict injection required: all 10 assigned candidate IDs must be distinct (reusing any candidate earns `0`); 8 decoys remain unassigned.
- Non-standard JSON constants (`NaN`, `Infinity`, `-Infinity`), unpaired UTF-16 surrogates, and malformed JSON are rejected.
- All-or-nothing binary grading: reward is `1` iff all 10 matches equal ground truth; otherwise `0`.
