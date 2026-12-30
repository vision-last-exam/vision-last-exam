# Cross-Stain Serial Histopathology Micro-Field Bijection and O(2) Pose Decoding

You are given **10 lossless `368 x 368` RGB PNG** interior histological micro-fields from two serial `10 um` cryosections cut **`40 um` apart (`4` serial slices)** from the same human prostate surgical tissue block under two clinical staining protocols:

- **5 Reference HES fields** (`/workspace/hes/hes_01.png`–`hes_05.png`): **Hematoxylin-Eosin-Saffron (HES)** — magenta-pink eosinophilic cytoplasm and stroma, golden-saffron collagen accents, dark violet hematoxylin epithelial nuclei, and white glandular lumens.
- **5 Shuffled Target IHC fields** (`/workspace/ihc/ihc_01.png`–`ihc_05.png`): cut `40 um` deeper and prepared with **hematoxylin-counterstained Immunohistochemistry (IHC)** — faint pale-blue epithelial nuclear silhouettes delineating acinar walls against a nearly unstained pale-white background where both stroma and lumens appear white.

All 5 locations are strictly disjoint interior tissue fields (`100%` inside tissue, zero outer biopsy silhouette, zero spatial overlap). Each `ihc_XX` field matches uniquely (1-to-1) to one `hes_XX` field across `40 um` of 3D glandular morphogenesis, cryosection non-rigid deformation, a small local shift (`<= 16 px` per axis at `1.0x` scale), an independent unknown in-plane rotation (`0-360 deg`), and an independent mounting chirality (`"unflipped"` or `"flipped"`).

## Task Objective

Reconstruct the **exact 1-to-1 bijection** between `hes_01`–`hes_05` and `ihc_01`–`ihc_05`, and decode the **`O(2)` alignment transform** (`"chirality"` and `"ccw_deg"`) that registers each matched `ihc_XX` image onto its `hes_XX` reference:

1. **`"chirality"`** (`"unflipped"` or `"flipped"`):
   - `"unflipped"` (`det > 0`): `ihc_XX` aligns to `hes_XX` by pure in-plane rotation (plus small shift and local stretch) without mirror reflection.
   - `"flipped"` (`det < 0`): `ihc_XX` aligns to `hes_XX` only after mirror reflection combined with in-plane rotation.
2. **`"ccw_deg"`** (finite JSON number strictly in `[0, 360)`):
   - Defined unambiguously by the two-step canonical alignment applied to `ihc_XX`:
     - **Step 1:** If `"chirality" == "flipped"`, mirror `ihc_XX` horizontally left-to-right (`PIL.ImageOps.mirror(img)` / `arr[:, ::-1]`). If `"unflipped"`, do not mirror.
     - **Step 2:** Rotate the Step-1 image **counter-clockwise** about its center by `"ccw_deg"` degrees (`PIL.Image.rotate(ccw_deg)` / `cv2.getRotationMatrix2D(((W-1)/2, (H-1)/2), ccw_deg, 1.0)`).
   - After Steps 1 and 2, `ihc_XX` overlays `hes_XX` upright (up to the `<= 16 px` shift and local tissue stretch).

## Output Format

Write `/workspace/answer.json` as a strict JSON object with the exact 5 top-level keys `"hes_01"` through `"hes_05"`, each mapping to an object with the exact 3 keys `"ihc_id"`, `"chirality"`, and `"ccw_deg"`:

```json
{
  "hes_01": { "ihc_id": "<ihc_id>", "chirality": "<unflipped|flipped>", "ccw_deg": 0.0 },
  "hes_02": { "ihc_id": "<ihc_id>", "chirality": "<unflipped|flipped>", "ccw_deg": 0.0 },
  "hes_03": { "ihc_id": "<ihc_id>", "chirality": "<unflipped|flipped>", "ccw_deg": 0.0 },
  "hes_04": { "ihc_id": "<ihc_id>", "chirality": "<unflipped|flipped>", "ccw_deg": 0.0 },
  "hes_05": { "ihc_id": "<ihc_id>", "chirality": "<unflipped|flipped>", "ccw_deg": 0.0 }
}
```

Replace every `"<ihc_id>"` with a distinct lowercase identifier from `"ihc_01"`–`"ihc_05"` (strict 1-to-1 bijection), every `"<unflipped|flipped>"` with `"unflipped"` or `"flipped"`, and every `0.0` with a finite angle strictly in `[0, 360)`. Do not include duplicate keys, whitespace-colliding keys, extra/missing keys, `NaN`, or `Infinity`.

## Grading Criteria

Grading is strictly offline, deterministic, and binary (`reward = 1` or `reward = 0`):

- `reward = 1` if and only if **all 5 of 5 entries** simultaneously satisfy:
  1. **Exact 1-to-1 bijection:** every `hes_01`–`hes_05` maps to its exact ground-truth `"ihc_id"` (all 5 distinct),
  2. **Exact chirality:** every entry matches its ground-truth `"chirality"` (`"unflipped"` or `"flipped"`), and
  3. **Canonical rotation:** every entry has circular error `min(|pred - gt| mod 360, 360 - (|pred - gt| mod 360)) <= 30.0` deg against ground-truth `"ccw_deg"`.
- Any missing file, symlink, malformed JSON, non-UTF-8 encoding, duplicate or whitespace-colliding key, missing/extra key, invalid type (including booleans for `"ccw_deg"`), out-of-range `"ccw_deg"` (`< 0` or `>= 360`), invalid label, duplicate `"ihc_id"`, or any pair/chirality/angle error yields `reward = 0`.
