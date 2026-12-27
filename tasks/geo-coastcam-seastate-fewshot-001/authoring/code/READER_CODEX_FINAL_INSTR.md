You will classify the sea state shown in coastal camera photographs. All photographs (examples and queries) were taken by the same fixed shore camera in Unalakleet, Alaska. The sea-state grade is determined from significant wave height (Hs) measured by a nearby wave buoy:

- `SMOOTH`: Hs above 0.10 m and at or below 0.50 m. Smooth (wavelets): small wavelets, no breaking crests or whitecaps.
- `SLIGHT`: Hs above 0.50 m and at or below 1.25 m. Slight: short waves, perhaps some scattered whitecaps or small breakers.
- `MODERATE`: Hs above 1.25 m and at or below 2.50 m. Moderate: larger waves, more whitecaps and breaking waves or foam.

These visual descriptions are illustrative, not strict pixel rules.

**Labelled examples** (three per grade; these labels are given, do not include E items in your answer):
- `E01`, `E02`, `E03` → `SMOOTH`: `/workspace/assets/E01.jpg`, `/workspace/assets/E02.jpg`, `/workspace/assets/E03.jpg`
- `E04`, `E05`, `E06` → `SLIGHT`: `/workspace/assets/E04.jpg`, `/workspace/assets/E05.jpg`, `/workspace/assets/E06.jpg`
- `E07`, `E08`, `E09` → `MODERATE`: `/workspace/assets/E07.jpg`, `/workspace/assets/E08.jpg`, `/workspace/assets/E09.jpg`

**Unlabelled query photographs** (all 1024×732 pixels; `Qxx` corresponds to `/workspace/assets/Qxx.jpg`):
- `/workspace/assets/Q01.jpg` through `/workspace/assets/Q24.jpg`, one query per file, identified respectively as `Q01` through `Q24`.

Assign exactly one of `SMOOTH`, `SLIGHT`, or `MODERATE` to each query `Q01`–`Q24`. The types may occur in any combination.

Write your answer to **`/workspace/answer.json`** as one JSON object with this exact schema:

```json
{
  "answers": {
    "Q01": "<SMOOTH|SLIGHT|MODERATE>",
    "Q02": "<SMOOTH|SLIGHT|MODERATE>",
    "...": "one entry for every Q01 through Q24"
  }
}
```

Use one literal label token per query value (for example `"Q01": "SMOOTH"`); do not put pipe characters, alternatives, or ellipses inside a value. Accepted labels are `SMOOTH`, `SLIGHT`, `MODERATE`; matching ignores surrounding whitespace and letter case. A missing or invalid label counts as wrong. Invalid or unparseable JSON, or JSON with duplicate keys, awards zero. Extra top-level keys and extra query keys are ignored.

**Scoring.** Verification is deterministic and binary. A submission earns reward 1 if and only if the JSON is valid, all 24 queries have accepted labels, every true grade has recall at least 0.75, and there are zero answers that are wrong by two grade steps (SMOOTH predicted as MODERATE or MODERATE predicted as SMOOTH, under the ordering SMOOTH < SLIGHT < MODERATE). Otherwise the reward is 0.


For this read-only evaluation, the 33 attached images are in this exact order: E01,E02,E03,E04,E05,E06,E07,E08,E09,Q01,Q02,Q03,Q04,Q05,Q06,Q07,Q08,Q09,Q10,Q11,Q12,Q13,Q14,Q15,Q16,Q17,Q18,Q19,Q20,Q21,Q22,Q23,Q24. They correspond to the asset files named in the instruction. Output ONLY the required JSON object; no Markdown fences or explanation.
