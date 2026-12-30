# Construction and audit

This is an invented instrument. There was no real experiment or human observer study. The task uses 192 cam staves, 191 intermediate witnesses and one rigidly indexed drawing mechanism. No original board image exists. See NOTICE for background.

## Reproduce

Run from the task root with Python 3.11, NumPy, SciPy, OpenCV, Pillow and FFmpeg with libx264 on the authoring machine. The solver and verifier do not call FFmpeg on the command line. Use a fresh directory, indicated by `$base`.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python authoring/record.py "$base/raw" 643892113
cmp "$base/raw/result.json" tests/gt.json
python authoring/expose.py "$base/raw" "$base/inspection"
python authoring/check.py "$base/raw" "$base/inspection"
python authoring/controls.py "$base/inspection" "$base/raw"
VLE_WORKSPACE_DIR="$base/inspection" sh solution/solve.sh
```

The record stage generates the full stock field, the two-stud mounting ledger, all cut depths, the microscope orientations and the rack shuffle. It integrates signed heading and feed by tracking the two contact release positions and writes the entire stroke history and answer before any exposures. Ledger columns are ordinal, two lift positions, two firing flags, unit heading vector, pen coordinate pair and squared radius. The retained pre-exposure hashes are in sha256.txt. The exposure program checks the freshly produced hashes. Exact binary fields, JPEG and H.264 encodings can vary with math and codec builds. The discrete ledger is the primary truth. No generated ticket or media is needed from outside this directory.

## Material and instruments

In the x direction a 2.304 m stock model is sampled every 0.25 mm. Ten local cylindrical growth layers have independent widths, deflections, tangent and curvature variations with correlations along the grain. Their shared lean supplies common figure. Each layer is specified by

```
z = b(x) + g(x) (y - 9) + c(x) (y - 9)^2
```

The quadratic term approximates a ring locally. Parameter files use the last axis for b, g, c and thickness in that order. A stochastic model of a clear figured billet is used. It has no knots, layer births or unmodeled slip. The 1 mm gap provides two 0.25 mm kerfs and a 0.5 mm sacrificial sheet. The optical microscope records its midplane, approximating a thin transmitting section. The surface contrast is a Gaussian density profile with fine flecks, rays and independent short-range roughness. The orientation of each detached specimen about z is unknown.

For each hand-planed corner, a changing h gives an oblique surface that cuts through the growth volume. A brushed latewood ridge leaves a depression in a mold. Along the camera axis the mold height is h − u less the local relief, with added fine roughness. Surface normals follow from the two height derivatives. A high key and fill produce Lambertian contrast with a narrow highlight. Projection is telecentric. Multiple scattering, interreflection and cast shadows in the microrelief are neglected. The narrower negative is always viewed from its own zero edge toward increasing u. Its two paired sides have opposite relationships to y. No point of a negative belongs to any surviving slip.

The separate inspection camera sees eight mounted, dressed staves at a time from a common orthographic direction. The film turns true solid carriers and machined studs on spindles, using analytic surface intersections, directional light, a polished-metal approximation, simple contact shadows and twofold spatial supersampling. Matched collets, inlaid shoes and protective returns are interchangeable. The finish is not the wood to be rejoined. Neither file order nor the rack's running order identifies circumferential position. The footage supplies actual positions of the dogs. The idealized downstream mechanism uses developed arc length, exact high spans and instantaneous strokes without compliance, backlash or inertia. It is an indexed construction, not a dynamic model of friction.

## Reconstruction and exclusion

The reference extracts ten tracks from narrow strips. It follows dark centers in a transverse image and positive brightness derivatives on the negative. Measured silhouette widths straighten the latter into fractional depth. A robust quadratic trace continued to the lip determines the actual tangential coordinate at each band. In the optical field a weighted centroid across the ridge refines the center line. Curvature regularization uses the stated radius estimate. For each turnover, substitute the two sets of measured tangential depths into this fitted surface. No repeated template crosses a join.

For breadth, a band of standard deviation s smoothed by a Gaussian of width t gives peak second derivative magnitude proportional to s/(s²+t²)^(3/2). The first derivative of a raking-light band approximately measures the same signal. The ratio for t = 0.25 and 0.55 mm removes amplitude. The affine scale correction for negatives was calibrated on two separate billets. These are metrology checks conditional on this material and camera, not general thresholds for timber.

For each slip try every turnover and every ordered pair of distinct physical staves satisfying both per-port bounds. The exact search requires one placement per slip and at most one use per incoming and outgoing lip. Closing a cycle is impossible in the uncut stock. A cycle-free selection of 191 directed edges on 192 vertices with both degrees bounded by one must be a single path. No selected pose, orientation or ordering is read from authoring. The independent drawing replay uses only relative early/late settings. A late-to-early transition on one track spans 6 mm, so its second stud cannot produce another lift. All other spacings on that track exceed 8 mm. Simultaneous fresh contacts are processed in turn-before-feed order.

## Locked tests and controls

Calibration seeds 64011 and 64012 used full sets of staves. The largest ten-band RMS discrepancies were 0.1054 and 0.1129 mm for centers, 0.0574 and 0.0552 mm for breadth. Freeze at 0.150 and 0.075 mm before transfer. Reproduce the independent transfer using seed 64013 and `--hardness 1.15` on the record command. The only change is 15% greater curvature modulation. All 382 true lips and five other candidates survived. Exactly one path passed and its pen state matched the ledger. The first different drawing required scaling both limits by 1.5613 or more. The same 192-part trial size was retained without filtering.

The scored billet was generated once. Its largest corresponding discrepancies were 0.11563 and 0.06272 mm. Of 146,688 individual directed comparisons (191 × 2 turns × 2 lips × 192 staves), 384 qualify, all 382 true ports among them. Only one complete solution passes. Adding a quarter pixel or subtracting a quarter pixel from every measured negative center retained one solution. Across all exact assemblies the first different drawing requires relaxing both limits by a common factor of at least 1.7105. The audit searches observed breakpoints in increasing order, exhausting the feasible solutions before the first discrepant drawing. It does not assert that every conceivable wood field has this distinction.

A direct inspection example is slip 191, the fifteenth bay of slips-12.jpg. Compare the departing lips of stave 133 (relief-17.jpg bay 5) and stave 47 (relief-06.jpg bay 7). The seventh band of the first hits pixel (1052, 788) with continued center near row 788. The second hits near (1529, 777), while continuation to that lip predicts row 788.5. Across all ten lines the center errors are 0.0895 and 0.2566 mm RMS. Interchanging those staves alone changes the drawn result. Locally admissible alternatives using stave 27 for slip 76 or 151 both fail the global fit.

Simple edge correlation using one optical profile and one derivative profile recovered both endpoints for 19/191 slips. Matching by calibrated position with a straight, uncurved growth model plus assignment reached 167/191. Important limitation — after correct curved continuation even a constant-depth bevel approximation plus assignment got 191/191, on both transfer and test. With the true depths, the sophisticated local positional predictor alone found the true neighbors. The width and global checks provide a certificate, and are not all necessary for point prediction. The movie alone in inspection order, all studs early, ignored latch overlap, reversed priority, and assigning staves to swapped neighboring casts all gave incorrect drawings. The smallest absolute brass-to-slot red-channel contrast was 94.92 levels on 16 × 16 patches. Among 20,000 seeded random permutations preserving the measured settings, 73 got the final coordinate alone and none got the full response. This is an empirical control. A uniform guess of the final coordinate alone among integer pairs in the allowed bounding square succeeds with probability 1/385². No blind agent or human results are claimed here.
