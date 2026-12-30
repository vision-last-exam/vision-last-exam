# Amber Fall laboratory notes

This is an idealized kinetic sculpture. Everything was generated locally. The apparatus, ornamental reliefs, scene, camera synthesis, inverse problem and solution are original to this task. GPT-6.3 Astra High was used in Codex. There has been no claim of a physical build, unaided-human trial or successful independent model test. The references in NOTICE cover history, elementary angular momentum and cable transmission only.

## Reproduction and separation of evidence

Run in a writable copy of this directory with a C++17 compiler, Python 3.11, NumPy, SciPy, OpenCV, Pillow and ffmpeg with libx264. Only the four Python numerical and imaging packages are needed in the actual task. No data are downloaded. A clean directory named run is assumed.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
mkdir -p run/assets
c++ -std=c++17 -O3 -shared -fPIC glass.cpp -o glass.so
python3 drop.py 701203711 run/history.npz
python3 harness.py 701203711 run/shape.npy
python3 plate.py run/history.npz run/shape.npy run/assets
python3 film.py run/history.npz run/assets/canopy.mp4
python3 integrate.py run/history.npz run/assets/exposure.png
python3 ../solution/recover.py run/assets --verbose
python3 audit.py run/assets run/history.npz run/shape.npy
python3 stress.py run/assets
```

The answer is the one-based version of the inlet draw in history.npz, saved before the camera ran. The included physical record contains the original inlet draw, roller orientation, comb permutations, gate arrivals, signed angular momenta, moments of inertia, gravity-free amplitudes, binary breaks, frame times, signed rotations and fracture times. Untripped units have a fracture-time sentinel of 100 s. shape.npy is an intermediate 3D geometry array in the reproduction commands. It is regenerated from the same seed and a separate shaping stream. Encoder, math library and compiler differences may change byte hashes. Checks against this record happen in audit.py after the optical inverse, with no access from the solver. Neither the seed nor any simulation data are in the agent environment.

The 36 choose 5 initial states are equally weighted before inspection. A single blind uniform choice has probability 1/376992 of matching the five numbers. All units and exposures from the single precommitted draw are retained. For disjoint calibration substitute seeds 701203701, 701203702 and 701203703 in both commands, each in a fresh directory. The generator samples the slot permutations in overlapping fabrication bands. Neither the bands nor a randomness prior are used by the inverse.

## Original ambiguity and post hoc measurement

This task was repaired after the first optical test, before any independent model trial. Neither the instance, the set-valued inlet scoring rule, the observation tolerances nor any original camera frames changed. The initial single-branch reference inverse stopped on one unresolved optical pairing. Enumerating both possibilities exposed two physically indistinguishable initiations in the original evidence. One exchanged inlet changed six first-tier pocket arrivals but left all first-tier **activations** unchanged. From tier 2 on, not one arrival changed. This makes timing refinement on the existing film useless.

The added measurement is explicitly post hoc. The difference in first-tier middle drops was known when choosing the instrument. The instrument and its settings were then fixed, verified on three disjoint calibrations, and applied to the same recorded physical trial. This design is not a held-out estimate of the frequency of unique apparatus draws. The original material and its ambiguity remain reproducible by omitting exposure.png from the analysis. The same two inlet sets are printed in the film-only section of audit.py.

The new optical stack aligns the same 256 by 380 upper region across **every** first-tier port. For each of local frames 0, 16 and 58 the 36 linear sensor arrays are averaged and rounded to nearest. The input images are individually quantized by the same stationary camera. Inside the initial ball footprint, every occupied pixel is identical across ports and every cleared pixel is identical across ports. The per-port quantization is thus already present in the two reference levels. In the middle exposure the cleared fraction is the number of triggered middle gates divided by 36. For average red levels A, B, C in chronological order, measure 36(A−B)/(A−C). With the mixture fraction in [0,1], a final rounding error of at most half a unit per level changes the implied count by at most 36/(A−C). The predeclared minimum contrast 140 therefore bounds error below 0.258 balls, inside a 0.30-ball internal diagnostic and comfortably short of the midpoint between integer readings. No floating quantity is graded.

## Mechanics

The stage clock first permits gate preselection by internally sliding pull cables inside stationary housings. Each spring-powered tow bar works independently, in parallel. Gate storage isolates the simultaneous release from cable propagation time. Springs supply the next three pulls. There is no assumption of passive energy multiplication. The jacket geometry, independent bearing and ideal gate are a model. Coulomb drag, backlash, spring motor internals, contact compliance, local stress propagation and random fracture are omitted. The photographs are service views with case skins removed and magazine balls docked. The film shows inspection ports with the case fitted. Positions on the bearing and relative pocket offsets persist across these views.

Write signed rightward lever arms as r. Falling from 0.162 m gives speed v = sqrt(2gh). A fully inelastic encounter with a freely turning capture shaft deposits signed angular momentum J = v sum(m r), summed over arriving balls. All three possible magnitudes m |r| are 0.00016 kg m. The left and right contributions oppose one another. The middle contribution points away from the pivot. After the collision the moment of inertia is I = 0.000032 + sum(m r²) in SI units. Gravity drives the turn in the same direction as the net impact through the stop. The equation is

```
I theta'' = g cos(theta) sum(m r) - 0.005 theta
theta(0) = 0
theta'(0) = J/I
```

A zero net impulse also balances gravity exactly. For a nonzero impulse the smallest possible gravity-free amplitude |J| / sqrt(0.005 I) exceeds 0.60 rad, beyond the stops at ±0.315 rad. The forward simulation writes this energy test, then separately checks it against integration at 0.1 ms increments. On hitting a stop the axle catches. The spring splits the rosette at the brittle connection, sending two rigid halves on ballistic flights with opposite lateral speeds and spins. Impact and the controlled return are separated. The receiver unloads behind the cowl, and a powered smooth cam recenters its counterbalanced wing. The rosette cannot repair itself during the run. Half motion is prescribed by release velocity and constant spin, ignoring air resistance and small internal chips. It is a one-shot threshold element, not a continuum fracture prediction.

## Camera and cable fabrication

The custom CPU renderer uses finite-radius capsule intersections, triangles, normal shading with two directional lights and highlights, depth testing, and four subpixels per sensor element. The orthographic oblique stills include rectification to common comb scale. Jacket cross-sections in camera space have constant apparent gauge. This line-rendering approximation simplifies cross-sectional foreshortening. The tiny collar reliefs are cosmetic. The aperture of each desk camera is idealized as a sharp projection. The film uses short global exposures and no audio. Many contacts stay fully concealed.

Let t run down one span. Set S = 3t² − 2t³, B = 16t²(1−t)² and C = 3(2t−1) B. The workshop family is exactly

```
x = x_start + (x_end - x_start) S + b B + c C
z = a B
```

The value and slope constraints at the endpoints and midpoint specify a unique quintic. B has midpoint value 1 and zero midpoint slope. C has zero midpoint value and derivative 6 per span, giving |c| ≤ 0.0525 × 400 / 6 = 3.5. We know |a| ≤ 175 and |b| ≤ 69. Each camera thus has its own effective bow b ± 0.42 a but shares c. The shop permits the additional waviness in the prompt. The generated wire includes a local varying displacement bounded by 1.8 B. The renderer uses 4 mm centerline steps. A conservative interpolation error for the nominal projection is (6 × 608 + 32 × 150 + 96 × 3.5) × 0.01² / 8 < 0.11 mm. Interpolating the waviness bound costs less than another 0.001 mm. Both fit inside the 0.2 mm allowance. Depth choices are screened for physical clearance. audit.py independently checks inter-sleeve point separation on a 1 mm mesh and the actual nearest-center four-neighbor camera contract on every specified scanline, including occlusions.

## Identification certificate

The solver uses only photographs, film and the tolerances in the problem. In each image and span it keeps every allowed endpoint pair and starts with the full bow and skew parameter box. The interval of predicted abscissas must intersect the union of candidate core pixels on that line. The implementation relaxes this further by rounding, outward padding and allowing a different supporting core on each line. A failed test discards the whole parameter box. It never requires a single choice of sampled parameters to be exactly correct. Surviving boxes are bisected along their larger dimension. Intersections between eye constraints use equality of skew and interval bounds on the sum and difference of projected bows. Each forced one-to-one edge consumes its two sockets. After bounded refinement, the solver enumerates every residual perfect matching and unions the feasible inlet sets. It never needs unique subpixel shapes.

The image-derived support feet determine the side of the middle pocket. Film frames 15–17 and 28–30 relative to each 64-frame shot distinguish middle drops and signed torsion stops. The final inverse does not integrate the author's motion model. It enumerates five-element sets, composes the observed cable runs, takes the signed difference of incoming unit moments at each shaft, and retains histories agreeing with all observed events and the additional first-tier exposure described below. A unique feasible set suffices even though the unused subtleties of the timing may carry information. Inspect audit.py for alternative sets, nearest disagreement locations and the one-eye screening ablation. Extra surviving edges in one view are failures of that necessary screen to exclude them, not proof of complete physical aliases.

## Evidence on the frozen media

The two oblique directions taken separately leave 175 and 164 additional candidate edges under the conservative screen. Jointly 4,534 of 4,536 span links are fixed. In tier 7, span 4, the relaxed screen allows ferrules 58 and 60 to feed 67 and 68 in either order. Both optical branches lead to the same unique answer, across all 376,992 inlet sets per branch. This is a statement about the inlet set. It does not certify that every branch is mechanically realizable. The loaded, mixed and empty levels are 244.88, 195.10 and 21.00 in the specified red ROI. The resulting count is within 0.005 of an integer. Decoded RGB shifts of −4 or +4 units preserve the unique result. On all relevant free-span scanlines the minimum sampled cross-neighbor red intensity is 101. A zero-bow least-cost matching recovers only 718 of 4,536 links and its strongest five-bar prediction gets two right. The any-hit mechanism cannot explain all visible events.

The table counts distinct inlet sets passing an event-level test, with assembly photos always available. In the shot rows only the specified motion evidence is used. Neither single-camera extra edges nor event-level competitors alone are proof of physical non-identifiability. The original two histories are a stronger counterexample because the motions depicted by the original camera are identical after the hidden merge.

| Evidence | Cal 701 | Cal 702 | Cal 703 | Trial |
|---|---:|---:|---:|---:|
| Integrated first-tier exposure alone | 40880 | 99225 | 72820 | 21522 |
| Late motion, no extra measurement | 1 | 1 | 1 | 2 |
| Tier 5 shot and exposure | 32 | 153 | 145 | 70 |
| Tier 6 shot and exposure | 3 | 714 | 3 | 5 |
| Tier 7 shot and exposure | 7 | 63 | 8 | 14 |
| Broken rosettes and exposure | 1 | 4 | 2 | 1 |
| All measurements | 1 | 1 | 1 | 1 |

The final rosette states plus the integrated image suffice on this draw once the physical routes have been reconstructed. The signed dynamic evidence is an additional cross-check here. No claim that every film frame or each motion cue is indispensable is intended. For example, a central strike without a turn is possible in the fifth tier when angular impulses cancel. 
