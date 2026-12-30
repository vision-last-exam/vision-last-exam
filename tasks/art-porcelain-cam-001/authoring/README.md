# River Tower workshop notebook

## Provenance and design

This is a controlled tracing of a mechanical cabinet in simulation. The lacquer model and its porcelain translations use purpose-written artwork. The Met's [landscape jar](https://www.metmuseum.org/art/collection/search/42254) and [lotus scrolls](https://www.metmuseum.org/art/collection/search/48640) provide ceramic context. The engineering precedent is the relative rotation and axial travel of a cylindrical follower described in [US20100109240A1](https://patents.google.com/patent/US20100109240A1/en). No reference image or design drawing is imported. The opposing cams, discrete centered pockets, interchangeable finishes, study and cutaway are inventions. The final scene uses a separate fixture with a gap, a practice track and a descent. Its sectors cannot identify inventory in the scored lining.

The perceptual challenge is restoring one functional object across different representations. The seam geometry is rotationally ambiguous without the exterior. Each exterior subject is shared by eight pieces. Some interchangeable edge patterns hide different interior cuts. Only the combined motion is scored.

## Reproduction

Run from a writable temporary directory. Set A to the absolute path of this authoring folder. The film build also needs a C++17 compiler and FFmpeg with libx264. The optical solution and verifier have no compiler, external decoder or authoring dependencies.

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
c++ -std=c++17 -O3 -shared -fPIC -o render.so "$A/render.cpp"
for i in 6751 6752 6753
do
    python3 "$A/craft.py" "$i" "$i.json"
    python3 "$A/witness.py" "$i.json" "key-$i.json"
    python3 "$A/film.py" "$i.json" "$i.mp4" 28
    python3 "$A/evidence.py" "$i.mp4" "$i.json"
    python3 "$A/angles.py" "$i.mp4"
    python3 "$A/lip.py" "$i.mp4"
    python3 "$A/interval.py" "$i.mp4" "$i.json"
done
~~~

Local build used Python 3.11.14, NumPy 2.4.6, OpenCV 5.1.0, Pillow 13, Apple clang 21 and FFmpeg 8.0.1. The audit also uses SciPy. No network or downloaded asset is required. Platform differences can change the raster and encoder, so use the distributed film for evaluation. Local second build from the seed was byte identical.

The two controls were designated before testing. The test seed and use of every part were fixed before simulation. No candidate was discarded. A synchronous inspection prototype exposed a single pose stencil shortcut, so calibration changed to individual gimbal stops. A separate palette sketch gave excessive cross-picture correspondence, so the model artist now works in a different projection with different architectural and bridge geometry. The first encoding exceeded the size budget. The scoring rule and extraction algorithm were fixed after both control films and before the scored cutting log. All three raw logs are regenerable. Each was hashed before imaging.

| Build | Purpose | SHA-256 of JSON log |
|---|---|---|
|6751|Control|e3ce8b9fa9bca98582247bbe9bbf46ab2566a1c01c5b1a9c75f3e5b6be3e4244|
|6752|Control|db5bcd243d3b9f3e30404f30b2a5e206e950c47df9dfe7057b567b88c280876d|
|6753|Scored|7f03ca260ede5491e596cd1614146d754f68c1764d057b13328bc63dbf3d7276|

Scored MP4 SHA-256 is `2426446e58298a7fe337546d3182dcf4a55e64b25b49c89a44d94902a4b47e6d`.

## Physical model and independent truth

The unit of length is 40 mm. The outside barrel radius is 24 units divided by 2π. A sector spans 15 degrees. The tip pitch is 5 degrees or one third of a unit in height. The finished wall thickness is 0.24. The lattice is cut radially from inside with angular half-width 0.064 divided by the outside radius, axial half-width 0.064, and alternative depths 0.024 and 0.088. Tips of radius 0.0375 protrude by 0.056. In the accessible layer the smallest tangential half-width exceeds 0.059, giving lateral clearance throughout a deep cut. The deep square pockets accommodate direction changes. A shallow floor blocks even the centerline by 0.032. Half pitches at the two boundaries of a joint have equal depth. Consecutive pockets are too far apart for the tip to use a neighboring channel while remaining on an indexed move. The detent drive admits only one axis at a time. Contact is a rigid geometric interference test. Backlash, chipping, wear, friction, elastic compliance and manufacturing errors are outside the simulation.

`craft.py` cuts a randomized spanning tree on the 36 by 24 quotient of the opposed pin positions. It lifts both copies of each edge into the 72 by 24 physical lattice and adds one-sided paths. The upper vent is at the most distant top pocket in the tree. The manufacturing stroke is the recorded tree walk to that pocket plus clearance. The 24 subjects are distributed eight times each with distinct boundary signatures within a subject. This is a workshop interchangeability rule, independent of the image solver. A separate shuffle gives inspection order.

`witness.py` rebuilds the pocket graph from the two-ended physical cuts. It checks reciprocity, paired openings, connectivity, the number of edges and distances flooded from the exit toward the bottom. Every build has 864 quotient vertices and 863 internal undirected edges. In a connected graph this excludes every cycle. At each quotient vertex the direction of travel lifts uniquely from the specified physical start. The top exit is unique in the quotient. The shortest extraction is therefore unique, which permits exact string comparison against the independent cutting record. No assumption that the participant knows the tree construction is needed. This is simulation truth with a separately implemented check, not a sensor measurement.

## Imaging

The original lacquer drawing is cylindrical. The study turn uses a surface of revolution with latitude-dependent radius and orthographic projection. The porcelain shots rasterize triangulated sector surfaces, the rounded barrel, raised painting, lands, pockets, angular and axial cuts and step walls with depth testing. The visible artwork is produced independently by study.py and paint.py. A diffuse and glossy lighting approximation supplies shape cues. Neither interreflection nor physical glaze scattering is simulated. Deep and shallow floors have identical material. The difference is their depth and the side wall exposed to a slanting view. The final shot is a kinematic animation of the same tips attached to a turned arm on a different practice track. The outer indexing guide and tray fixtures are omitted.

## Recovery from pixels

The reference reads only the film and uses the geometry in the instructions. Coordinates below are zero-based. Frame 0 fixes the angular origin. The study passes 24 columns across the center in 96 frames. At frames 2, 6, ... , 94 read the central strip of width 130, beginning at row 128 with pitch 130. Tray windows measure 320 square. Frame 4 within each tray shows the exterior square on, giving a nominal 256 pixels per sector height. The two rocking extrema are local frames 27 and 33. The image remains upright when the back turns into view, while its horizontal order reverses.

* On the study, detect a broad bright roof over the pilasters and count the bridge openings under the sloping parapet. On porcelain, the sun lies across from the tower. Count the dark spans below the stone deck and measure the highest broad cobalt eave. Both sets are independently readable by inspection. Normalizing to 160 square, the four scored upper eave bands in ascending roof count are 72–78, 55–62, 37–45, 19–31 on the study and 86–91, 67–73, 49–56, 31–38 on porcelain. Moving the pigment thresholds by −8, −4, 4 and 8 levels changes no subject in any build.
* The circular bosses on the lands register the rear views. Fit their blue rims jointly across the opposing rocking extrema. For a material point at unitless coordinates u,v, the local horizontal angle is (u−0.5) divided by barrel radius. Project its cylindrical coordinates about the mid-wall pivot, first by yaw, then pitch. Probe the exposed side wall at the tip depth on each of the 24 connector segments per panel. At deep cuts the sample sees shaded wall. At shallow cuts the line of sight reaches pale ceramic. Use the paired mean green level, with dark below 130. Three-by-three sampling at these projected points follows the wall through rotations and through the left-right reversal.
* Keep all sectors of the requested subject at each site. Propagate singleton use and remove candidates without a neighbor matching all three mouths across a joint. Recurse if needed, checking both boundary conditions and the pair of top vents. All 192 positions become singletons in each build. This enumerates the feasible assemblies conditional on the observed marks and cut classes. Finally search simultaneous legal moves with unit costs. The found motion occupies 80 physical sectors in the scored build. No credit is assigned to individual matches or steps.

## Tests, ambiguity and limitations

| Observation | 6751 | 6752 | 6753 |
|---|---:|---:|---:|
|Unique assemblies|1|1|1|
|Deep maximum / shallow minimum, paired green|83.00 / 178.56|83.44 / 179.89|84.39 / 176.83|
|Wrong connectors with fixed 36 and 30 degree stops, out of 4608|819|701|631|
|Correct pieces with raw, sign-inverted, absolute grayscale NCC and one-to-one matching, out of 192|0 / 0 / 0|0 / 3 / 1|1 / 1 / 2|
|Moves with both followers|468|224|207|
|Moves with only the datum follower|42|38|35|
|Different successful routes among rotations with the datum removed|12|12|12|

Even granting the correct length, a uniform independent guess from the four commands has probability 4^(-207) of passing. The scored straight-lift baseline inferred from prose or container alone jams immediately. There is one silent video with no labels, chapter data, associated lookup files or answer metadata. The fixed camera projections at the study are useful for indexing, but they do not determine the restoration. Both the ornamental and the mechanical evidence come from the silent film. The single-tip shortcut hits an obstruction at command five, at node 2 of panel 180 in exterior reading order, corresponding to tray inventory index 122. Removing the tower side, roof count or bridge count separately leaves 2, 1 or 4 complete assemblies respectively on the scored build, each set with just one distinct successful shortest string across feasible completions. No single one of those three details is claimed indispensable.

**An equally short alternative.** Exchange panels 54 and 57, zero-based row-major from the diamond seam. Their mouths coincide in all twelve places. This changed lining admits another shortest route of the same length, differing at commands 134 and 135 only. It survives the mechanical checks alone. At frames 26 and 38, third course down at the center, the study calls for two roofs on the right and one on the left respectively, both with three arches. Compare the fourth window from the left on the bottom row of frames 285 and 174. These fronts have inventory indices 141 and 69. They cannot be exchanged. At the rocking extrema for the first piece, inspect around (1215,1170) at frame 308 and (1168,1180) at 314. The shallow vertical channel blocks the rival move. Mean paired green is 193.61. At the equivalent locations (1207,1180) at frame 197 and (1158,1186) at 203 the other piece gives 76.50. This is the only route-changing feasible swap among the thirteen pairs with identical boundary signatures. The swap diagnostic is narrower than the full domain search.

**Pose sensitivity.** Translating the probes by one pixel in the six tested directions preserves every reading. With jointly registered angles, either single oblique view also suffices. The reference extracts 56 frames and uses 48 of them, retaining the straight reverse views for inspection. In additional post-freeze tests, a half-degree grid of perturbations up to one degree about the medallion estimate could change 3 of the scored readings. The estimate uses a discrete rim registration and can itself be off by nearly two degrees.

For a second check, lip.py instead fits the projected outer clay silhouette to 156 image columns at each extremum. Opposite fits differ by at most 0.32 degrees in either coordinate on the scored film. The fitted mean is within 0.22 degrees of the physical stops, and within 0.24 on both controls. interval.py bounds the two projected coordinates over a **continuous** independent ±1 degree box about that silhouette estimate. It uses the first derivatives with respect to yaw and pitch plus a Taylor remainder. Every material sample lies within one length unit of the pivot, so every second partial derivative of a rotated coordinate is bounded by one. It then enumerates all integer probe centers within those enclosures, independently in both views. Under that condition even the conservative maximum deep response is 96.62 or lower and the minimum shallow response exceeds 164 on the scored film. No class changes in either control either. The bound is conditional on the pose box and projection model. A wider two-degree grid about the silhouette estimate admits changes. The original solver and scoring were not tuned on this audit.

No timing bottleneck or requirement to watch every frame is claimed. The rank of the challenge for unaided observers and code-enabled models requires separate testing.
