# 3D Thoracic CT Cortical Rib Fracture Detection and Localization

Four axial chest computed tomography (CT) volumes from blunt thoracic trauma patients are provided as silent bone-windowed (`W = 1800 HU`, `L = 400 HU`) grayscale videos in `/workspace/scan_a.mp4`, `/workspace/scan_b.mp4`, `/workspace/scan_c.mp4`, and `/workspace/scan_d.mp4`. Each video contains exactly `120` consecutive `512 x 512` axial slices (`slice = 0` to `slice = 119`) stepping uniformly along the cranio-caudal `z` axis.

## Scan Specifications

| Scan | File | Resolution (`W x H`) | Slices (`0..119`) | Voxel Spacing `(dx, dy, dz)` in mm |
| :--- | :--- | :---: | :---: | :---: |
| `scan_a` | `/workspace/scan_a.mp4` | `512 x 512` | `120` | `(0.830078, 0.830078, 1.25)` |
| `scan_b` | `/workspace/scan_b.mp4` | `512 x 512` | `120` | `(0.787109, 0.787109, 1.0)` |
| `scan_c` | `/workspace/scan_c.mp4` | `512 x 512` | `120` | `(0.603516, 0.603516, 1.25)` |
| `scan_d` | `/workspace/scan_d.mp4` | `512 x 512` | `120` | `(0.833984, 0.833984, 1.25)` |

## Clinical Scope and Unknown Per-Scan Counts

Each trauma volume contains between **`0` and `5`** radiologist-confirmed acute/subacute cortical rib fractures (predominantly subtle **nondisplaced hairline cortical breaks** and **cortical buckle fractures** that preserve overall rib continuity without gross displacement, alongside occasional displaced fractures). **One or more scans may be completely negative (`0` fractures)**; the exact number of fractures per scan is **not** disclosed and must be determined visually from the 3D CT data.

Normal intact ribs, oblique partial-volume cortical thinning, nutrient vascular grooves, costovertebral junctions, calcified costal cartilages, sternum, scapulae, vertebral osteophytes, and medical hardware do **not** count as rib fractures.

## Coordinate Convention

- **`slice`**: zero-indexed axial frame number (`0.0 <= slice <= 119.0`, fractional values permitted).
- **`x`**: horizontal pixel coordinate (`0.0 <= x < 512.0`, increasing left-to-right across the image).
- **`y`**: vertical pixel coordinate (`0.0 <= y < 512.0`, increasing top-to-bottom across the image).
- Physical 3D Euclidean distance between a predicted coordinate `(x_p, y_p, slice_p)` and a ground-truth fracture centroid `(x_g, y_g, slice_g)` is computed in millimeters using that scan's voxel spacing `(dx, dy, dz)`:
  `dist_mm = sqrt(((x_p - x_g) * dx)^2 + ((y_p - y_g) * dy)^2 + ((slice_p - slice_g) * dz)^2)`.

## Output Format

Write your final answer as a single JSON object to `/workspace/answer.json` mapping each scan key (`scan_a`, `scan_b`, `scan_c`, `scan_d`) to a list of predicted fracture centers (an empty list `[]` if no rib fracture is present; order within a list does not matter). Placeholder values shown below:

```json
{
  "scan_a": [
    {"slice": 40.0, "x": 150.0, "y": 220.0}
  ],
  "scan_b": [],
  "scan_c": [
    {"slice": 55.0, "x": 380.0, "y": 200.0},
    {"slice": 72.0, "x": 370.0, "y": 210.0}
  ],
  "scan_d": []
}
```

## Verification

Reward is strictly binary (`1` or `0`). A scan passes if and only if:
1. The number of predicted points for that scan **exactly equals** the true number of confirmed rib fractures in that scan (including `0` for negative scans, with zero false positives and zero missed fractures), **and**
2. For positive scans, there exists a one-to-one bipartite matching between the predicted points and the ground-truth fracture centroids such that every matched pair satisfies **`dist_mm <= 8.0` mm**.

You receive `reward = 1` if and only if **all 4 / 4 scans** pass simultaneously.
