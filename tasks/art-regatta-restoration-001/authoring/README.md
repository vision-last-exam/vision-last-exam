# A regatta in five planes

This is a controlled kinematic and visual correspondence experiment, designed and illustrated with an AI coding agent. It makes no claim of human performance. The historical context is a [moving painting in Museum Speelklok](https://www.museumspeelklok.nl/en/automata/). For standard crank geometry see the [MIT OCW slider-crank exercise](https://ocw.mit.edu/courses/2-003j-dynamics-and-control-i-spring-2007/bfbe630c6300560f1a37fc89da120515_problemset6.pdf). Neither supplied media or cabinet plans. Everything shown was created for this task.

## What is simulated

Five rotating, coaxial track segments at depths 0, −12, −36, −48 and −24 mm present their rigid ornaments to a small aperture. The axle is 475 mm below the crown reference. A segment and all its pivots, painted silk, rails and hardware rotate together about that axle, one station per 15 degrees. The ornaments have distinct radial and tangential positions on the five wheels. The rim curvature and the finite viewing distance cause the visible stations to pass through different apparent scales, velocities, vertical positions and angles. The sail panels are individually meshed cambered surfaces, with original curved-line drawings mapped in material coordinates. The separate set of woodcut-style pictures uses a different drawing routine for the entire vessel and its motifs. No camera frame or painted texture is used to make a print.

The kinematic inputs are imposed angular motions. A common stroke clock makes each ideal slider-crank turn by π, without slip or compliance, selecting gearing at each stop. The axial projection of the rod is evaluated at every frame. The gear train, clutches, ratchet internals, bearing supports and out-of-aperture structure are represented by their transfer laws, without torque, backlash or elastic dynamics. The film includes a separate ornamental wave eccentric motion. This motion does not move the subject wheels. It has no role in the scoring program.

The pinhole camera is 620 mm in front of the crown plane and 32 mm above the reference. It tracks sideways by up to 88 mm while aimed at that plane. The image width at the aim point spans 178 mm. The shutter samples an instantaneous pose at 20 Hz. C++ triangle rasterization applies perspective, z visibility and approximate diffuse and specular shading with two samples per axis before downsampling. There are no ray-traced cast shadows. The individually carved forms have stylized details and simplified supports. The model addresses registration and visibility, not construction loads or the manufacturability of the clockwork.

## Build log and decision

The original design sampled 12 complementary pairs of distinct five-trait ships, balanced across wheels. This balancing aids the maker's inventory. Solving does not require knowing the sampling rule. The printed set and the builder's performance were shuffled independently. Each of four collar and clutch pairs was independently chosen from 48 possibilities. The five service directions and stroke orders were drawn separately, independently of the mechanical settings. The scored seed 982631 and separate calibration seed 18617 were fixed before comparison. A control-only trial initially used infinite connecting rods, giving identical within-stroke fractions on every wheel. A physical finite rod and opposed clutches were substituted before the test record was opened. No test subjects or strokes were dropped.

The maker's record was generated and signed before imaging. The independent support-position survey in `check_assembly.py` located the nearest pivot at every display by rotating all 24 supports with Cartesian trigonometry. Its second-nearest centre is always over 120 mm away. The survey verifies that the workshop program reproduces every portrait. The signature attests file integrity, not an externally witnessed time or identity.

**Important failed hypothesis.** The first proposed question assumed a uniquely recoverable historical drive. Manual readings of the film followed by an exhaustive mechanical fit disclosed two exact programs. We retained the entire instance. The final question is a revised maintenance optimization, explicitly asking for least total travel on one-way setup ratchets. That objective is a design choice made after discovering the ambiguity. It cannot be learned from the imagery. The film alone does not tell which of the two valid programs the original maker used. No historical inference is scored.

Independent of the image solver, `enumerate_shop.py` advances literal lists of all mounted stations by moving one end element to the opposite end. It checks **5,308,416** complete programs by direct sorted set comparison, without projection pruning. The exact solutions in pavilion, aft, main, fore order are

|Setup clicks|Pavilion|Aft|Main|Fore|
|---:|---|---|---|---|
|32|(0, −1)|(9, −1)|(1, 1)|(22, 1)|
|48|(0, −1)|(13, 1)|(18, 1)|(17, 1)|

The cheaper option happens to coincide with the initial workshop settings. The exhaustive calculation establishes its optimality independently of that fact. The nearest incomplete programs miss **two** requested ships, 24 programs at that distance and none missing just one. Among those 24, a 25-click attempt with settings (0, −1), (3, 1), (22, −1), (0, 1) misses the upper-right print at frame 508 and lower-left print at 592. The first needs a carp on the main sail, the second a crane. The candidate has the opposite animal on each, even though it reproduces their remaining roles. Single-role misreadings also disturb a column total, independently of ordering.

## Diagnostic evidence

See [visual checkpoints](../solution/INSPECTION.md) for reproducible independent transcriptions and motion details. Visits are numbered from zero. The automatic reference is specific to this instance and uses those visual transcriptions. It is not a portable animal classifier. Decoding and camera-to-station registration are performed from the film.

* The reference compared all 360 admissible test motions on each wheel, with 30/30 signed throws and dead centres recovered on both builds. A per-stroke fit ignoring whole-wheel constraints achieved 29/30 on the scored build. Joint mean correlation gaps to the next schedule are 0.1028, 0.1350, 0.0722, 0.0258 and 0.1233. Perturbing all crop centres diagonally by (−10,10) or (10,−10) pixels, or moving the three measurement delays one frame earlier, still gave 30/30 in each build. Using only one endpoint instead of both gave 28/30 and 25/30 respectively on the test and 30/30 at either end on control. A constant four pitches with privileged correct directions would match just 10/30 in either build.
* As a post hoc cross-check, `rank_motion.py` uses unrestricted horizontal patch matches. Call the signed departure and backward arrival displacements A and B. At a common small delay the rod term cancels in A−B, so its magnitude ranks the throws at roughly constant local scale. A+B identifies the faster end after correcting for direction. At delay six, the scored video gives the same 30/30 throws and dead centres. The minimum gap between different adjacent throw groups is 36 pixels and the smallest absolute end bias is 36 pixels. Errors strictly below 9 pixels **per endpoint** cannot swap those groups or reverse that bias. This is a measured stability radius conditional on tracked patches. It is not a universal bound on correspondence errors. At delays seven and eight the ungated tracker makes foreground and off-wheel matches and gets only 27 and 19 throws right. On control the same three offsets give 22, 21 and 20 throws. Use the full six-delay pairing and global fit for reliable recovery.
* Appearance-only transfer was given the correct printed motif labels, correspondence of roles, horizontal reversal, and measured station times. Nearest mean color, 36×36 grayscale correlation and Fourier magnitude correlation identified 64, 68 and 66 of the 120 test roles, respectively. Control gave 64, 68 and 63. Enforcing exact class counts by distance advantage gave 76, 64 and 66 on test and 64, 64 and 66 on control. None of these six balanced streams admits any exact restoration. These are diagnostics, not a claim against better computer vision.
* Removing the signs of motion while retaining perfectly labeled visit sequences leaves 64 distinct exact programs over the 32 orientations, with four tied at the lowest possible cost in that reduced problem. Ignoring one role in both the book and cabinet leaves 912, 8, 12, 15 or 8 fits on the remaining roles, in wheel order. The removed adjustable wheel is not counted in these numbers. Each pair of hull plus one other wheel by itself admits 11, 17, 15 or 15 settings. Even imposing all ten pairwise histograms simultaneously leaves 84 programs, the cheapest of which fails the fleet. In this instance checking all ten three-role histograms suffices to recover the two exact options. This still requires identifying all five roles.
* The key cross-check is against reading the **front** cloth as the main sail. With main visits 3, 11, 14, 19 and 22 unknown, the fixed counts allow ten completions. Only three support any restoration. One gives only the expensive program, one gives both, one gives only the cheaper program. The expensive-only completion interchanges visits 3 and 11 relative to the visual reading. Frames 44–46 and 192–193 resolve those two directly. Thus success can depend on the role of a covered animal even after the remaining imagery is read correctly.

Only the H.264 bitstream is supplied to the participant. The film has no audio, asset identifiers, timestamps tied to answers, sidecars or subtitles. Frame cadence, single filename and container fields specify no clutch or offset. A constant zero-offset all-forward shortcut loses. Uniform guessing among all programs succeeds with probability 1/5,308,416 for a fixed unique optimum. This is not a posterior probability conditioned on the design process.

## Reproduction

Run from the task directory. The inspection requires the standard task packages. Rendering additionally needs an ordinary C++17 compiler and FFmpeg with libx264. The signature can be checked with OpenSSL 3. Keep generated files out of the task tree when packaging.

```sh
export OPENCV_FFMPEG_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
A=authoring
M=environment/assets/theatre.mp4
python "$A/register.py" test > rebuilt.json
cmp rebuilt.json "$A/workshop.json"
openssl pkeyutl -verify -rawin -pubin -inkey "$A/witness.pem" -in "$A/workshop.json" -sigfile "$A/workshop.sig"
python "$A/check_assembly.py" rebuilt.json
python "$A/enumerate_shop.py" rebuilt.json tests/gt.json
python "$A/render.py" rebuilt.json 2 rebuilt.mp4 23
python "$A/ablate.py" "$M"
python "$A/register.py" control > control.json
python "$A/render.py" control.json 2 control.mp4 23
for set in rebuilt control
do
    python "$A/transfer.py" "$set.json" "$set.mp4"
    python "$A/appearance.py" "$set.json" "$set.mp4"
    python "$A/rank_motion.py" "$set.mp4"
done
```

The originating CPU build used Python 3.11.14, Pillow 13.0.0, NumPy 2.4.6, OpenCV 5.1.0, SciPy 1.17.1, Apple clang 21 and FFmpeg 8.0.1. A complete second render on that build was byte identical. Compiler, font-free line rasterization and codec version differences across systems may change the compressed file hash.

* Workshop JSON SHA-256 `5277ec265dcb9845c9b9a7bb52d89e366b1fdd0635fdf9b9ba3641c55f15b4a4`
* Film SHA-256 `2f83162a4d50b263d5f7aeae8e3956f4dbe202ec3ec1d94e29eeb3ba4219636b`
