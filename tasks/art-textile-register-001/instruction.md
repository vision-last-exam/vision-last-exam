# Calibrate a two-head textile scanner and recover missing survey points

Eight survey records describe repeated decorations on three photographed textiles. Each survey used a locally deformed six-by-six grid. Half the sites went unmeasured, the sample labels lost their spatial order and one reading per record came from a different repeat. The same scanner took all eight surveys, but its calibration was lost. Recover that calibration, identify each plate and misplaced sample, and locate the intended survey points.

The museum photographs are real. The scanner, grid deformations, measurement errors and recording faults are simulated. No art-historical information is required.

## Files

- `/workspace/A.jpg`, `/workspace/B.jpg` and `/workspace/C.jpg` are the full plates with IDs A, B and C. Decode at native resolution with OpenCV IMREAD_COLOR and use the 8-bit green channel without color correction.
- `/workspace/footprint.csv` lists the 18 intended measurement sites for each record R01 through R08. Rows and columns both run from 0 through 5.
- `/workspace/readings.csv` contains 18 six-channel samples per record. Sample IDs 1 through 18 are arbitrary within each record. Each ID corresponds to one distinct footprint site. The assignment is unknown. File order carries no spatial information.
- `/workspace/targets.csv` specifies three unsampled sites per record in target order 1, 2, 3.

## Intended grid

Use integer pixel centers (x, y) with (0, 0) at the top left, x increasing rightward and y downward. Each record lies on one unknown plate. Its local coordinate frame consists of two perpendicular unit vectors U and V, each pointing along a positive or negative image axis. Rotations and reflections are both allowed. In the formulas below, [u, v] means the vector u U + v V in the current record's frame.

Let P(r,c) denote the intended survey point at row r and column c. The position P(0,0) and frame can differ between records. For each record the grid has the following steps.

    P(r,c+1) - P(r,c) = [a[c], b[c]]
    P(r+1,c) - P(r,c) = [d[r], e[r]]

Each column step is the same in every row and each row step is the same in every column. Successive steps can differ. The forward spacings a[c] and e[r] are even integers from 48 through 64. The transverse slips b[c] and d[r] are even integers from -8 through 8. All ranges in this task include both endpoints.

## Shared scanner calibration

The scanner has a systematic displacement error C[j] on column step j and R[j] on row step j, for j from 0 through 4. The second optical head adds a fixed displacement H at sites where r+c is odd. Each of these eleven vectors is a pair of local components [u, v]. Every component is an even integer from -4 through 4. All eight records use **the same eleven component pairs in their respective local frames**.

The actual measurement center Q(r,c) is

    Q(r,c) = P(r,c)
           + sum of C[j] for 0 <= j < c
           + sum of R[j] for 0 <= j < r
           + H if r+c is odd, or no head displacement if r+c is even.

Empty sums are zero. In particular Q(0,0) = P(0,0). The step errors accumulate from the grid origin. The head displacement is applied once at the indicated sites. Both P and Q at **all 36 sites** have even integer coordinates satisfying 22 <= x < width - 22 and 22 <= y < height - 22 on their plate. These rules also apply to faulty and unmeasured sites.

## Readings

For a genuine sample at site (r,c), the pixel window is centered at **Q(r,c)**. Let M(k) be the arithmetic mean of the green channel in the centered square with pixel offsets -k through +k on each axis, rounded to the nearest integer. The number of pixels is odd, so there are no rounding ties. M(0) is the center pixel itself.

The six channels d1 through d6 are successive inner-minus-outer differences of these rounded means at radii 0, 1, 2, 4, 7, 13 and 22 pixels, each with an additive integer error. For example, d1 is M(0) - M(1) plus error, and d6 is M(13) - M(22) plus error. Errors range from -2 through 2 for the first three channels and from -1 through 1 for the last three. Errors may vary independently. Use signed arithmetic without clipping.

Exactly one sample per record was replaced in full by readings from elsewhere on the same textile. Treat the six values of that sample as unconstrained. Each of the other 17 samples must obey the reading rule at a distinct site in the footprint. The remaining site is the intended site of the faulty sample. The foreign location is irrelevant.

## Response

Write a single JSON object to `/workspace/answer.json` with exactly nine keys, each occurring once.

- `calibration` is a flat array of 22 integers. Give the pairs C[0] through C[4], then R[0] through R[4], then H. Within each pair give the U component first and the V component second. Report the individual step errors, before accumulation.
- `R01` through `R08` each contain a twelve-element array in this order.

      [plate, faulty_sample_id, faulty_row, faulty_col, intended_x, intended_y, x1, y1, x2, y2, x3, y3]

All requested positions are **P in image coordinates**. The first pair locates the intended site of the faulty sample. The last three pairs locate targets 1, 2 and 3. Only plate IDs are strings. Every other entry must be a JSON integer. The score is 1 only for a completely correct answer and 0 otherwise.
