# Thoracic CT Multi-Plane 3D Bundle Reconstruction

In `/workspace/`, you are given **16** anonymized, lossless 8-bit grayscale **224×224** clinical thoracic CT cross-section images (`slice_01.png` through `slice_16.png`). No 3D volume, scanner header, or patient label is provided.

## Acquisition Geometry & Intensity Model

1. **Four patient bundles:** The 16 slices come from **4 distinct patients**, with **4 intersecting double-oblique planar CT slices per patient** sampled from each patient's native isotropic **1.5 mm/px** 3D chest CT volume (detached scanner table removed; all 4 planes pass within the central thorax).
2. **Circular field of view:** Pixels outside the circular aperture centered at `(u, v) = (111.5, 111.5)` with radius `108` px are padded with `0`.
3. **Pure `SO(2)` in-plane orientation (no mirror flips):** Each 2D slice has an arbitrary unknown 3D plane pose and in-plane rotation, sampled with a strictly **right-handed** orthonormal basis `(u, v, n)` with `n = u × v` (no reflection/mirroring was applied to any image). Using the same screen axis convention across all 16 images (e.g., `+u` right, `+v` down, `n = u × v` into the screen; note that `n_i · n_j` is invariant to flipping both `v` and `n` consistently), every slice carries a unique oriented 3D unit normal `n_i`.
4. **Four clinical Hounsfield windows per patient:** Each slice was linearly mapped from Hounsfield Units (HU) to `[0, 255]` with saturation clipping and rounding (`clip(round((HU - lo) / (hi - lo) * 255), 0, 255)`) using one of the following four windows. Within each patient's 4-slice bundle, **each window appears exactly once** (which slice uses which window is not labeled):
   - Soft-tissue: `[-160, 240]` HU
   - Wide mediastinum: `[-400, 600]` HU
   - Bone / wide: `[-300, 1100]` HU
   - Lung: `[-1000, 400]` HU
5. **Shuffled IDs:** Filenames `slice_01.png`..`slice_16.png` are globally shuffled across all 4 patients and all 4 windows.

## Task

1. Partition the 16 slices into the **4 exact patient bundles** of 4 slices each.
2. For every unordered pair of slices `{A, B}` within each bundle (6 pairs per bundle, **24 pairs total**), recover the **signed 3D dihedral angle** between their oriented unit normals in degrees:
   $$\theta_{AB} = \arccos(\mathbf{n}_A \cdot \mathbf{n}_B) \in [0, 180]$$
   *(Do **not** fold angles above 90° into `[0, 90]`; the full `[0, 180]` range is uniquely determined up to global `SO(3)` by the oriented intersection lines on un-mirrored planes.)*

## Output Format

Write your answer to `/workspace/answer.json` matching this exact schema (placeholder filenames and numbers shown below; do not include extra keys, duplicate keys, padded whitespace keys, `NaN`, or `Infinity`):

```json
{
  "bundles": [
    {
      "slices": ["slice_01.png", "slice_02.png", "slice_03.png", "slice_04.png"],
      "dihedral_deg": {
        "slice_01.png__slice_02.png": <number>,
        "slice_01.png__slice_03.png": <number>,
        "slice_01.png__slice_04.png": <number>,
        "slice_02.png__slice_03.png": <number>,
        "slice_02.png__slice_04.png": <number>,
        "slice_03.png__slice_04.png": <number>
      }
    }
  ]
}
```

Formatting rules:
- Root object must contain **only** the key `"bundles"`, whose value is a list of **4** bundle objects (bundle order is ignored).
- Each bundle object must contain **only** `"slices"` (4 distinct valid slice filenames forming an exact disjoint partition of `slice_01.png`..`slice_16.png`; order inside `"slices"` is ignored) and `"dihedral_deg"` (an object with **exactly** the 6 lexicographically sorted pair keys `"<a>__<b>"` where `a < b`).
- Every value in `"dihedral_deg"` must be a finite real number in `[0, 180]`.

## Pass / Fail Rule

Binary reward `{0, 1}`:
- **`1`** iff all **4 / 4** bundles match the exact ground-truth patient partition **AND** all **24 / 24** pairwise dihedral angles satisfy `|pred - gt| <= 5.0` degrees (inclusive).
- **`0`** otherwise (including missing, malformed, or schema-invalid JSON).
