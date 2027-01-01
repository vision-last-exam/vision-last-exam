# Cross-Stain 3-Section Serial Histopathology Sub-Field Matching and O(2) Pose Decoding

You are given **45 lossless RGB PNG** interior tissue fields from **3 serial `10 um` cryosection depths** spanning **`40 um`** of one human prostate surgical block, all at the **exact same `1.25 um/px` scale**:

- **5 Reference HES fields (`z = 0 um`, `480 x 480 um`, `384 x 384 px`)** — `/workspace/ref/ref_01.png`–`ref_05.png`: magenta-pink stroma, dark-violet epithelial nuclei, and white lumens.
- **20 Shuffled Intermediate sub-fields (`z = +20 um`, `260 x 260 um`, `208 x 208 px`)** — `/workspace/mid/mid_01.png`–`mid_20.png`: distinct golden-saffron staining (amber-brown collagen, lilac-violet epithelium, white lumens).
- **20 Shuffled Distal IHC sub-fields (`z = +40 um`, `260 x 260 um`, `208 x 208 px`)** — `/workspace/ihc/ihc_01.png`–`ihc_20.png`: hematoxylin-counterstained IHC showing faint pale-blue nuclear silhouettes on a nearly unstained white stroma/lumen background.

All fields are strictly interior (`100%` tissue, `0%` overlap per section, zero contour). Exactly **5 of 20** `mid` and **5 of 20** `ihc` tiles match `ref_01`–`ref_05`; the remaining **15 `mid` and 15 `ihc` are distractors** from the **same 15 withheld regions** (so all 20 `mid`/`ihc` form valid `z=+20/+40 um` pairs and cannot be pruned by `mid`-to-`ihc` matching alone).

Each true `mid`/`ihc` tile sits **off-center inside its `ref_XX`** (`40-80 um` synthetic offset + local residual; total `<= 108 um` / `<= 86 px` per axis; `60-135 um` synthetic `mid`–`ihc` separation, up to `~136 um` incl. residual, partially overlapping), with independent rotation (`0-360 deg`) and chirality (`"unflipped"` or `"flipped"`).

## Task Objective

For each `ref_01`–`ref_05`, identify its unique true `"mid_id"` (from `mid_01`–`mid_20`) and `"ihc_id"` (from `ihc_01`–`ihc_20`) and recover their **`O(2)` alignment poses** onto `ref_XX`:

1. **Chirality** (`"mid_chirality"`, `"ihc_chirality"` in `{"unflipped", "flipped"}`):
   - `"unflipped"` (`det > 0`): aligns by pure rotation (plus shift and local tissue deformation).
   - `"flipped"` (`det < 0`): aligns only after mirror reflection plus rotation.
2. **Canonical Rotation** (`"mid_ccw_deg"`, `"ihc_ccw_deg"` finite numbers strictly in `[0, 360)`):
   - Apply this exact two-step recipe to `mid_id` or `ihc_id`:
     - **Step 1:** If chirality is `"flipped"`, mirror horizontally (`PIL.ImageOps.mirror(img)` / `arr[:, ::-1]`). If `"unflipped"`, do not mirror.
     - **Step 2:** Rotate **counter-clockwise** about the center by `ccw_deg` degrees (`PIL.Image.rotate(ccw_deg)` / `cv2.getRotationMatrix2D(((W-1)/2, (H-1)/2), ccw_deg, 1.0)`).
   - After Steps 1–2, both `208 x 208` sub-fields overlay their matching interior patches inside `ref_XX` (and overlap each other upright) at `1.0x` scale.

## Output Format

Write `/workspace/answer.json` as a strict JSON object with the exact 5 keys `"ref_01"`–`"ref_05"`, each holding the exact 6 keys shown (synthetic placeholders):

```json
{
  "ref_01": { "mid_id": "<mid_id>", "mid_chirality": "<unflipped|flipped>", "mid_ccw_deg": 0.0, "ihc_id": "<ihc_id>", "ihc_chirality": "<unflipped|flipped>", "ihc_ccw_deg": 0.0 },
  "ref_02": { "mid_id": "<mid_id>", "mid_chirality": "<unflipped|flipped>", "mid_ccw_deg": 0.0, "ihc_id": "<ihc_id>", "ihc_chirality": "<unflipped|flipped>", "ihc_ccw_deg": 0.0 },
  "ref_03": { "mid_id": "<mid_id>", "mid_chirality": "<unflipped|flipped>", "mid_ccw_deg": 0.0, "ihc_id": "<ihc_id>", "ihc_chirality": "<unflipped|flipped>", "ihc_ccw_deg": 0.0 },
  "ref_04": { "mid_id": "<mid_id>", "mid_chirality": "<unflipped|flipped>", "mid_ccw_deg": 0.0, "ihc_id": "<ihc_id>", "ihc_chirality": "<unflipped|flipped>", "ihc_ccw_deg": 0.0 },
  "ref_05": { "mid_id": "<mid_id>", "mid_chirality": "<unflipped|flipped>", "mid_ccw_deg": 0.0, "ihc_id": "<ihc_id>", "ihc_chirality": "<unflipped|flipped>", "ihc_ccw_deg": 0.0 }
}
```

Use 5 distinct lowercase IDs from `"mid_01"`–`"mid_20"` and 5 distinct lowercase IDs from `"ihc_01"`–`"ihc_20"`, `"unflipped"`/`"flipped"`, and finite angles in `[0, 360)`. No duplicate, whitespace-colliding, extra, or missing keys, and no `NaN`/`Infinity`.

## Grading Criteria

Offline, deterministic, binary (`reward = 1` or `0`):

- `reward = 1` iff **all 5 regions** simultaneously satisfy exact `"mid_id"` and `"ihc_id"`, exact `"mid_chirality"` and `"ihc_chirality"`, and circular error `min(|pred - gt| mod 360, 360 - (|pred - gt| mod 360)) <= 25.0` deg on both `"mid_ccw_deg"` and `"ihc_ccw_deg"`.
- Missing/symlink/non-UTF-8/malformed JSON, duplicate or whitespace-colliding keys, missing/extra keys, wrong types (incl. booleans for angles), out-of-range angles (`< 0` or `>= 360`), invalid labels, duplicate IDs, or any pose error yields `reward = 0`.
