For each mandibular molar present, locate the closest approach of the tooth to the ipsilateral mandibular canal in three dimensions. Include unerupted molars. Report one pair of voxel centres per tooth, tooth first and canal second. Use the whole tooth and the outer boundary of the annotated canal, not a nerve centreline. This is a reference-mask geometry task.

The six stacks in `/workspace/assets/` are named AL, AR, BL, BR, CL and CR. A, B and C identify examinations. L and R denote the patient's left and right. Use permanent FDI numbers 36, 37, 38 on L and 46, 47, 48 on R. Omit absent teeth.

Each stack has ten axial sheets named `<stack>_00.png` through `<stack>_09.png`. A sheet has four rows and four columns of adjacent 128 by 192 pixel slices. Indices are zero-based. In sheet j, tile row r and column c give z = 16j + 4r + c. Inside a tile, x increases rightward toward the patient's left, y downward toward posterior, and z increases superiorly. The local grid is 128 by 192 by 160 with isotropic 0.30 mm voxels. Use local [x,y,z] coordinates in voxels.

Write one UTF-8 JSON object to `/workspace/answer.json`. Its keys must be the six stack names. Each value must be an object keyed by present FDI numbers as strings. The value for each tooth has the form `[[<tx>,<ty>,<tz>],[<cx>,<cy>,<cz>]]`. Coordinates must be in-bounds JSON integers. Extra, duplicate or missing keys, floats and booleans are invalid.

Scoring uses Euclidean distances between voxel centres. A surface voxel has at least one of its six face neighbours outside its own label. For each tooth let d be the minimum distance in voxels between its reference surface and the ipsilateral canal surface.

- The two reported points must each lie within 5 voxels (1.5 mm) of the corresponding endpoint of **one common reference pair** whose separation is at most d + 2 voxels (0.6 mm above minimum).
- The separation of the two reported points must differ from d by at most 4 voxels (1.2 mm).
- All limits are inclusive. The score is 1 only if all tooth sets and pairs pass, otherwise 0.
