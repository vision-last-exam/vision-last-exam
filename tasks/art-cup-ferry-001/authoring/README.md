# Constructing Lantern Pool

A new mechanical artwork loosely inspired by floating wine cups at poetry gatherings. See NOTICE for background. This is a simulated kinetic sculpture. The pool is a relief surface with a decorative wave finish. There is no real liquid, obstacle avoidance or fluid dynamics model.

## Reproduce

In an empty scratch directory point `SRC` at this authoring directory. Use Python 3.11 with NumPy, SciPy, Pillow and OpenCV, a C++17 compiler and FFmpeg with libx264.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
c++ -O3 -std=c++17 "$SRC"/pool.cpp -o pool
for case in trial transfer show
do
    python "$SRC"/record.py "$case"
    python "$SRC"/audit.py "$case"
    python "$SRC"/film.py "$case"
    python "$SRC"/evidence.py "$case"
done
```

The recorder writes each independent physical log before imaging. It also writes gt.json for the show. Only show.mp4 (as garden.mp4) belongs in assets. The transfer performance uses a different load, schedule and camera azimuth. Supply additional zero-based frame numbers to film.py to inspect individual uncompressed renders. Evidence reads the logs only for validation and diagnostics, including controls that deliberately receive privileged information. Delete local measurement caches if repeating that diagnostic with a different encode. The actual oracle in solution/recover.py accepts only the delivered movie, with no authoring imports or cache.

## Mechanism

Use pitch as length unit, insert weight as force unit, seconds for time. An illustrative scale is 40 mm per pitch. Servo-driven carriers follow the circular rails under a nonmagnetic bed, moving their platforms without yaw. Couplings are ideal. Every permitted combination keeps the carrier centers at least 2 − √2 pitches apart (distinct wheel centers are at least two pitches apart). A resting berth beside an active wheel is at least √2.5 − √0.5 from its path. Radius 0.244 at the widest part fits. Posts are on integer intersections at least 1 − √0.5 from a trajectory. Their low collars have radius 0.048. The larger hub hardware is below the broad carrier skirt. Empty cups have equal mass and sum to zero first moment along every stroke. Decorations are counterweighted. Only the extra insert weights matter.

Write v for the first two components of world vertical in deck coordinates. The height of an in-plane vector r is v·r. A pair of opposite vertical springs gives −2k rrᵀv in first moment, a pair of viscous elements acts on the time derivative. Zero net torque about the pivot is equivalent to zero total in-plane first moment of the vertical forces since the deck never approaches vertical. In the model the common vertical offset of each pair cancels. The external coils are schematic skirts, with the central gimbal and damping linkage enclosed. Center reaction supports total weight. Inertial and dry-friction terms are omitted in the highly damped limit.

The recorder evolves

    C dv/dt + K v = −m(t)
    K = [[73.8, 10.8], [10.8, 73.8]], C = diag(34, 14).

Here m sums instantaneous planar ballast positions. Effective single spring constants 2.35 and 1.75 on the two diagonals at (±3,±3) give K. Calibration load changes are ideal steps. The rocker undergoes the shortest rotation giving the observed vertical. The modal integral in damp.py uses ten-point Gaussian quadrature within each frame interval. audit.py reconstructs the signed cycles separately, recomputes continuous loaded trajectories directly about the wheel centers, integrates with eight RK4 substeps per frame and checks world torque by cross products. This checks the same physical assumptions independently of rasterization and of the image inverse.

## Imaging

pool.cpp constructs all surfaces from triangles, including the two cast birds, tile ribs, lamps, gilded edges, lacquered ferries, hub plates and calibration stacks. It uses pinhole projection, a depth buffer, sampled directional shadow map, stylized diffuse and specular shading and two-by-two spatial supersampling. The high-albedo porcelain and enamel are painted with simplified ambient terms. No simulated lens blur, motion blur or audio. Individual frames are instantaneous. Texture on the deck moves rigidly with it. There are no cup-specific markings or overlays.

## Recovery

Locate the four corner inlays in the level survey and fit the fixed camera. Fit a shortest tilt to each exposure, then invert perspective at lid height to obtain positive evidence from sufficiently large visible porcelain areas. The dry calibration stacks apply four consecutive known first moments (−18,0), (18,0), (0,−18), (0,18). The four independent spring and damping coefficients follow from a least-squares fit to the changing tilt during this loading and its relaxation.

For any single stroke, let A be the sum of the initial radius vectors of loaded moving cups. Their signed tangential components sum to B. If the angle magnitude is θ then

    m(θ) = m₀ + A(cos θ − 1) + B sin θ
         = m₀(1 − sin θ) + m₁ sin θ + A(cos θ + sin θ − 1).

Consequently *all* possible actuator and payload histories have a linear representation involving only 25 rest moments and 24 radius sums per axis. Filter each basis through the calibrated first-order transfer operator and jointly fit the samples. The solver uses independent midpoint quadrature. Rest moments are integer pairs because all eight loaded positions lie on half-integer coordinates. The arc coefficients can remain free nuisance parameters.

Enumerate all distinct signed stroke layouts. Require every observed lid at selected phases to be close to some predicted center, with no penalty for unobserved centers. This is a relaxation, allowing even inconsistent point assignments under occlusion. The six phases are chosen for separating the two turn senses. At half-turn progress the two senses produce identical sets of centers. Generate every intermission subset compatible with its measured integer moments by meet-in-the-middle. Extend separately backward and forward through every surviving layout, retaining every moment-compatible transition and merging identical pairs of intermission and current state. The intersection certifies the answer when a single set survives. It does not establish unique commands or cup identities.

## What the error certificate covers

For the same physical apparatus, let D be the matrix mapping the 98 scalar coefficients to the 816 scalar measured slopes, and b the decaying response to calibration. Let hats denote parameters fitted from the public images. W consists of the first 50 rows of the fitted pseudoinverse. Apart from quadrature, the componentwise bound on recovered stop error is

    |W| 1 ε + |W(D − Dhat)| h + |W(b − bhat)|,

where ε bounds the error in each recovered slope component, and h has 50 entries of 18 and 48 entries of 4. The maximum sum along a coordinate is 6 × 2.5 + 2 × 1.5. On a moving wheel each of the eight signed radial components is at most 0.5 in magnitude. Thus the bound applies to every admissible load and signed program. If the bound plus the largest observed distance to the nearest integer is strictly below one, no *other* integer can account for that component. The optical gate is one-sided. If the retained lid centroids are all within 0.195 pitch of real centers, no true layout is ever deleted. The audit checks these assumptions against the continuous simulation record. The true coefficients enter the sensitivity audit only, after fitting and solving.

This is conditional identification of the scored set for the fixed sculpture under bounded observation error. It does not certify every possible material law, calibrator, renderer or alternative machine. Patches and corner ellipses are optical estimates. The log check and the changed-camera performance give empirical evidence for their accuracy. It would require additional work to extend such an inference to a build with backlash, dry friction or unknown inertia.

## Record and instance selection

PCG64 seeds 65061 (development), 65062 (transfer) and 65063 (scored) were fixed before simulation. Draw eight berths without replacement, then the 24 grouping, offset and direction decisions independently of the loading. No discarded runs. On the development draw, the initial undamped version revealed too much from isolated stationary samples. The final system adds linear viscous damping, a deeper gallery and uses only the three unobstructed inlays after installation. A rasterizer initialization issue found in the early prototype was fixed before measurement. No holdout runs were used to select the mechanism, tolerances or solver.

The archived physical_record.json is the pre-imaging show log. Frame coordinates always index the same individuals in launch order. The recorded stops are zero-based destination arrays, while the submitted answer uses one-based berth numbers. Hashes are SHA-256 from the original run (Python 3.11.14, NumPy 2.4.6, SciPy 1.17.1, OpenCV 5.1.0, Clang C++17 and FFmpeg 8.0.1). Numerical libraries and codec versions may change low bits.

| Record | Digest |
|---|---|
| trial.json | 06275c8f8bfbd196405cc7b13a11b5e6cc4f6b070b3548525c3ead62347669bf |
| transfer.json | 6413bfea3fb304f003d4007fee6efea7e4e15425d696e34b339b29a0425a1691 |
| show.json | 247e0931f2df33f223b4f2cdbc37a9477d6a2fd5e1c7f55afe793076f97a239e |
| garden.mp4 | bfdd900563bbc0955c5e7bbef9d510750c24f13389050bf5f9883d1b7c0a857e |

### An explicit adversary

Retain the exact continuous tilt response and disclose the real opening and closing loaded berths. Enumerating all layouts that preserve the two end moments and the initial radial sum of each stroke still admits six middle sets. The actuator schedules include one allowing a two-pair substitution in the middle. In its second stroke the nearest permitted lid center to the actual patch at frame 93 around pixel (975,573) would be around (990,520). The discrepancy on the lid plane is 0.748 pitch. This rejects the particular replay. The dynamic program handles every other replay, even if the alternative changes the endpoint sets.

Under the relaxed optical and integer-moment constraints there are 53,036 candidate sets at the break. Imposing constraints for one through four strokes on either side leaves 342, 42, 2 and 1 sets respectively. These are constraint counts after a full recording fit, not fits from truncated movies. Without any information on the load response, all 30,260,340 sets are possible since every program acts by bijections. With a uniform opening and no pictures, the best prior success probability is the reciprocal of that count.

### Recheck numerical bounds and shortcuts

After the three evidence runs in the same empty scratch directory, use:

```sh
python "$SRC"/quadrature.py trial transfer show
python "$SRC"/controls.py trial transfer show
```

The 24-point check changes reconstructed moments by less than 0.000009 in a worst-case row bound on the composed operator. The total conditional bounds below include a 0.0001 allowance. Use the values labeled **full signed operator**, which retain cancellation in the linear operator before taking absolute values.

| Measurement | Development | Transfer | Scored |
|---|---:|---:|---:|
| Largest observed slope error | 0.001214 | 0.001475 | 0.001105 |
| Largest observed stop error | 0.07068 | 0.07466 | 0.06487 |
| Largest gate needed at selected phases | 0.09829 | 0.10386 | 0.09597 |
| Bound plus residual at ε = 0.0020 | 0.87676 | 0.89575 | 0.87032 |
| True programs inside the 0.195 gate | 24 | 24 | 24 |
| Strokes with several compatible signed layouts | 21 | 24 | 24 |
| Surviving middle sets | 1 | 1 | 1 |
| Surviving sets with exact motion and endpoints but no cup observations | 5 | 3 | 6 |
| Correct layouts selecting one lowest-error visual template | 8/24 | 6/24 | 8/24 |
| Correct rest pairs assuming static equilibrium | 1/25 | 0/25 | 0/25 |
| Correct rest pairs using development coefficients on all performances | 25/25 | 25/25 | 25/25 |
| Hits selecting eight largest rectified frame-difference energies | 2/8 | 1/8 | 2/8 |

All error ceilings are rounded upward. The geometric observations were also perturbed independently at the four inlay centers by uniform noise of ±0.25, ±0.5 and ±1 pixel, three runs each. The largest observed moment discrepancy among the nine scored perturbations was below 0.200. These finite sensitivity tests do not establish a universal pixel-error guarantee.
