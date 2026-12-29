# Arthroscopic ACL Reconstruction Chronology Super-Decoding (`med-arthroscopy-chronology-001`)

## Clinical Task

You are given four independent real-world human knee arthroscopic anterior cruciate ligament (ACL) reconstruction procedures (`case_01`, `case_02`, `case_03`, and `case_04`), stored under:

- `/workspace/cases/case_01/clip_a.mp4` ... `/workspace/cases/case_01/clip_g.mp4`
- `/workspace/cases/case_02/clip_a.mp4` ... `/workspace/cases/case_02/clip_g.mp4`
- `/workspace/cases/case_03/clip_a.mp4` ... `/workspace/cases/case_03/clip_g.mp4`
- `/workspace/cases/case_04/clip_a.mp4` ... `/workspace/cases/case_04/clip_g.mp4`

Each case directory contains **7 non-overlapping, silent 4.0-second intra-articular arthroscopic video clips** (`512x512`, `12.0 fps`, `48` frames, constant bitrate, `0` audio streams) extracted in strictly increasing chronological order from a single continuous real human ACL reconstruction surgery (with at least `30` seconds separating any two clips within the same case), then **independently and randomly permuted** as `clip_a` through `clip_g`.

All four clinical procedures follow the standard single-bundle arthroscopic ACL reconstruction causal workflow:
1. Diagnostic arthroscopy (intra-articular compartment and injury inspection before bony tunnel preparation)
2. Femoral tunnel creation (intercondylar lateral femoral wall footprint debridement followed by femoral tunnel drilling/reaming)
3. Tibial tunnel creation (tibial drill-guide aiming on the tibial footprint, followed by tibial guide-pin placement, followed by cannulated tibial tunnel reaming)
4. ACL reconstruction (neo-ACL tendon graft implantation, seating, and final intra-articular tension inspection)

Because every clip within a case originates from the same continuous surgery and the clips are separated by tens to hundreds of seconds under changing 30-degree arthroscope viewpoints and saline irrigation, solving each case requires decoding intra-articular 3D knee anatomy, arthroscopic instrument function, and irreversible surgical state transitions across the 7 clips.

## Output Specification

For each of the 4 cases (`case_01`, `case_02`, `case_03`, `case_04`), reconstruct the **exact chronological order** of its 7 clips from **earliest (index 0) to latest (index 6)**, and write the result to `/workspace/answer.json` with this exact JSON schema:

```json
{
  "cases": {
    "case_01": ["<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>"],
    "case_02": ["<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>"],
    "case_03": ["<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>"],
    "case_04": ["<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>", "<clip_id>"]
  }
}
```

### Schema & Grading Rules

- Output file path: `/workspace/answer.json` (must be a regular UTF-8 JSON file, `<= 65536` bytes).
- Top-level JSON object must contain **only** the single key `"cases"` (no extra keys, no duplicate keys, no whitespace-colliding keys, and no non-standard `NaN`/`Infinity` constants).
- `"cases"` must be a JSON object containing **exact** keys `"case_01"`, `"case_02"`, `"case_03"`, `"case_04"` (no missing or extra keys).
- Each case value must be a JSON array of length `7` containing each of `"clip_a"`, `"clip_b"`, `"clip_c"`, `"clip_d"`, `"clip_e"`, `"clip_f"`, `"clip_g"` **exactly once** (exact string match, no duplicates or surrounding whitespace).
- **Binary grading (`{0, 1}`):** `reward = 1` if and only if all 4 cases exactly match the ground-truth chronological order across all 7 positions (`4/4` exact cases, `28/28` exact clip positions). Any schema error, missing/malformed JSON, or even a single misordered clip receives `reward = 0`.
