# Fan-Beam X-Ray Computed Tomography Internal Structure and Inclusion Metrology

## Objective

The workspace (`/workspace`) contains three real laboratory 2D X-ray fan-beam projection sinograms (`specimen_01_sinogram.png`, `specimen_02_sinogram.png`, `specimen_03_sinogram.png`) stored as 16-bit lossless grayscale PNG images together with their calibrated physical scan parameters in `/workspace/geometry.json`.

Each sinogram encodes full $360^\circ$ flat-detector fan-beam Beer-Lambert attenuation projections of an anonymized industrial test specimen at an unknown turntable orientation. No precomputed system matrix or reconstructed slice is provided.

Your task is to:
1. Decode each 16-bit sinogram PNG back to physical Beer-Lambert attenuation line integrals using the linear calibration parameters in `geometry.json`.
2. Reconstruct the 2D linear X-ray attenuation map $\mu(x, y)$ (in $\text{mm}^{-1}$) of each specimen on a metric Cartesian grid using the exact fan-beam ray geometry specified below.
3. Measure the required internal structural, geometric, and attenuation properties of all three specimens and write the final results to `/workspace/answer.json`.

---

## Physical Geometry and Coordinate Conventions

All physical distances and coordinates are in **millimeters (mm)**, angles are in **degrees**, and reconstructed linear attenuation coefficients $\mu(x, y)$ are in **$\text{mm}^{-1}$**.

1. **Object Plane Coordinates**:
   - Right-handed 2D Cartesian frame $(x, y)$ with origin $(0.0, 0.0)$ at the center of rotation (COR), $+x$ pointing right, and $+y$ pointing up.
2. **Sinogram Image Layout and Intensity Calibration**:
   - Each PNG has height $N_d$ (`num_detector_pixels`, row index $i \in \{0, \dots, N_d - 1\}$ from top to bottom) and width $N_\theta$ (`num_projections`, column index $j \in \{0, \dots, N_\theta - 1\}$ from left to right).
   - For unsigned 16-bit pixel intensity $I_{i,j} \in [0, 65535]$, the physical Beer-Lambert line integral is:
     $$p_{i,j} = I_{i,j} \cdot \text{attenuation\_scale} + \text{attenuation\_offset}$$
3. **Exact Flat-Detector Fan-Beam Ray Model**:
   - For projection column $j$ at angle $\theta_j$ (given in degrees in `angles_deg`, converted to radians and measured counter-clockwise from $+x$):
     - X-ray source position:
       $$\mathbf{S}(\theta_j) = \big(D_{so}\cos\theta_j,\; D_{so}\sin\theta_j\big)$$
     - Flat detector center position (opposite the source at $D_{od} = D_{sd} - D_{so}$):
       $$\mathbf{C}(\theta_j) = \big(-D_{od}\cos\theta_j,\; -D_{od}\sin\theta_j\big)$$
     - Unit vector along increasing detector row index $i$:
       $$\hat{\mathbf{u}}(\theta_j) = \big(-\sin\theta_j,\; \cos\theta_j\big)$$
     - Physical position of detector element $i$:
       $$\mathbf{P}_i(\theta_j) = \mathbf{C}(\theta_j) + \big(i - c_d\big)\Delta s\,\hat{\mathbf{u}}(\theta_j)$$
       where $c_d = \text{detector\_center\_index} = (N_d - 1)/2$ and $\Delta s = \text{detector\_pixel\_pitch\_mm}$.
   - Each calibrated sinogram sample $p_{i,j}$ equals the line integral of the linear attenuation coefficient $\mu(x, y)$ along the straight ray segment from $\mathbf{S}(\theta_j)$ to $\mathbf{P}_i(\theta_j)$:
     $$p_{i,j} = \int_{\mathbf{S}(\theta_j) \to \mathbf{P}_i(\theta_j)} \mu(x, y)\, d\ell$$

Use `recommended_fov_mm` from `geometry.json` (centered at the origin) or a larger field of view covering the entire specimen cross-section.

---

## Required Quantitative Measurements

Light isotropic Gaussian smoothing (standard deviation $\sigma \approx 0.20\text{--}0.25\,\text{mm}$) may be used when segmenting masks; median attenuation statistics should be computed on the unsmoothed reconstructed $\mu(x, y)$ within the segmented masks.

### 1. `specimen_01` (Porous Matrix with Embedded High-Attenuation Inclusions)
- **Outer Cross-Sectional Body**: Segment material with $\mu \ge 0.012\,\text{mm}^{-1}$, apply small morphological closing ($\approx 0.6\,\text{mm}$ radius) and hole filling to capture the full enclosed exterior cross-section, and take the largest connected component. Report:
  - `outer_body_area_mm2`: Total enclosed cross-sectional area ($\text{mm}^2$).
  - `outer_body_centroid_mm`: `[x, y]` geometric centroid of the outer body ($\text{mm}$).
  - `matrix_median_attenuation_per_mm`: Median $\mu$ ($\text{mm}^{-1}$) over pixels inside the outer body with $0.018 \le \mu \le 0.042\,\text{mm}^{-1}$.
- **High-Attenuation Inclusion Clusters**: Select pixels inside the outer body with $\mu \ge 0.050\,\text{mm}^{-1}$ (evaluated after light smoothing $\sigma \approx 0.25\,\text{mm}$). Remove isolated noise fragments with area $< 1.5\,\text{mm}^2$. Group adjacent dense fragments separated by an edge-to-edge gap $\le 4.0\,\text{mm}$ (e.g., dilate the cleaned dense mask by radius $2.0\,\text{mm}$ to assign connected cluster labels, then intersect each label back with the cleaned dense mask so only true dense pixels contribute to area, centroid, and median attenuation). Retain clusters with total dense area $\ge 2.0\,\text{mm}^2$, sorted by `area_mm2` descending (`rank 1` = largest). Report:
  - `inclusion_cluster_count`: Exact integer count of retained clusters.
  - `inclusion_clusters`: List sorted by `area_mm2` descending, each entry having:
    - `area_mm2`: Dense area of the cluster ($\text{mm}^2$).
    - `centroid_mm`: `[x, y]` geometric centroid of the cluster's dense pixels ($\text{mm}$).
    - `median_attenuation_per_mm`: Median $\mu$ ($\text{mm}^{-1}$) over the cluster's dense pixels.
  - `highest_attenuation_cluster_rank`: 1-indexed rank in `inclusion_clusters` of the cluster with the highest `median_attenuation_per_mm`.
  - `lowest_attenuation_cluster_rank`: 1-indexed rank in `inclusion_clusters` of the cluster with the lowest `median_attenuation_per_mm`.
  - `largest_to_second_centroid_distance_mm`: Euclidean distance ($\text{mm}$) between the centroids of rank-1 and rank-2 clusters.

### 2. `specimen_02` (Thick-Walled Hollow Shell with Opposing Radial Protrusions and Internal Lobes)
- **Outer Cross-Sectional Body**: Segment material with $\mu \ge 0.012\,\text{mm}^{-1}$ (after light smoothing $\sigma \approx 0.20\,\text{mm}$), apply small closing ($\approx 0.4\,\text{mm}$ radius) and hole filling, and retain the largest connected component. Report:
  - `outer_body_area_mm2`: Enclosed cross-sectional area ($\text{mm}^2$).
  - `outer_body_centroid_mm`: `[x, y]` geometric centroid ($\text{mm}$).
- **Opposing Outer-Shell Protrusion Tips**: Along the outer boundary of the body, locate the global radial maximum relative to `outer_body_centroid_mm` and the opposite-hemisphere radial maximum (azimuthal separation $> 90^\circ$). For each extremum, average the boundary coordinates in the local peak tip neighborhood (within $\pm 5^\circ$ azimuth and top $20\%$ radial distance within that wedge). Sort the two tip coordinates by $x$ ascending (`tips[0][0] < tips[1][0]`). Report:
  - `protrusion_tips_mm`: `[[x1, y1], [x2, y2]]` ($\text{mm}$).
  - `protrusion_span_mm`: Euclidean distance between the two tips ($\text{mm}$).
  - `protrusion_axis_angle_deg`: Orientation of the line joining the two tips in $[0^\circ, 180^\circ)$, measured counter-clockwise from $+x$.
- **Dense Outer Shell and Internal Medium-Density Lobes**:
  - `shell_median_attenuation_per_mm`: Median $\mu$ ($\text{mm}^{-1}$) over pixels inside the outer body with $\mu > 0.035\,\text{mm}^{-1}$.
  - Segment internal medium-density lobes inside the body at inward Euclidean distance $> 3.2\,\text{mm}$ from the outer specimen boundary where $0.015 < \mu < 0.035\,\text{mm}^{-1}$, apply morphological opening ($\approx 0.25\,\text{mm}$ radius) to remove thin septa, and retain connected components with area $\ge 20.0\,\text{mm}^2$. Sort retained lobes by `centroid_mm[0]` ascending. Report:
    - `interior_lobe_count`: Exact integer count of retained internal lobes.
    - `interior_lobes`: List sorted by `centroid_mm[0]` ascending, each entry having `area_mm2`, `centroid_mm` (`[x, y]`), and `median_attenuation_per_mm`.
  - `shell_to_lobe_attenuation_ratio`: Ratio of `shell_median_attenuation_per_mm` to the overall median $\mu$ across all retained internal lobe pixels.
  - `lobe_centroid_distance_mm`: Euclidean distance ($\text{mm}$) between the two retained lobe centroids.

### 3. `specimen_03` (Solid Matrix Cross-Section with Large Enclosed Internal Cavities)
- **Solid Matrix and Outer Body**: Segment solid pixels where $\mu \ge 0.022\,\text{mm}^{-1}$ (after light smoothing $\sigma \approx 0.25\,\text{mm}$ and morphological opening of radius $\approx 0.25\,\text{mm}$). Fill enclosed holes and retain the largest connected component as the outer body. Report:
  - `outer_body_area_mm2`: Total enclosed outer cross-sectional area ($\text{mm}^2$).
  - `outer_body_centroid_mm`: `[x, y]` geometric centroid of the outer body ($\text{mm}$).
  - `equivalent_diameter_mm`: Area-equivalent diameter $2\sqrt{A_{\text{body}} / \pi}$ ($\text{mm}$).
  - `matrix_median_attenuation_per_mm`: Median $\mu$ ($\text{mm}^{-1}$) over solid pixels inside the outer body.
- **Major Enclosed Internal Cavities**: Identify enclosed air cavities inside the outer body (pixels inside the outer body that are not in the solid mask, morphologically opened with radius $\approx 0.25\,\text{mm}$) with area $\ge 50.0\,\text{mm}^2$. Sort retained cavities by `area_mm2` descending. Report:
  - `major_cavity_count`: Exact integer count of major cavities.
  - `major_cavities`: List sorted by `area_mm2` descending, each entry having:
    - `area_mm2`: Cavity cross-sectional area ($\text{mm}^2$).
    - `centroid_mm`: `[x, y]` geometric centroid ($\text{mm}$).
    - `principal_axis_angle_deg`: Orientation of the cavity's major principal axis (eigenvector of the larger eigenvalue of the 2D spatial covariance matrix of its pixel coordinates) in $[0^\circ, 180^\circ)$, measured counter-clockwise from $+x$.
  - `cavity_centroid_distance_mm`: Euclidean distance ($\text{mm}$) between the centroids of cavity 1 (largest) and cavity 2 (second largest).
  - `cavity_vector_angle_deg`: Directed azimuth $\operatorname{atan2}(y_2 - y_1, x_2 - x_1)$ in $[-180^\circ, 180^\circ)$ pointing from cavity 1 centroid to cavity 2 centroid.
  - `cavity_area_fraction`: Sum of all major cavity areas divided by `outer_body_area_mm2`.

---

## Output Format

Write strictly valid JSON (UTF-8, no duplicate keys, no `NaN`/`Infinity`, regular non-symlink file) to `/workspace/answer.json` matching this exact schema:

```json
{
  "specimens": {
    "specimen_01": {
      "outer_body_area_mm2": 0.0,
      "outer_body_centroid_mm": [0.0, 0.0],
      "matrix_median_attenuation_per_mm": 0.0,
      "inclusion_cluster_count": 0,
      "inclusion_clusters": [
        {
          "area_mm2": 0.0,
          "centroid_mm": [0.0, 0.0],
          "median_attenuation_per_mm": 0.0
        }
      ],
      "highest_attenuation_cluster_rank": 1,
      "lowest_attenuation_cluster_rank": 1,
      "largest_to_second_centroid_distance_mm": 0.0
    },
    "specimen_02": {
      "outer_body_area_mm2": 0.0,
      "outer_body_centroid_mm": [0.0, 0.0],
      "protrusion_tips_mm": [[0.0, 0.0], [0.0, 0.0]],
      "protrusion_span_mm": 0.0,
      "protrusion_axis_angle_deg": 0.0,
      "shell_median_attenuation_per_mm": 0.0,
      "interior_lobe_count": 0,
      "interior_lobes": [
        {
          "area_mm2": 0.0,
          "centroid_mm": [0.0, 0.0],
          "median_attenuation_per_mm": 0.0
        }
      ],
      "shell_to_lobe_attenuation_ratio": 0.0,
      "lobe_centroid_distance_mm": 0.0
    },
    "specimen_03": {
      "outer_body_area_mm2": 0.0,
      "outer_body_centroid_mm": [0.0, 0.0],
      "equivalent_diameter_mm": 0.0,
      "matrix_median_attenuation_per_mm": 0.0,
      "major_cavity_count": 0,
      "major_cavities": [
        {
          "area_mm2": 0.0,
          "centroid_mm": [0.0, 0.0],
          "principal_axis_angle_deg": 0.0
        }
      ],
      "cavity_centroid_distance_mm": 0.0,
      "cavity_vector_angle_deg": 0.0,
      "cavity_area_fraction": 0.0
    }
  }
}
```
