# Data Sources & Provenance

## Primary Dataset

- **Dataset**: **DiLiGenT** (*Directional Lightings, objects of General reflectance, and 'ground Truth' shapes*) Photometric Stereo Benchmark Dataset
- **Authors**: Boxin Shi, Zhipeng Mo, Zhe Wu, Dinglong Duan, Sai-Kit Yeung, and Ping Tan
- **Citation**:
  > Boxin Shi, Zhipeng Mo, Zhe Wu, Dinglong Duan, Sai-Kit Yeung, and Ping Tan, *"A Benchmark Dataset and Evaluation for Non-Lambertian and Uncalibrated Photometric Stereo,"* IEEE Transactions on Pattern Analysis and Machine Intelligence (TPAMI), Vol. 41, No. 2, pp. 271–284, 2019 (earlier version in IEEE CVPR 2016).
- **Official Project URLs**:
  - Primary Dataset Page: `https://sites.google.com/site/photometricstereodata/single`
  - Photometric Stereo Dataset Hub: `https://photometricstereo.github.io/`
  - IEEE TPAMI DOI: `10.1109/TPAMI.2018.2799222`
- **License / Usage Terms**: Distributed openly by the authors for academic research, evaluation, and non-commercial benchmarking with citation of Shi et al. (IEEE TPAMI 2019).
- **Source Archive Verified SHA-256**:
  - File: `DiLiGenT.zip` (891,519,958 bytes, downloaded from the official project page distribution archive)
  - SHA-256: `d13f54e1bcd3da9cc19e2ececc5ad1a768784448a7fbb9d4428dc64f86c3e9f9`

## Ground-Truth Acquisition Method

Ground-truth 3D surface shapes in DiLiGenT were captured independently using a high-precision 3D laser range scanner (Rexcan CS+ structured-light / laser scanning system) and registered to the orthographic photometric stereo camera view using contour/feature alignment (`shapeToImageAlignmentToolbox`), yielding calibrated per-pixel unit surface normal maps (`Normal_gt.mat`).

## Selected Objects, Cropping, and Subsampling Details

Three non-Lambertian inanimate objects were selected from `DiLiGenT/pmsData/` and anonymized to `obj_01`–`obj_03`:

| Anonymized ID | Source Folder | Material & Reflectance Characteristics | Original Crop `[x0, y0, x1, y1]` (px) | Cropped Size (W×H) |
|---|---|---|---|---|
| `obj_01` | `pot1PNG` | Ribbed ceramic vessel with matte lid, sculpted relief, and self-shadowing | `[116, 141, 540, 377]` | `424 × 236` |
| `obj_02` | `pot2PNG` | Glossy glazed terracotta ribbed vessel with intense moving specular lobes and bronze relief | `[172, 110, 474, 347]` | `302 × 237` |
| `obj_03` | `gobletPNG` | Brushed metallic twin-handled goblet with broad non-Lambertian specular reflectance and concave geometry | `[142, 90, 483, 355]` | `341 × 265` |

### Processing Pipeline

1. **Spatial cropping**: Each object's 16-bit PNGs and binary `mask.png` were cropped around the tight bounding box of the foreground mask with an 8-pixel border (`PAD = 8`). Pixel intensities were preserved bit-for-bit losslessly as 16-bit unsigned linear RGB PNGs (`cv2.IMWRITE_PNG_COMPRESSION = 9`).
2. **Directional light selection**: From the 96 calibrated directional lights per object, 24 lights were deterministically selected via spherical farthest-point sampling (starting from the light with maximum $l_z$) to maintain broad, well-conditioned angular coverage of the illumination cone while keeping total assets compact (`19.10 MB < 25 MB`).
3. **Query point selection**: Query coordinates were selected purely geometrically without inspecting any solver output:
   - Interior distance $\ge 14$ px from the outer foreground mask boundary.
   - Complete unit-length laser-scanned ground-truth normal field across an $11 \times 11$ neighborhood with local angular variation $\le 8.0^\circ$ (avoiding single-pixel occlusion creases and depth-discontinuity registration artifacts).
   - Non-grazing surface orientation ($n_z \ge 0.50$) and median linear brightness above the 25th percentile of interior foreground pixels.
   - Deterministic 10-point 2D farthest-point sampling across each object's eligible smooth interior (30 total normal queries) plus 3 spatially separated query pairs per object (9 pairwise dihedral angle queries).

## Privacy, Safety, and Modality Compliance

- **Zero-Face Policy (`strict_zero_face`)**: Every packaged object (`obj_01` ceramic vessel, `obj_02` terracotta vessel, `obj_03` metallic goblet) was visually inspected after cropping and annotation. The dataset contains strictly inanimate ceramic and metallic objects with **zero human faces, zero animal faces, and zero personally identifiable information**.
- **Audio Policy (`audio_removed = true`)**: The task contains only static PNG images and JSON metadata; no audio or video streams are present.
