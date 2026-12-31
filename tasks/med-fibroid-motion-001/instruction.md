# Uterine Fibroid Ultrasound Sweep Continuation Matching

In `/workspace/`, you are given:

- **10 query clips:** `clip_01.mp4` through `clip_10.mp4`
- **16 candidate continuation clips:** `cand_A.mp4` through `cand_P.mp4`

All 26 files are silent, grayscale, interior-cropped B-mode transvaginal ultrasound probe-sweep clips (352×240, 6 fps, 18 frames, 3.0 s each) standardized to matched global luminance and contrast.

Each query clip `clip_XX.mp4` shows the first 18 frames of a continuous 3D ultrasound sweep across a uterine fibroid or pelvic lesion. Exactly **10** of the 16 candidate clips (`cand_A.mp4`–`cand_P.mp4`) are the **true later continuations** of the 10 query sweeps after a **14-frame blind temporal gap** has been removed; the remaining **6** candidate clips are **decoys** drawn from other distinct sweeps.

## Task

Determine the unique **injective 1-to-1 matching** that pairs every query clip `clip_01`–`clip_10` with its exact true post-gap continuation clip from `cand_A`–`cand_P`.

Because the 14-frame blind gap occurs during active probe motion through speckled soft tissue, individual frames change substantially across the gap. Follow the 3D anatomical sweep trajectory—evolving uterine margins, fibroid capsules, cystic/anechoic cavities, calcifications, and persistent refractive edge shadows—across the full clip sequences to resolve all 10 matches.

## Output Format

Write your answer to `/workspace/answer.json` as a UTF-8 JSON object containing **only** the top-level key `"matches"`, mapping each exact key `"clip_01"`–`"clip_10"` to a distinct candidate ID in `"cand_A"`–`"cand_P"`.

Synthetic placeholder example (values are illustrative only, not answers):

```json
{
  "matches": {
    "clip_01": "<cand_id>",
    "clip_02": "<cand_id>",
    "clip_03": "<cand_id>",
    "clip_04": "<cand_id>",
    "clip_05": "<cand_id>",
    "clip_06": "<cand_id>",
    "clip_07": "<cand_id>",
    "clip_08": "<cand_id>",
    "clip_09": "<cand_id>",
    "clip_10": "<cand_id>"
  }
}
```

## Scoring

- `reward = 1` if and only if `/workspace/answer.json` is valid strict JSON (no duplicate keys, no `NaN`/`Infinity`, no extra or missing keys, no whitespace-padded keys or values, all 10 assigned candidate IDs distinct) and **all 10/10** matches are correct.
- Otherwise `reward = 0`.
