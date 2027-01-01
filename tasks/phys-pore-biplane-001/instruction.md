# Two radiographs of a glass filter

A liquid passes through the pores in a cylinder of sintered glass. Two data products survive from the X-ray experiment. One contains transmission images taken from two directions. The other records tracer particles in an unknown local coordinate frame. **Recover the rotation from local tracer axes to the scan axes.**

## Measurements

- In `/workspace`, `view00.png` and `view08.png` are two projections approximately 85 degrees apart. Each is a 352 by 352 crop of 16-bit detector readings. These are transmission images through the entire sample. Higher readings usually mean more transmission. The density of glass is greater than that of the fluid. Expect a smooth background, noise and a dark path through the middle of the cylinder. The nominal glass cylinder diameter is 4 mm. A typical pore spans about 122 micrometres.
- Use right-handed numerical axes x,y,z in the scan. A scan unit is 24.4 micrometres, twice the detector sampling pitch. For view j use θ = 2πj/34, with j = 0 or 8 as indicated by the filename. To first order a point (x,y,z) measured from the scan centre projects to detector column 175.5 + 2(x cos θ + y sin θ) and row 175.5 + 2z. Detector pixel (0,0) is at the upper left, columns increase right and rows down. Allow for departures from parallel projection and small changes of the centre of rotation.
- `tracers.csv` gives observed positions (x,y,z) in local axes followed by velocity estimates (dx,dy,dz) in those axes. The length unit is one scan unit. All velocities use one common time unit. The mean flow goes towards negative scan z. Local flow may go in very different directions. Multiple observations can come from one particle. Consecutive rows need not be linked.
- Both frames are right-handed. For a local point p, the nominal scan position is R p + t, with one proper rotation R and one translation t. The local origin is within 28 scan units of the scan centre, and the observations lie within 55 scan units of that origin. Allow several scan units of residual registration error between the images and the trajectories. Some points may be close to walls or incorrectly tracked.

## Answer

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly the key `rotation`. Its value must be a quaternion [x,y,z,w] of four finite JSON numbers, scalar last. Use the active right-hand convention on column vectors, so the quaternion maps a local vector v to the vector part of q (v,0) q⁻¹. Both signs are accepted. The quaternion norm must lie in [0.5,2], inclusive.

The score is 1 if the squared cosine between the submitted quaternion q and the recorded quaternion g, (q·g)² / ((q·q)(g·g)), is at least 0.998097349 inclusive. This is approximately 5 degrees of rotation error. Every other answer scores 0, including a missing or malformed file, duplicate or extra keys, booleans, a byte order mark, trailing non-whitespace or more than 4096 bytes.
