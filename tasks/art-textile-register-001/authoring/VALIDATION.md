# Two-head textile scanner validation

The task uses simulated records of a scan over full-resolution museum photographs. It asks for positions in these particular files and a calibration defined by the stated model. It makes no inference about the accuracy of a physical instrument.

## Reproduction

Run from the task directory with Python 3, NumPy, OpenCV and Pillow. The solution uses only NumPy, OpenCV and the six files under `environment/assets`.

    set -e
    tmp=$(mktemp -d)
    python3 authoring/rebuild.py environment/assets "$tmp"
    for name in footprint.csv readings.csv targets.csv
    do
        cmp "$tmp/$name" "environment/assets/$name"
    done
    cmp "$tmp/acquisition.json" authoring/acquisition.json
    cmp "$tmp/answer.json" tests/gt.json
    python3 solution/solve.py environment/assets "$tmp/audit.json" > "$tmp/solved.json"
    cmp "$tmp/solved.json" "$tmp/answer.json"
    cmp "$tmp/audit.json" authoring/diagnostics.json
    python3 authoring/ablations.py environment/assets "$tmp/acquisition.json" "$tmp/audit.json" > "$tmp/controls.json"
    cmp "$tmp/controls.json" authoring/ablations.json
    python3 authoring/regression.py
    python3 authoring/relabel.py

The forward generator checks the image hashes and fixes all survey points P, actual centers Q, sample permutations, faulty sites, donor pixels and calibration vectors before computing the corresponding noisy readings. The truth comes directly from these design parameters. The generator sums the pixel windows directly. The solver uses integer box filtering and has no access to design parameters in the input files. A third calculation uses Pillow, 64-bit summed-area tables and the acquisition log to check pixel and geometry constraints.

## Why the joint answer is unique

1. The three photographs contain 6,144,836 eligible pixel centers. For each of the 144 samples on each plate, compute the integer sum in every required square. Round each mean before subtraction and retain every even center satisfying all six inclusive error bounds.
2. The footprint is a bipartite graph with six row vertices and six column vertices. An intended site is an edge. The solver confirms by traversal that all 144 possible single-edge deletions give connected graphs. The independent calculation checks the eleventh power of each corresponding adjacency matrix with self-loops. All its entries are positive.
3. For each record and plate, sort IDs by number of matching pixels. At least one of the first two must be genuine. Search the first as a genuine anchor, then search the second excluding the first entirely. These cases partition all assignments, including when the smallest candidate set is empty. Enumerate every candidate pixel for the anchor, each of its 18 possible sites and all eight possible local frames.
4. A column or row step, after removing any head displacement, differs by at most 8 + 4 = 12 per component from [56, 0] or [0, 56]. For displacement dc columns and dr rows, let n = |dc| + |dr|. Each component of the actual measurement displacement differs from [56 dc, 56 dr] by at most 12 n plus 4 when n is odd. The two head terms cancel when n is even. All displacements on either image axis are bounded by 404 pixels.
5. Use these necessary displacement bounds to form a relation between the remaining IDs and intended sites. An edge requires at least one compatible pixel. An augmenting-path matching test rejects only cases with fewer than 16 disjoint further associations. Every compatible label and position remains available.
6. Initially all 25 head offsets are possible. For a given offset H subtract H in the local frame at every odd-parity site. Call the resulting grid B. Its coordinates are sums of row and column vectors. Fix the anchor row vector at zero and its column vector at the adjusted anchor pixel. Intersect the possible displacement ranges from the known vectors of each type. For each site, restrict candidate pixels to the sum of the two coordinate intervals and remove used IDs. When both endpoint vectors are known, the sum is exact.
7. An unsupported site forces the single omission if still available. More unsupported sites, or too few unused candidate IDs, rule out the branch. Otherwise choose a remaining site incident to a known vector, preferring the shortest list. Explore every surviving ID and pixel, assigning the unknown vector by subtraction. Also try omitting the site whenever permitted, even if it has possible matches. Connectivity after the omission guarantees that this reaches all vertices. Neighbor constraints enforce all adjacent step ranges by completion.
8. Require exactly one omitted site and one unused ID. Add H back at odd sites and check every Q against the plate margins. The faulty sample has no channel constraints. No information about its donor location is used. After each record, retain only head offsets that can satisfy that record on some plate. Since the head is shared this can never discard a joint solution.
9. The released inputs have one surviving H and one complete assignment of plate, orientation, optical grid, samples and fault per record for that H. For each step component of B let z be its deviation from the nominal value. A step calibration component t must lie in the intersection of [-4, 4] and [z-8, z+8] on the even integers. Intersecting these intervals across the eight records gives a singleton for each of the 20 components. Subtract their cumulative sums from B, transform back to image coordinates and check every recovered P against the margins.

The search considered 263 anchor pixels. Of 2,026 anchor, orientation and site hypotheses with enough local support, 1,646 passed the matching test, including 634 on incorrect plates. The search made 16,680 recursive calls. The resulting calibration and all eight records exactly reproduce the separately generated answer. The solver checks uniqueness explicitly and fails if any of the final intersections or assignments is ambiguous.

## Why the records must be combined

Give a hypothetical observer the entire actual grid Q of each available record, the correct orientation, plate, label assignment and H. There is still a choice of step corrections. For a fixed Q and H each scalar step component has an independent finite domain. The control script tests each possible even scalar value against all six parallel steps. All recovered centers lie at least 44 pixels inside the allowed region, so even a maximum displacement from ten steps and one head cannot invalidate a correction through the boundary rules.

The table counts feasible step calibrations under this extra information. The last column counts distinct answers for the **requested positions in the seven remaining records**, excluding the calibration vector itself. Every alternative preserves the observed readings and all published bounds.

| Record | Using this record alone | Omitting this record | Distinct remaining coordinate answers after omission |
| --- | ---: | ---: | ---: |
| R01 | 270,000,000,000 | 128 | 128 |
| R02 | 4,050,000,000,000 | 18 | 18 |
| R03 | 270,000,000,000 | 48 | 48 |
| R04 | 4,218,750,000,000 | 4 | 4 |
| R05 | 410,062,500,000 | 36 | 36 |
| R06 | 291,600,000,000 | 18 | 18 |
| R07 | 72,000,000,000 | 768 | 768 |
| R08 | 135,000,000,000 | 8 | 8 |

With individual calibrations 30 of 32 queried locations have multiple possible answers. Two queries at the grid origin are fixed because Q(0,0) = P(0,0). The acquisition program exercises the full step range across the survey. The reconstruction uses only the published bounds and requires no assumptions about how often an endpoint occurs.

## Additional controls

The Pillow check agrees with all 432 candidate counts and every genuine sample fits its actual optical center. Each faulty reading fits the recorded donor pixel. At its intended site's optical center it exceeds a channel tolerance by at least two units. The independent checks also verify the grid step limits, head displacement, even positions and margins.

| Method | Extra information given | Result |
| --- | --- | --- |
| Pair IDs with footprint file order | Correct record | 7 of 136 genuine site labels correct |
| Independent bounded-error lookup | Correct plate and genuine IDs | 10 of 136 genuine samples have only one possible pixel |
| Minimize each sample's squared residual | Correct plate and genuine IDs | True center strictly best for 22 of 136, among tied minima for 25 |
| Fit one affine map and snap to the even grid | Correct labels and intended P of all 17 genuine sites | 3 of 32 hidden positions exact |
| Use Q without calibration | All true optical centers | 2 of 32 intended positions exact |
| Joint reconstruction | Six input files only | 118 of 118 fields correct |

On the correct plate the median genuine candidate count is 44 and the maximum is 133,932. These checks test specific simplifications. They do not estimate model pass rates.

## Scoring and robustness

The verifier accepts regular UTF-8 JSON files up to 4 MiB. Key order is irrelevant. Array order, case and value types are significant. Duplicate, extra or missing keys fail. The 512 scoring checks test canonical and reordered correct answers, type substitutions, single-field changes, malformed data and unsafe file types. A separate relabeling run reverses sample IDs and target numbering and shuffles every table. Undoing those permutations reproduces every expected field. Only a fully correct response earns reward.

AI tools assisted with task design and programming. The generator, checks and diagnostics are provided for independent review.
