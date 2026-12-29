# Forensic Paleographic Attribution of 36 Historical Latin Manuscript Scribes

## Workspace

In `/workspace/`, you are given **72 binarized historical handwritten Latin manuscript body-text excerpts** (`512 × 512` black ink on white background, listed in `/workspace/manifest.json`) from 36 distinct historical scribes:

- `/workspace/exemplars/scribe_01.png` through `scribe_36.png`: **36 labeled reference folios** (one body-text excerpt for each of the 36 scribes `scribe_01` through `scribe_36`).
- `/workspace/questioned/doc_01.png` through `doc_36.png`: **36 independently shuffled anonymous questioned folios**, written by the same 36 scribes in an unknown order.

All 72 excerpts are strictly monolingual Latin body-text blocks from archival manuscripts, binarized to pure 1-bit black-on-white (removing paper color, illumination, and parchment texture) and scaled to a uniform inter-line pitch (removing font-size and line-spacing cues). Each questioned folio `doc_01`..`doc_36` was penned by **exactly one** of `scribe_01`..`scribe_36`, forming an exact **1-to-1 bijection** across all 36 scribes.

## Task

Examine the paleographic handwriting characteristics across all 36 reference exemplars and 36 questioned folios—such as idiosyncratic letter allographs (e.g., `g`, `d`, `s`, `a`, `r`, `p`, `q`, `t`, capital forms), ligature connections, abbreviation hooks, ascender/descender loop geometry, pen-nib stroke modulation, and calligraphic ductus—and determine the exact scribe (`"scribe_01"` through `"scribe_36"`) who penned each questioned folio `"doc_01"` through `"doc_36"`.

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"assignments"` must map exact keys `"doc_01"` through `"doc_36"` to exact scribe IDs `"scribe_01"` through `"scribe_36"`:

```json
{
  "assignments": {
    "doc_01": "scribe_01",
    "doc_02": "scribe_02"
  }
}
```

Rules:
- `"assignments"` must contain all 36 exact keys `"doc_01"`..`"doc_36"` and no extra keys.
- Every value must be a string in `"scribe_01"`..`"scribe_36"`, and all 36 assignments must form a valid 1-to-1 bijection (each scribe assigned exactly once).
- Standard JSON only: no duplicate keys, no whitespace-colliding keys, no non-standard JSON constants.

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if **all 36** questioned folios (`doc_01`..`doc_36`) are matched to their exact ground-truth scribes (exact 36-of-36 bijection); otherwise `0`.
