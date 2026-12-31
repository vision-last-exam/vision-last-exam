# Unlabeled Archival Forensic Paleography: Multi-Folio Scribe Equivalence Partitioning

## Workspace

In `/workspace/`, you are given an unindexed archival dossier of **72 anonymous binarized historical handwritten Latin manuscript body-text folios** (`512 × 512` black ink on white background, listed in `/workspace/manifest.json`):

- `/workspace/folios/folio_01.png` through `folio_72.png`: **72 independently shuffled anonymous folios** drawn from an **unknown number of distinct historical scribes**.

All 72 excerpts are strictly monolingual Latin body-text blocks from Renaissance archival manuscripts, binarized to pure 1-bit black-on-white (removing paper color, illumination, and parchment texture) and scaled to a uniform inter-line pitch (`48 px`, removing font-size and line-spacing cues).

- **No labeled reference exemplars** are provided.
- **Both the total number of distinct scribes and the number of folios penned by each scribe are unknown**: some scribes appear as isolated singletons (`1` folio), while others contributed multiple distinct archival letters (`2` or more folios), potentially written on different dates with different quill-nib trim widths, stroke weights, or writing speeds.

## Task

Examine the fine-grained paleographic handwriting evidence across the entire 72-folio dossier—recurring idiosyncratic letter allographs (e.g., `g`, `d`, `s`, `a`, `r`, `p`, `q`, `t`, capital forms), ligature connections, abbreviation hooks (`-que`, `-orum`, `per`), ascender/descender loop geometry, pen-nib modulation, and calligraphic ductus—and partition all 72 folios into **exact same-scribe equivalence classes**.

Because pen-nib thickness and writing speed can drift across separate letters written by the same scribe while distinct humanist contemporaries share broad period style, recovering the full partition requires synthesizing allograph evidence globally across excerpts (including transitive multi-folio bridges and calibrated separation between singletons and multi-folio hands).

## Output Format

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 1 MiB. Its sole top-level key `"groups"` must be a JSON array of non-empty arrays partitioning all 72 exact folio IDs (`"folio_01"` through `"folio_72"`), where each inner array contains all folios penned by one distinct scribe:

```json
{
  "groups": [
    ["folio_01", "folio_02", "folio_03"],
    ["folio_04", "folio_05"],
    ["folio_06"]
  ]
}
```

Rules:
- Top-level JSON must be an object with sole key `"groups"`.
- `"groups"` must be a non-empty array of non-empty arrays of folio ID strings (`"folio_01"`..`"folio_72"`).
- Every folio ID `"folio_01"` through `"folio_72"` must appear **exactly once** across all groups (valid mathematical partition: no duplicates within or across groups, no missing folios, no empty groups, no unknown IDs).
- Both the order of groups and the order of folio IDs inside each group are arbitrary (canonical set-of-sets comparison).
- Standard JSON only: no duplicate keys, no whitespace-colliding keys, no non-standard JSON constants (`NaN`, `Infinity`).

## Scoring

- Binary reward (`1` or `0`).
- Reward is `1` if and only if the predicted partition of `"folio_01"`..`"folio_72"` matches the exact ground-truth scribe equivalence classes (every multi-folio scribe grouped completely and every singleton kept separate, with zero false merges and zero false splits); otherwise `0`.
