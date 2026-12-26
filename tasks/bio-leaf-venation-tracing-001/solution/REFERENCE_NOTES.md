# Reference solution

The reference masks are the original expert-traced presence/absence segmentation masks, cropped at the source ROI bounds without resampling or other image changes. They are not algorithm predictions. The reference solve.sh copies the three archived masks, with neutral filenames, and writes the task-required JSON manifest. All source image/ROI/vein-mask crops were checked by an independent array-slicing extraction, including direct pixel identity and ZIP CRC checks, and the mask-to-image alignment was visually inspected.

Run the local reference:

```bash
workspace="$(mktemp -d)"
verifier_dir="$(mktemp -d)"
cp -r environment/assets/* "$workspace/"
VLE_WORKSPACE_DIR="$workspace" bash solution/solve.sh
VLE_WORKSPACE_DIR="$workspace" VLE_LOG_DIR="$verifier_dir" bash tests/test.sh
cat "$verifier_dir/report.json"
```

Reference Dice and tolerant clDice were both 1.000 on the three ROIs, reward 1. Small dilation/erosion/shift alternatives passed the same fixed 0.90/0.95 gate. Blank masks, entirely filled ROIs, masks keeping only large vessels (morphological opening), and Otsu thresholded smoothed images failed on each ROI. No model outputs were used when fixing the criteria.
