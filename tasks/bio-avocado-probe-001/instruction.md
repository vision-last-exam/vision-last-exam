What is the longest straight 2 mm diameter probe that fits in an avocado’s CT-labelled air pocket?

An industrial scanner took X-rays of one intact avocado as it rotated. Use the images to give the endpoints of the longest straight segment with room for the probe’s radius along its entire length. A curved pocket can limit the length even when it holds plenty of air. Ignore access from outside the fruit.

This is a virtual fit in the published full-scan segmentation. Its internal-air class defines the pocket. In this specimen the segmentation includes two thin tissue walls in that class. Treat the pocket as continuous across those walls even where a faint partition is visible. Exterior air is excluded.

The 24 radiographs in /workspace are taken every 15 degrees. The number in each filename is its angle. The 380-row, 478-column PNGs contain measured line integrals. Read each as single-channel unsigned 16-bit, then divide by 40000 and subtract 0.1. This undoes the display encoding.

Geometry

- The reference grid has 478 columns x, 478 rows y and 380 levels z. Voxel centres have integer indices starting at 0. One step is 0.228093852 mm on each axis.
- Let X = x - 238.5, Y = y - 238.5 and Z = z - 189.5. The positive x direction is rightward at 0 degrees, positive y is rightward at 90 degrees and positive z is down.
- For angle t in degrees, set U = X cos(t) + Y sin(t), W = -X sin(t) + Y cos(t), and m = 3669.786 / (3669.786 + W). The nominal detector pixel centre is (column, row) = (238.0 + m U, 189.5 + m Z). The images are in this orientation. Their outer field includes the sample holder.
- On a separate calibration fruit scanned with the same angular spacing, a smoothed cone-beam reconstruction gave a median soft-material attenuation of 0.00567 per voxel. The median intensity halfway between neighbouring air and material labels was 0.0050 per voxel. These are approximate calibration values. Very small cavities and interfaces both show partial volume effects.

Write /workspace/answer.json as a JSON object with just the key "probe". Its value is a pair of endpoints in either order. Each endpoint is an array of exactly three JSON integers [x, y, z] in the stated grid. Extra keys, duplicate keys, booleans or floating-point coordinates are invalid.

The withheld full CT uses a separate label for internal air. At each grid point define clearance as its Euclidean distance to the nearest grid point not labelled internal air, in millimetres. Interpolate clearance trilinearly. Test 513 equally spaced positions along the centre line including both endpoints.

The nominal optimum is the maximum distance between integer endpoints with at least 1.0 mm clearance at all 513 positions. The grading allowances account for uncertainty in locating the boundary from the 24 views. They do not change the nominal optimum.

The binary reward is 1 if the format is valid and both conditions hold, including equality.

- The absolute difference between the submitted length and the nominal optimum is at most six grid steps (6 × 0.228093852 mm).
- The smallest sampled clearance in the full-scan segmentation is at least 0.40 mm (1.0 mm minus a 0.60 mm boundary allowance).

All other answers score 0.
