# Locate one pulmonary nodule

The 32 consecutive axial chest CT sections in `/workspace/assets/z_00.png` through `z_31.png` form one volume. Find the center of the single 5-9 mm solid or part-solid pulmonary nodule marked by all four readers. Report a point in its central bulk. Trace apparent candidates across sections and in orthogonal views to distinguish a focal opacity from vessels, bifurcations and airway walls. No diagnosis is requested.

Read the grayscale PNGs at their native unsigned 16-bit depth. Each voxel has HU = int(DN) - 32768. In-plane spacing is 0.626953 mm per pixel on both axes. Consecutive sections are 1.25 mm apart. Use the displayed orientation without undoing any rotation.

Write only the following JSON object to `/workspace/answer.json`, replacing each placeholder with an integer.

```json
{"nodule_xyz": [<x>, <y>, <z>]}
```

Pixel centers are zero-based. The top-left center is (0, 0), x increases rightward and y downward, both from 0 to 383 inclusive. z is the filename index from 0 to 31 inclusive.

Score 1 requires an in-bounds point within Euclidean distance **<= 8 pixels** in the image plane and **<= 2 sections** in absolute z difference from the reference center. The reference is the nearest integer voxel to the centroid of the region shared by at least three reader masks. All other answers score 0. Use a single key exactly as shown, with no extra or duplicate keys, floats, booleans or nonstandard JSON values.
