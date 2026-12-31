# The fern comb

A relief shop has eight interchangeable strips of nickel beadwork. Inside its transfer press, each spring post carries a whole spray of feelers. A single post may bridge two neighboring strips. A diagnostic sweep under the closed guard produces a burst of overlapping snaps.

**Recover the strip installation, including which way each strip faces.** This is an original controlled simulation. All eight strips are installed once, rigidly fixed on one sliding carriage. No adjustments occur during the test.

## Evidence

* `/workspace/mill.mp4` shows slow reference passes, inspection of the bare press, and the closed machine. The loading and fitting of the covers happen off camera at the cut. The movie is silent, 25 frames/s, with its first frame at time zero.
* `/workspace/rail.wav` is the synchronous contact pickup, mono at 24,000 samples/s. The two files share time zero.
* `/workspace/west.jpg` and `/workspace/east.jpg` are the strip catalogue. The eight strips run horizontally, numbered 1 through 8 from top to bottom. Each is five rows of 28 spheres. The separate end gauges show the low setting at the left and the high setting at the right. Gauges and clamps stay in the shop.
* `/workspace/face.jpg`, `/workspace/heel.jpg` and `/workspace/toe.jpg` show the **working side** of the lifting lid, straight on and from opposite inclinations. These photographs share an orientation. The film establishes how the lid closes. Use the camera looking toward the open lid from the crank side to define left and right on the bench.

## Shop specifications

One pitch is 5 mm. The bead lattices are square. The stills are centered orthographic inspections with no mirroring. In the catalogue the horizontal projection is foreshortened by a 32° tilt about the vertical image axis. Protruding features shift left in west and right in east. The lid detail views have a 37° tilt about the horizontal image axis, with protruding features shifting up in heel and down in toe. The normal views' scale in each set can be measured on the unforeshortened lattice. Both sets are centered on the outer lattice's midpoint at the plane of the high sphere centers or the resting feeler centers respectively.

The carriage has 40 rows with no extra spaces between strips. At midstroke the two lattices register exactly. The lid's polished balls are feelers on this same grid. A curved brass finger leads from each to its slotted hub. Fingers belonging to one hub move as one rigid body in a vertical guide. Crossings between different hubs are free of one another. Each spray spans the two strips on either side of its seam. All hub axes lie at half-pitch coordinates between grid lines. For measuring the fingers, the shop uses these stock dimensions in pitches.

* Fingers have round section of diameter 0.234. Within one spray their centerlines lie in a single plane, either 0.89 or 1.63 behind the resting ball centers. The two levels alternate along each seam.
* Each finger follows a parabolic bow from hub axis to feeler axis, symmetric about the perpendicular bisector of its chord. Either bend direction is possible. The three bending dies give midpoint offsets of 0.38, 0.73 and 1.03. The offset never exceeds 32% of the chord. Chords are longer than 1.36 and shorter than 6.4.

## Motion and pickup

Each ball, including a feeler, has radius 0.44 pitch. A low bead is recessed 0.42 pitch relative to a high bead. Under spring preload a spray follows the highest obstruction among its tips, without lag. Its detent switches up when lift exceeds 0.04 pitch and switches back when the lift drops below that level. The adjusted vertical center separation from a high bead **at the switch point** is exactly `sqrt(0.88² - 0.54²)` pitches. Unloaded balls are 0.04 pitch closer. Ignore inertia, flexure, friction and bounce. Simultaneous support by several balls still operates just one detent. A continuously supported post stays up.

The pickup is isolated from drive noise. Up and return each produce their own repeatable transient, different for light springs (3 or 4 feelers) and heavy springs (5 or 6). These four responses include the resonances of the rail. The rail receives one unit impulse per switch, independent of speed, position and the number of supporting tips. Responses add linearly, last at most 180 ms, and are rounded only after mixing to the nearest signed 16-bit PCM unit with no clipping. A switch starts its response at the nearest audio sample.

The two slow references each take a single high bead under just one feeler, crossing its axis at 1.000 and 2.000 seconds respectively. Both move at five pitches per second. They use the same pickup and the same two spring designs as the press.

The loaded carriage starts from rest at a dead center at 9.000 seconds with the springs already settled. The crank turns uniformly for three complete revolutions in 2.400 seconds, then stops. Its pin runs in a vertical slot in the horizontal slide, with direct 1:1 travel and no backlash. Crank throw is an integer number of pitches. The brass graduation above the crank has one tick per pitch and a long tick every fifth pitch. Use the movie to establish the throw and first stroke direction.

## Answer

Write one UTF-8 JSON object to `/workspace/answer.json`. Its only key must be `"strips"`. The value must be an array of eight JSON integers, in order **from the crank edge toward the hinge**. Use each absolute value 1 through 8 exactly once. Positive means the strip's catalogue right end points to bench right, with its catalogue top row toward the hinge. Negative means it is turned half a revolution in its own plane. The working side always faces the lid.

The entire signed installation must match exactly. No extra keys, repeated keys, floating-point values, booleans or nonstandard constants are accepted.
