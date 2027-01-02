# Archaeological 3D Vessel-to-Relief Rollout Inversion (`art-ceramic-rollout-001`)

## Overview

You are given two independently shuffled collections derived from 12 authentic Pre-Columbian Paracas incised globular bridge-spout and double-spout ceramic bottles (South Coast of Peru, Early Horizon):

1. **Oblique Museum Studio Views** (`/workspace/assets/views/vessel_01.png` through `vessel_12.png`, each `640×640` RGB PNG):
   - Each image is a true-color 3D oblique perspective photograph of one Paracas incised bottle captured from an unknown camera azimuth and oblique elevation (`+14°` to `+30°`), with randomized framing distance and directional studio lighting.
2. **360° Geometric Surface-Relief Rollouts** (`/workspace/assets/rollouts/rollout_01.png` through `rollout_12.png`, each `960×320` grayscale PNG):
   - Each image is a seamless `360°` cylindrical unwrapping of one vessel's continuous body wall, stripped of all pigment/slip albedo and macro vessel profile (smooth axisymmetric radius and low-order `m = 0, 1, 2` eccentricity/ovality harmonics removed) so that only pure 3D incised, carved, and molded surface topography remains.
   - Each rollout is circularly shifted horizontally by an independent unknown azimuth offset (`0°` to `360°`) and contrast-standardized across vessels.

## Coordinate Convention

- Every rollout spans a full `360°` circumference horizontally with periodic wrap-around between the left and right borders:
  - Left border (`x = 0`) corresponds to `0.0°`.
  - Right border (`x = 960`) wraps back to `360.0° ≡ 0.0°`.
  - Moving **left to right** across a rollout corresponds to moving **left to right** across the exterior wall of the vessel as seen in the oblique photograph (same handedness; no mirror reflection).
- For each oblique view `vessel_XX.png`, the target **central viewing meridian** `azimuth_deg ∈ [0, 360)` is the horizontal angular coordinate on its matching rollout corresponding to the meridian on the vessel body wall directly facing the camera along the image center vertical axis (`azimuth_deg = (x_meridian / 960.0) * 360.0 mod 360.0`).

## Task

Determine the exact 1-to-1 correspondence between all 12 oblique views (`vessel_01` .. `vessel_12`) and all 12 surface-relief rollouts (`rollout_01` .. `rollout_12`), and recover the camera's central viewing meridian `azimuth_deg` for every vessel.

Write your final answer to `/workspace/answer.json` with the following exact schema (values below are illustrative placeholders only):

```json
{
  "matches": {
    "vessel_01": {"rollout_id": "rollout_11", "azimuth_deg": 42.5},
    "vessel_02": {"rollout_id": "rollout_03", "azimuth_deg": 305.0},
    "...": "...",
    "vessel_12": {"rollout_id": "rollout_04", "azimuth_deg": 188.0}
  }
}
```

## Output & Evaluation Rules

- Output must be valid strict JSON at `/workspace/answer.json` with no duplicate or whitespace-colliding keys and no `NaN`/`Infinity` values.
- `"matches"` must contain all 12 keys `"vessel_01"` through `"vessel_12"` (exact key set).
- `"rollout_id"` values must form an exact 1-to-1 bijection onto `"rollout_01"` through `"rollout_12"`.
- `"azimuth_deg"` must be a finite number strictly in `[0, 360)` (not a string or boolean).
- **Binary grading (`0` or `1`):** Reward is `1` if and only if all 12 vessel-to-rollout assignments are exact and every predicted `azimuth_deg` is within `<= 15.0°` circular error (inclusive, modulo `360°`) of ground truth; otherwise reward is `0`.
