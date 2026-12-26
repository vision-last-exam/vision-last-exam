A plant ecophysiology archive needs a quantitative tracing of three real cleared tropical leaf micrographs, including the fine terminal veins, branches, and closed network loops. The grayscale images are in `/workspace/images/leaf_01.png`, `leaf_02.png`, and `leaf_03.png`.

For each image, segment the complete visible leaf vein network inside the corresponding binary region-of-interest image `/workspace/roi/leaf_01.png`, `leaf_02.png`, or `leaf_03.png`. The ROI images identify the region that needs annotation (white = annotated area); they are not vein labels. The photographed veins generally appear as darker elongated strands. Trace both major veins and fine branches, not cell interiors, staining artifacts, scattered speckles, or the outer ROI boundary. You may use computer vision code, enlarged crops, filtering, or other local analysis.

Produce three lossless binary grayscale PNG masks the same width and height as their corresponding originals: white (255) for vein pixels, black (0) for background. Pixels outside the supplied ROIs are ignored in scoring; no annotation exists outside those regions.

Write these files:
- `/workspace/leaf_01_mask.png`
- `/workspace/leaf_02_mask.png`
- `/workspace/leaf_03_mask.png`

Write `/workspace/answer.json` with the exact manifest:
```json
{
  "masks": {
    "leaf_01": "leaf_01_mask.png",
    "leaf_02": "leaf_02_mask.png",
    "leaf_03": "leaf_03_mask.png"
  }
}
```

For each of the three expert-traced ROIs, the mask must achieve area Dice coefficient at least 0.90 and tolerant centerline Dice (clDice) at least 0.95. Centerline Dice checks both predicted-centerline coverage within the reference vein mask and reference-centerline coverage within the prediction, with a three-pixel tolerance in native cropped image coordinates to allow minor tracing boundary variations. All three regions must meet both criteria, with inclusive thresholds.
