# Provenance — art-musicbox-pins-001

- **Source:** Cleveland Museum of Art Open Access, accession 1925.758, *Music Box*, gilt metal, enamel, semi-precious stones, CC0. Public print JPEG 3400 x 2369.
- **Asset:** `environment/assets/medallion.png` is a lossless 1020 x 440 pixel crop (x=1180..2200, y=680..1120) of the central raised oval medallion, converted directly from the museum JPEG; no resampling, overlay, or synthetic content. This replaces the earlier synthetic pin-cylinder draft; no synthetic media remain.
- **Ground truth:** seven white/cream hemispherical cabochons strictly inside the raised gold oval border, at pixel centers approximately (344,155), (563,93), (513,170), (838,141), (707,226), (477,278), (231,254) in the 1020 x 440 crop. The centers were verified against high-resolution bright-dome blobs and visible dome centers; the large central dome was individually inspected in a 4x crop. White domes outside the border are excluded by the explicit ROI rule. Matching is invariant to list order and tolerates ±15 px center localization error.

## Objective GT measurement record (pre-screen fix)

- Reproducible procedure: `authoring/measure_gt.py` applies fixed HSV cutoff (V > 160, S < 50), an explicit elliptical medallion ROI (center (520,230), semi-axes (450,175)), 7×7 opening + 5×5 closing, 8-connected components with area > 600 px. It yields exactly 7 white/cream dome components; each GT center is the component centroid mapped to integer pixels and sorted by x.
- Complete raw output: `authoring/gt_measurement.json` lists all 7 components with centroid, bounding box, area, and circularity; `authoring/evidence/gt_detection.jpg` overlays numbered circles on the real committed crop. GT was updated to these measured centroids: `[230,254], [343,154], [477,278], [526,170], [563,93], [708,225], [836,143]`.
