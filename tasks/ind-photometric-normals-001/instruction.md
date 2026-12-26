# Non-Lambertian Multi-Light Photometric Stereo 3D Surface Normal Inversion

## Objective

Recover quantitative 3D unit surface normals and pairwise surface dihedral angles for three real-world opaque objects (`obj_01`, `obj_02`, `obj_03`) imaged by a fixed orthographic camera under calibrated directional illumination.

Each object exhibits complex real-world surface reflectance — including glazed dielectric specular highlights, broad metallic specular lobes, spatially varying albedo, and cast or attached shadows — rather than idealized matte Lambertian shading.

## Workspace Files

All input files are located under `/workspace`:

```text
/workspace/
├── objects/
│   ├── obj_01/
│   │   ├── images/light_00.png ... light_23.png
│   │   ├── mask.png
│   │   └── lights.json
│   ├── obj_02/
│   │   ├── images/light_00.png ... light_23.png
│   │   ├── mask.png
│   │   └── lights.json
│   └── obj_03/
│       ├── images/light_00.png ... light_23.png
│       ├── mask.png
│       └── lights.json
└── queries.json
```

### Image and Radiometric Calibration Specification

1. **Bit depth and linearity**: Every `images/light_XX.png` is a lossless **16-bit unsigned integer linear RGB PNG** (`uint16` values in `[0, 65535]`, camera gamma = `1.0`).
2. **Foreground mask**: `mask.png` is an 8-bit single-channel binary mask matching the exact width and height of that object's images (`255` = object foreground, `0` = background). Every query pixel lies inside the foreground mask.
3. **Directional lighting & intensity calibration (`lights.json`)**:
   - Each object is imaged under **24 calibrated directional light sources** (`light_00` through `light_23`).
   - `direction`: a unit 3D vector `[lx, ly, lz]` pointing **from the object surface toward the light source**.
   - `intensity_rgb`: a 3-element positive vector `[I_R, I_G, I_B]` giving the relative light-source radiant intensity in the **Red, Green, and Blue** channels.
   - To obtain calibrated linear scene radiance for light $k$ and color channel $c \in \{R, G, B\}$, normalize the 16-bit linear pixel value $P_{k,c}$ by:
     $$E_{k,c} = \frac{P_{k,c} / 65535.0}{I_{k,c}}$$
   - **Channel-order note**: PNG files store channels in RGB order. If loading images with OpenCV (`cv2.imread(..., cv2.IMREAD_UNCHANGED)`), remember that OpenCV returns BGR channel order and must be converted to RGB before dividing by `intensity_rgb`.
4. **Camera projection**: Orthographic camera with constant viewing direction $\mathbf{v} = [0.0, 0.0, 1.0]$ pointing from the object surface toward the camera.

### Coordinate Convention

- **Image pixel coordinates `(x, y)`** in `queries.json`: 0-indexed integer pixel coordinates in each object's cropped image, where `x` is the horizontal column index (`0` = leftmost column, increasing rightward) and `y` is the vertical row index (`0` = topmost row, increasing downward).
- **3D surface normal & light coordinate frame**: Right-handed camera coordinate frame:
  - `+x` points **right** (increasing image column `x`).
  - `+y` points **up** (opposite to increasing image row `y`).
  - `+z` points **toward the camera** (out of the image plane).
- **Sanity examples**:
  - A flat surface patch facing directly toward the camera has unit normal `[0.0, 0.0, 1.0]`.
  - A surface patch tilted to face rightward has $n_x > 0$; a patch tilted to face leftward has $n_x < 0$.
  - A surface patch tilted to face upward (toward the top of the image) has $n_y > 0$; a patch tilted to face downward has $n_y < 0$.
  - Front-side directional lights satisfy $l_z > 0$, and for an ideal diffuse patch the incident cosine foreshortening factor is $\max(0, \mathbf{n}^\top \mathbf{l}_k)$.

## Queries

`/workspace/queries.json` defines:

- `normal_queries`: 30 interior surface points (`obj_01_p00`–`obj_01_p09`, `obj_02_p00`–`obj_02_p09`, `obj_03_p00`–`obj_03_p09`), each specifying `query_id`, `object_id`, `x`, and `y`.
- `dihedral_queries`: 9 surface-normal pairs (`obj_01_d00`–`obj_01_d02`, `obj_02_d00`–`obj_02_d02`, `obj_03_d00`–`obj_03_d02`), each specifying `pair_id`, `object_id`, `query_a`, and `query_b`. For each pair, compute the unsigned dihedral angle in degrees between the unit surface normals at `query_a` and `query_b`:
  $$\psi(a, b) = \frac{180}{\pi} \arccos\!\left(\mathrm{clip}(\mathbf{n}_a \cdot \mathbf{n}_b, -1, 1)\right) \in [0, 180]$$

## Required Output

Write your final solution to `/workspace/answer.json` as valid UTF-8 JSON with **no duplicate keys** and the exact structure below:

```json
{
  "normals": {
    "obj_01_p00": [nx, ny, nz],
    "obj_01_p01": [nx, ny, nz],
    "...": ["all 30 query_ids from queries.json"]
  },
  "dihedral_angles_deg": {
    "obj_01_d00": 95.4,
    "obj_01_d01": 75.9,
    "...": ["all 9 pair_ids from queries.json"]
  }
}
```

### Output Requirements

- Every `query_id` in `queries.json["normal_queries"]` must appear once in `normals` (no missing or extra keys).
- Every normal vector `[nx, ny, nz]` must contain 3 finite numeric values and be unit-normalized: $\left|\|\mathbf{n}\|_2 - 1\right| \le 10^{-3}$.
- Every `pair_id` in `queries.json["dihedral_queries"]` must appear once in `dihedral_angles_deg` (no missing or extra keys), with a finite numeric value in `[0, 180]` that is consistent with the reported normals `query_a` and `query_b` within `0.25` degrees.
