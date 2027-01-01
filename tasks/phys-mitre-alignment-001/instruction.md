# Mitre | Align a straightedge on a cluttered worktop

A camera sweeps over a different rectangular worktop in each of ten rooms. A survey gives metric camera poses and the dimensions of each worktop, but the in-plane orientation is missing. Recover the signed direction of the width axis in each room. This is the desired mounting angle of a straightedge.

## Survey

All input files are in `/workspace/`.

A.mp4 through J.mp4 are separate 960 × 720 pinhole renders with 48 frames each, numbered from zero. The worktop remains fixed. Objects obscure parts of the surface and table corners can leave the field of view. The clips include reflections, antialiasing and compression. The orientation of the grain or other surface decoration is not specified.

Each letter in survey.json gives an intrinsic matrix K, a sequence T and the measured size [width, depth] in metres. T[i] transforms a point from camera coordinates in frame i into a local right-handed survey frame for that room. Use homogeneous column vectors and metres. Poses include small floating point errors. Camera axes are right, down and forward. The image origin is the top left edge. Pixel (column i, row j) has center (i+0.5, j+0.5). There is no distortion.

## Worktop

The top face lies on Z = 0, with Z pointing up. The origin estimates its center to within 13 mm along each horizontal coordinate. Let C = [X,Y,0] be the unknown true center. Define

    u = [cos θ, sin θ, 0]
    v = [−sin θ, cos θ, 0].

The top face has corners C ± (width/2) u ± (depth/2) v. The signed angle θ is between −12 and +12 degrees. Width runs across the view from left to right at the beginning of a sweep. The requested orientation is the angle of the physical worktop in the survey frame. Do not report an angle measured directly in the image.

## Answer

Write `/workspace/answer.json` as a JSON object keyed by the ten uppercase clip letters, with one signed number in degrees per letter. Across the ten angles the root mean square error must be at most 0.05 degrees. No absolute error may exceed 0.10 degrees. Keep sufficient decimal places.

Use a single UTF-8 JSON object with exactly the keys above. No duplicate keys, extra fields, booleans, strings as numbers or nonfinite values. The file must be at most 1 MiB. For each answer use a finite JSON number in [−12, 12] degrees. The verifier compares the submitted decimals directly, without rounding. Use at most 100 decimal digits and a base-ten exponent of magnitude at most 100 in each literal.
