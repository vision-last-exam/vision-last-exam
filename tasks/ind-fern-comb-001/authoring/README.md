# The fern comb | reproduction and audit

This is a purpose-built moving relief comparator. The measured output is rail vibration caused by spring detents, a simplification of impact excitation of structural modes. The instrument and all artwork are original. The reference in NOTICE is background on modal sound synthesis only. All positions below refer to the delivered simulation. No human trials have been conducted here.

## Rebuild outside the task

Use Python 3.11 with NumPy, SciPy, Pillow and OpenCV, a C++17 compiler and FFmpeg with libx264. The recorded build used Python 3.11.14, NumPy 2.4.6, SciPy 1.17.1, OpenCV 5.1.0 and FFmpeg 8.0.1. Work in this directory. The example keeps outputs in a scratch directory. Neither compiler nor FFmpeg executable is needed to solve the task.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
d=$(mktemp -d)
c++ -std=c++17 -O3 -shared -fPIC enamel.cpp -o "$d/enamel.so"
python3 mechanism.py "$d"
cmp machine.json "$d/machine.json"
cmp ../tests/gt.json "$d/gt.json"
python3 pickup.py "$d/machine.json" "$d/rail.wav"
python3 stage.py "$d/enamel.so" "$d/machine.json" "$d"
python3 motion.py "$d/enamel.so" "$d/machine.json" "$d/mill.mp4"
python3 occlusion.py "$d/enamel.so" "$d/machine.json"
python3 checks.py "$d" "$d/machine.json"
VLE_WORKSPACE_DIR="$d" ../solution/solve.sh
python3 mechanism.py "$d/dev" dev
python3 pickup.py "$d/dev/machine.json" "$d/dev/rail.wav"
python3 stage.py "$d/enamel.so" "$d/dev/machine.json" "$d/dev"
python3 checks.py "$d/dev" "$d/dev/machine.json"
```

Rendering and codec versions can affect individual pixels and bitstreams. The authoritative production record is machine.json, SHA-256 `b7d75b0c21bf83bbd1cec2ecee17e7ed59e3ca037bbf79229d967f7e9cbac314`. It was generated before the production observations. The installation and associated GT come directly from the first shuffle and independent sign draws with Python random.Random(149803), on tools constructed with seed 9286. Commissioning used different tooling and loading seeds 2862 and 8734. Design iterations on commissioning replaced straight arms with interleaved curved supports and a long pass with the compact reciprocating drive. No scored load, contact or observation was screened out.

## Forward model

* mechanism.py and branch.py construct the two tools in units of 5 mm pitch. Raised nickel studs form fern sprays. Each upper rigid post has 3 to 6 tips. The arms at a given depth have clearance from other assemblies. Across levels the separation is 0.74 pitch before the stroke. Even the maximum lift of about 0.225 leaves more than a rod diameter between levels. Different arms on the same hub can join. They all move together.
* At a given displacement, a tip rises as needed to keep opposing spheres from overlapping. The whole spray rises to the largest such lift. The record computes continuous intervals above the detent height by sphere intersection in 3D, unions the intervals per hub, and converts entry and exit to time by crank geometry. Contact rows hold sample index, zero-based post index and switch sense. These are noiseless limits of stiff, slow, well-guided spring followers. The model suppresses friction, compliance and inertia. It represents the drive and visible housings kinematically, with internal bearings and force transmission idealized.
* pickup.py superposes four responses obtained by exciting a bank of 17 damped modes through different seats and short contact pulses. The mode frequencies, damping, participation and pulse widths are authored, not fitted to the tested installation. A common clicker assembly on each spring type makes a fixed pulse per switch. The calibrated ideal contact channel does not include airborne sound, motor vibration, propagation differences along the common rail or background noise. The discrete support is 180 ms. Rounding is only at the final PCM stage. These assumptions matter. The proof would not apply directly to an uncontrolled recording.
* stage.py and motion.py place the same solids under orthographic cameras. The CPU renderer enamel.cpp uses analytic sphere and cylinder intersections, triangulated panels, depth testing, surface normals, local shading, occlusion and a procedural worktop. Bows use 16 rod segments with rounded connections. Finger plane heights follow the instantaneous maximum support as the tray moves behind the cover. The first sequence shows isolated references, the second shows the tool on an empty bed, and the loaded cut shows the guarded drive.
* checks.py separately derives the high-point sets and their discrete changes on each half cycle. It agrees on all 1,098 indexed events and on the physical layout. The log and forward implementation are independent of the inverse solution. They remain simulated records from the same apparatus assumptions.

## Reconstructing the optical measurements

The reference reads only the workspace. Pixel measurements use the upper left image corner as origin. On the catalogue, consecutive rows differ by 40 px, successive strip centers by 256 px, and the gauge centers are 15 pitches from the midpoint horizontally. The opposing shifts of each low site relative to its high location are about 8.90 px each. Comparing the inner spherical cap to the isolated high gauge across both angles yields a smallest winner margin of 16.59 digital units in mean absolute RGB difference. Of 1,120 sites, 283 stand high. Brightness with an oracle-selected threshold on the correctly registered west grid also separates the two heights. This part in isolation is easy.

In face.jpg, one grid step is 50 px and the lattice midpoint is (1140,820). Detect polished gray caps and slotted surrounds on the integer and half-integer grids, respectively. The rings measure about 44 px across and have a dark annulus inside the rim. The shift of the screw centers in the two inclined photographs identifies the alternating depth order independently on each seam. The weakest difference in normalized ring contrast is 0.492 across the two phase choices. The reference projects every permitted bowed centerline in the three views, allowing for occlusion by balls, sleeves and hubs as measured from those views. An unobstructed central corridor must show warm metal. A 5 by 5 px window fits inside the projected rod and allows for rasterization. An arc that would cover a patch of observed blue background cannot be there. With 101 samples per curve and view, all 192 feelers have exactly one hub consistent with every tested patch. The nearest competing hub has at least 16 contradictions. Shifting the sampling locations one pixel along any cardinal direction preserves the complete relief and grouping. This is a discrete calibrated consistency test, not an uncertainty guarantee for unmodeled lens distortion or a different finish.

At 3.20 s the lid opens squarely toward the camera. The straight inspection view rotated counterclockwise registers with the film at normalized correlation 0.893 versus 0.165 for the other rotation. At 9.00 and 9.40 s the pin centers are approximately x=749 and 529. Five graduation spaces span 110 px. Thus the first stroke goes from +5 to -5 pitches. Without the film a rotation of the inspection tool by half a turn accompanied by reversal of the crank gives a second, reverse-negated signed answer with the same counts. The film resolves that actual symmetry.

## Reconstructing the sound and installation

The reference pulses start 108 ms before and after each isolated axial crossing. At the main speed, the 0.54-pitch switching half-width is greater than half the pitch. If two neighboring integer registrations both support the same spray then their support intervals overlap and no switch occurs between them. If one supports it and the other does not then the edge of the supporting interval sets the switch time. A falling pulse occurs at a different phase from a rising pulse. Reversing the sweep exchanges rise and fall at each position.

There are ten crossed boundaries, two senses and two spring classes. Fit these 40 integer multiplicities to the entire rail trace as a linear superposition using the four calibrated responses. The design matrix A includes all six half strokes. The left inverse Q is obtained by solving the Gram system. For **any** candidate installation, at most 42 events are possible at a boundary. Expanding each pulse support by 180 samples at both ends covers the alternate sense, even on the slowest boundary. At sample i let B[i] be the resulting upper bound on contributing events. Error from calibration and final PCM rounding is at most (1+B[i])/2. Applying the elementwise absolute value of Q to this bound yields a largest possible count error of 0.282, below one half. The observed fit differs from its nearest integers by at most 0.00169. This certificate assumes the documented gain consistency, support and sample timing. Peak PCM was 25,948 in magnitude.

Each hub touches two adjacent strips only. For each possible ordered signed pair in each seam, compute the union of active feelers at all 11 registrations, take changes and accumulate them by spring class. Nonnegative counts allow early elimination of any partial loading already over the measured totals. There are 199, 1,099, 1,449, 497, 51, 2 and 1 viable prefixes of lengths 2 through 8. The last one has exact equality. A separate unpruned 4+4 split in checks.py evaluates all 10,321,920 assemblies. Only one matches and the minimum squared count error of an incorrect candidate is 13. The nearest rival reverses the fourth slot alone. It predicts eight light returns around 9.10269 s instead of the measured seven. In face.jpg the joint near (1390,720) stays up on its tip near (1265,845). On the fourth strip in the catalogue, the adjacent raised pair in its middle row near x=547 and 581, y=968 in west.jpg explains why that tip stays supported.

## Controls and limits

* Commissioning produced 1,038 transitions, one exact installation, minimum wrong squared count error 15, and 45,658 installations with the same binary presence of contacts. Production has 6,533,195 such installations. Listening only for attack times discards the multiplicities. A conventional 15% peak threshold with 7 ms minimum spacing finds 180 and 165 peaks respectively. Both dominant FFT bins are 970 Hz. Neither statistic identifies strips.
* The nearest-hub rule misassigns 103/189 commissioning tips and 98/192 production tips. Neither those assignments nor an independent-click-per-finger model admit an exact loading. A full curve test in the frontal image alone does succeed. In production its weakest exclusion drops to a single contradictory patch. The inclined views are valuable redundancy.
* Changing to all recessed beads and removing the internal feelers leaves the final rendered RGB frames identical for 72 checked camera and crank poses covering the loaded shot, including the full moving camera and a full repeat period. Before that cut the installation has not been introduced. With no sound every signed assembly is consistent with the exterior. H.264 packet sizes may reveal exterior crank timing only. The WAV has fixed-length PCM and no packet-size side channel.
* Audio alone cannot identify the catalog indices. Every relabeling of the unseen catalog with corresponding changes to installation labels preserves the mechanical system and the complete audio. Neither times, counts, fixed metadata nor the instructions define those labels. A fixed ascending positive order scores zero on both builds. Uniform blind success is 1/10,321,920. No human or frontier failure is inferred from these controls.
