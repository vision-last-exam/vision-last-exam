# Guipure sleeve inspection

Original controlled simulation, developed with GPT-6.3 Astra High in Codex. No photographic source, music, external artwork, copied patterns or human performance claim. See NOTICE for historical context. The V&A article illustrates motifs with raised outlines, bars and picots. The three-ring seam, modular sleeve and inspection instrument are inventions. This is a restoration exercise based on strand continuity in a designed textile. It does not purport to identify period lacemaking practice.

## Reproduce

From the task directory in a writable checkout. Tested with Python 3.11.14, NumPy 2.4.6, SciPy 1.17.1, OpenCV 5.1.0 or compatible OpenCV with FFmpeg, Clang 21 and FFmpeg 8.0.1 including libx264. Different encoders may change the bytes. Use the supplied file to reproduce the pixel audit. The solution needs only the standard image dependencies of the task environment.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
mkdir -p case
python3 authoring/loom.py case 651927
python3 authoring/check_record.py case
cmp case/fabric.json authoring/fabric.json
cmp case/gt.json tests/gt.json
c++ -std=c++17 -O3 -shared -fPIC authoring/wheel.cpp -o wheel.so
python3 authoring/studio.py case 96 3 30
python3 authoring/projection.py case/fabric.json
mkdir -p replay
cp environment/assets/drum.mp4 authoring/fabric.json tests/gt.json replay/
python3 solution/sight.py replay
python3 authoring/audit.py replay
python3 authoring/alternative.py replay
python3 authoring/blind.py
```

The generated inspection is 288 frames in 48 seconds, H.264 YUV420p, 1280 by 720 at 6 Hz. The distributed file is 25,621,983 bytes with SHA-256 `2d01c7303f32d28a1437318bc556f245a4421360f7bbbb3a3dca86824a788a2b`. The display uses one different square per three successive exposures. Panel i is centred at zero-based frame 3i. The displayed order is independent of placement. All photographs are simulated and none are withheld for grading. The case directory includes raw inspection crops solely for author diagnostics. They are absent from the environment.

## Physical record and forward process

The lock and sampling notes precede the trial. The workshop log in fabric.json fixes all joints, three four-arc rings per seam, original draw routing and the shuffle and poses of the dismantled panels. For each seam the twelve positions are divided uniformly into three groups of four. A cyclic order in each group gives alternating arches to each side. Every panel independently receives one of the three possible draw passage pairings. The maker traces from free ports first, then traces the closed remainder. The original record and route sizes were written and hashed before rendering. check_record.py independently undoes the shuffle and quarter turns, walks each of 2,160 tip starts to verify return after four arcs and recomputes the draw lengths with disjoint sets. The image solver has no access to these records. The composed physical count is discrete. There is no inferred metric length or sub-pixel scoring.

Units are tenths of a millimetre. The pitch of each lace mount is 648. Gold stops support the strand ends. Thin couching, diagonal stems, floral eyes, hems, broad plied cords and raised central casings are separate curves. On each side a random pull order respects containment, so nested arches can clear one another. The nominal half-hoops have rounded shoulders with independent draw distances, then the pin bed produces a smooth transverse and bias distortion. Six relief levels, 3.15 units apart after the run-in, separate cords at crossings. Filament ridges follow the path. In a panel view an elementary cream cord is about 7.7 pixels wide. Access channels are shown at the central switch and at the edge mouths. The radial links inside the foundation are implicit, with their connectivity specified in the problem. This is a geometric and kinematic model. It approximates compression with flattened cord profiles and uses no yarn-scale elasticity, friction or scattering simulation.

The cylinder has circumference 648 times the square root of 65. In unrolled mount coordinates its circumferential vector is (8, -1) pitches. A rotation and a simultaneous axial feed move the next square to the optic axis. In local coordinates (u along circumference, v along axis, h radial relief) the renderer forms ((R+h) sin(u/R), v, (R+h) cos(u/R)-R), then rotates the sensor axes back. It depth-tests short projected cord sections against the backing with a rounded footprint, radial thickness approximated as 40 percent of full width, directional shading, twisted highlights and a local contact shadow. Elements on the periphery outside the strip are simplified. The camera is orthographic. projection.py checks all 5,400 pairs of main arches within a side on the centred views against endpoint interleaving. It found 1,908 projected crossings and no discrepancies. The closest non-crossing pair of projected centrelines is 12.736 pixels apart, about 5 pixels of clearance before compression. This is a check on the vector model, independent of the pixel extraction test.

## From images to an assembly

1. Recover the central passages by comparing the green-minus-red signal on the two possible upper bends and the central straight-through overlap. In crop coordinates the three patches are centred at (388,332), (360,360) and (332,332). The smallest gap over the second-best signal is 43.82 levels. The blue-channel bright fraction in a tip strip separates the hem ornaments (at most 0.156) from ordinary edges (at least 0.364). These easy measurements leave the ring connections unknown.
2. Collect broad, locally sustained cord strokes with a bank of oriented footprints. The finer thread in the same material complicates segmentation. Use the central observation and the two adjacent obliques when present. An approximate registration from panel pitch and curvature keeps the tips in order. Test nine brightness and support settings. Preserve alternatives.
3. Each arch cuts the inspection sector in two. The twelve consecutive gaps along the outside of the sector have binary side memberships in those cuts. Their Hamming distances are the minimum numbers of cords to cross between pairs of gaps. The lower bound is separation. For simple arcs meeting at most once, a shortest route never needs to cross a cord twice. A detour crossing it twice can be replaced by following just beside the intervening arc, since every other cord crossing that subarc must have crossed the detour and crosses the subarc at most once. Thus the region adjacency graph gives those distances. Uniqueness also follows by taking a mixed second difference at each pair of consecutive gap transitions. Only the two tips of the same arc change the same membership bit.
4. On pixels, approximate this dual graph by filling tiny background islands and measuring interface strengths between regions via a distance transform. The gaps alternate parity. Propagate parity through strongly adjacent faces and discard shortcuts between like-coloured faces. This step is an estimator and can err. Retain a whole measurement only if its 66 inferred distances equal the signature of one of the 10,395 possible pairings. The dictionary directly checks all those signatures are distinct. Union the retained proposals over views and mask choices.
5. For each proposed neighbour use the two tip involutions in a common seam order, reversing one list. Their product takes two steps around a ring. The three required four-arc components are equivalent to commuting involutions disagreeing at every tip. A single fixed point would give a two-arc component. Search all rotations and placements consistent with this condition, enforcing uniqueness of panels and the cylindrical closure. Place the earliest filmed hem panel with that hem facing north in the first column. Translation and the simultaneous 180-degree rotation of the unrolled sleeve always permit this. A reflection is forbidden.
6. Finally form a graph whose vertices are individual central passages. Join the corresponding two vertices at each internal seam. Each path or cycle is one route. Its size is its vertex count, measured independently of the forward tracing order.

## Exclusion and controls

The actual pairings are present in all 360 candidate sets. Of these, 122 have multiple interpretations. The unconstrained local matching relation admits thousands of directed candidates. Exhaustive placement gives one layout in 394 recursive visits. Even allowing *any two* of the 180 seam constraints to be omitted leaves one layout across all 16,110 choices in 7,246,920 visits. This is an exhaustive statement conditional on the visual candidate sets and measured hems. It does not assume those estimates are infallible on arbitrary textiles. The forward record verifies inclusion of the true observations. The even and odd settings taken separately both recover the jacket. An unused validation case (seed 81263, CRF 31) also has one solution under any two seam omissions. The two development films used CRF 30. The control log includes cases where a two-seam omission admits a second placement.

At frames 80–82 follow the left side of panel 27. Count tips clockwise from zero, bottom to top. Arches 0–8 and 2–7 nest. A frontal-mask bridge instead gives 0–7 and 2–8. The two obliques each favour nesting under every setting. The opposite side on panel 1, right edge at frame 3, gives a further test. The swapped reading would yield a ring of eight arcs and a ring of four, violating the seam. The full centre-only extraction admits no exact assembly, though this alone does not rule out better single-view methods.

A globally closest incorrect repair under the union of observed joins is to change the north-facing side of panel 76 from side 1 to side 0. It changes draw results and violates just three seams. The two-omission exhaustion excludes anything closer. The failed contacts, using sector number 4 times panel index plus clockwise side index from north, are (175,307), (305,8), (306,91). Compare the bottom of frame 228 to the left edge of frame 66. The proposed last join produces rings of eight, two and two arcs with no alternative pairing for either side.

The reflected image similarity shortcut in audit.py finds 7 of 360 directed partner edges at rank one. The median true rank is 141. A single frontal mask omits 9 true half-seams and admits no complete layout. Removing the central evidence allows at least 98 alternative answers by changing one centre at a time. Removing the arch evidence while keeping the centres allows at least 33 by individual interior turns. These are lower bounds. The video carries no sidecar data, captions, recorded indices or timed answer labels. blind.py independently generated 20,000 pairs of channel assignments, with zero equal answers. Under the uniform generator the one-sided 99% binomial upper confidence bound on collision probability is 1 - 0.01^(1/20000). The largest single-answer probability is bounded by its square root, about 1.52% at the same confidence. This is a model-based statistical check, not a proof against all shortcuts.

The principal risk is that a sufficiently strong automatic tracer plus global assembly could still solve the exercise. No human or blind model result is asserted here.
