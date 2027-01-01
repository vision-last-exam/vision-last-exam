You are performing blind forensic paleographic authentication on **16 historical Italian handwritten manuscript plates** (`640x640` contrast-normalized grayscale PNG text-block crops) to distinguish genuine autographs of Torquato Tasso (`"authentic"`) from historical imitations and non-autograph forgeries (`"forgery"`).

**Labeled Reference Plates (`/workspace/references/`):**
- Authentic autographs (`"authentic"`): `/workspace/references/ref_authentic_01.png` through `ref_authentic_04.png`
- Known non-autograph imitations/forgeries (`"forgery"`): `/workspace/references/ref_forgery_01.png` through `ref_forgery_04.png`

**Blind Query Plates (`/workspace/queries/`):**
- `/workspace/queries/plate_01.png` through `/workspace/queries/plate_16.png` (drawn from archival manuscripts strictly disjoint by original manuscript shelfmark from all reference plates, with margins, stamps, watermarks, and paper color tint removed; class counts are unequal and not disclosed—evaluate each plate independently).

Analyze micro-paleographic invariants—letterform ductus, ascender/descender curvature, ligature joins, pen-nib stroke taper, slant rhythm, and word-spacing proportions—to classify each query plate as `"authentic"` or `"forgery"`.

Write your predictions as a UTF-8 JSON object to `/workspace/answer.json` with this exact schema (placeholder values shown):

```json
{
  "attributions": {
    "plate_01": "<authentic|forgery>",
    "plate_02": "<authentic|forgery>",
    "...": "...",
    "plate_16": "<authentic|forgery>"
  }
}
```

Grading rules:
- Exact binary scoring (`reward = 1` if and only if all 16 plates `plate_01` through `plate_16` match their ground-truth attribution label verbatim; otherwise `reward = 0`).
- No missing, duplicate, whitespace-colliding, or extra keys are permitted at any JSON level.
- Every label must be either `"authentic"` or `"forgery"` (lowercase).
