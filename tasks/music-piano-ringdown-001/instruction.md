Recover a piano trigger log from phase-insensitive vibration maps.
This is a controlled physical simulation using recorded single keys.

/workspace/bank.wav contains 32 consecutive mono records of 1600
signed PCM16 samples each at 8000 Hz, numbered 1 to 32 in file order. In each
of twelve trials, twelve point drivers each play two different
records. No record repeats within a trial. Each playback begins
on an integer tick from 0 through 15 on a common 0.5 ms grid.
Starts can coincide.

The rectangular membrane is 0.50 m wide and 0.37 m high with fixed
edges. Coordinates increase right and down from the top left. Drivers
occupy every combination of width fractions 0.17, 0.38, 0.59, 0.80
and height fractions 0.19, 0.48, 0.77. The uniform bare membrane has
an unknown integer wave speed from 85 through 125 m/s per trial.
Use the finite model retaining the first twelve sine orders along
each axis in all combinations, with unit peak magnitude.

Point masses and grounded linear springs load the membrane at all
144 interior intersections of a grid dividing each side into 13 equal
intervals. At each point the mass and spring have separate unknown
integer grades from 0 through 7. Each grade occurs 18 times per
element type per trial. Let the mass unit be 1/169 of the bare
membrane mass. Each mass grade adds 0.012 mass units and each spring
grade adds one mass unit times (2 pi times 60 per second) squared
in stiffness. Loads stay fixed throughout a trial. All loaded modes
have exponential amplitude decay 12 per second under linear viscous
damping.

Displacement is in reflected optical phase radians. Each integer sample
minus its predecessor, divided by 32768, commands an impulse at its
sample time. On the bare membrane one command unit would add 770
rad/s to each sine coordinate multiplied by the sine mode value at
the driver. The same force impulses act with the loads installed.
Records are zero outside their 1600 samples, including the return
to zero. There is no additional gain or response.

/workspace/decay.avi is a separate calibration of each installation
in trial order. It contains no piano excitation. Each 48-frame
block shows free decay from an unknown initial state. Each frame
covers the whole membrane at pixel centers. A pixel uses one of
four shutter taps throughout
the block, chosen independently and uniformly per pixel.
First-tap firings are spaced nominally 1/240 second apart. Each
except the last has independent timing error uniform on integers
-45 through 45 in units of 10 microseconds. The last is on time.
The other three taps fire 0.875, 1.750 and 2.625 ms after the actual
first tap respectively. Exposures are instantaneous.

The reference beam changes direction, wavefront curvature and path
length at each firing. In fractional coordinates centered on the
membrane (u = x - 0.5, v = y - 0.5), its phase in radians is
a + 2 pi (k u + l v + b (u^2 + v^2)). The real values k and l are
uniform on [-21,21], b is uniform on [-3,3] and a is uniform over
one cycle. These draws are independent across parameters, taps and
frames. Neither the beam settings nor the tap assignments were logged.

The expected intensity is 128 plus fringe amplitude times the cosine
of the sum of reference phase, static phase and displacement. Per-pixel
static phases and amplitudes are independent uniform draws over a full
cycle and from 78 to 116 respectively, fixed per block. Each pixel
records an independent Poisson count with mean 512 times its expected
intensity, divided by 512, rounded to the nearest integer and clipped
to [0,255].

/workspace/power.png stores 25 square 83 by 83 tiles stacked
vertically without gaps in 16-bit grayscale. Tile 0 is a flat-field
exposure. Each successive pair of tiles stores one integrated image
in trial order. Its pixel value is the first tile plus 65536 times
the second, pixel by pixel.

Each trial repeats its same piano command log 16 times, starting
from rest each time. For each repeat a switch at each driver applies
either positive or negative polarity to both of its playbacks.
These settings were chosen independently with equal probabilities
once for the array of 16 repeats by 12 drivers. The same settings
apply across all twelve trials. The switch log is unavailable.

Each repeat gives a vibrometer image covering the whole membrane
at pixel centers. At 208 ms after tick zero the sensor measures
phase-averaged squared velocity in squared radians per squared
second. It averages over independent uniform phases of all loaded
modes at that instant, keeping their current decay envelopes fixed
and including the decay contribution to velocity.

The images accumulate through a moving binary aperture. Its periodic
83 by 83 square cells are independently open or closed with equal
probabilities. Each cell has the size of one square detector pixel.
The aperture translates by 16 distinct integer offsets modulo 83,
drawn uniformly without replacement. Each position also has its own
horizontal and vertical positioning errors. These 32 values are
independent uniform draws from -0.20 to 0.20 pixel pitches, positive
right and down. The array and all offsets, including the positioning
errors, are unknown and repeat identically across trials.

A pixel transmits the fraction of its area that is open, applying that
fraction to its center reading. The flat field stores 4095 times the
sum of those fractions over the 16 repeats, rounded without noise.
For a trial, sum the transmitted readings at each pixel and multiply
by 16777216 / 50000000. Each stored pixel is an independent Poisson
count with mean 64 times this result, divided by 64 and rounded.
All rounding is to the nearest integer with ties to even.

Write /workspace/answer.json as one regular UTF-8 file without BOM,
at most 65536 bytes. Its only key "runs" must contain a list of twelve
trials in file order. Each trial is a list of twelve driver entries
in row-major order. Each entry is a list of two [record_number, tick]
arrays in either order. Use JSON integer tokens. No duplicate keys or
extra fields. All 288 triggers must match exactly for reward 1.
