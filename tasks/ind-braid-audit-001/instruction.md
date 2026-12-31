# Recover the primary program of a braid tension controller

A loom made a flat braid from 32 tows. Recover the controller's primary program **U**, the signed instructions sent to the reversing switches during one 172-course cycle. The braid records the effect of the commands **after** switching. A second instrument measures the reversing switches through the same controller's compensation signals. Combine these observations to recover the original program. Only U is graded.

Number the tows 1 through 32 from left to right at the entrance in front view, with feed pointing down. Each tow keeps its entry identity even when it changes slots. The course index k runs from 0 at the entrance to 171 at the exit.

The 162 photographs `/workspace/scan_01.jpg` through `/workspace/scan_162.jpg` (minimum two digits) are shuffled local fields from a controlled optical inspection simulation. No photograph shows the full width. Use the following fixture conventions.

* The braid is inspected on both faces in 27 overlapping sections. For each section the head scans two rows of three overlapping square fields at a common magnification while the cloth and light stay fixed. The six fields share the same face. Their positions can vary and the camera can rotate by any multiple of 90 degrees between fields. Dark field stops and retaining tabs obscure some of the overlap. Every junction is observable across the fields.
* Feed runs from the **gold entrance clamp** toward the **silver exit clamp**. With feed pointing down, a front view has the blue guide on the left and the copper guide on the right. In a rear view the guides exchange sides. A rear view reverses horizontal position **and** which strand is nearest the camera. Use the front convention for entry identities and the actual scanned face for the optical hardware.
* Each section covers 16 courses. Each opposed pair of round guide holes marks the nominal center of one course. The textile can bow sideways and ripple between the rigid guides under different tensions from section to section. The pitch and crossing heights inside the braid vary locally. The 32 slots denote positions in left-to-right order, with every slot occupied at course boundaries. The narrow ends of each section may be shaded by the aperture.
* Each course partitions the 32 slots into contiguous groups of size one, two or three. A lone tow stays put. The tows in each larger group reverse slot order at a single projected junction. In a group of three, the middle tow continues in its slot while the two outer tows trade places. All three pass through the same junction. There are no other crossings, joins or splits.
* At each junction there is a strict local stack order independent of the slot order. The top tow runs across the center on the front and the bottom tow runs across the center on the rear. The surface wrap of the exposed tow determines the local polarization.
* Both faces cover the same 172 distinct courses. On the front, 13 sections form a chain with adjacent sections overlapping by exactly three complete courses. On the rear, 14 sections form a chain with adjacent sections overlapping by exactly four. Count each physical course once across all sections and faces.

## Optical setup

These false-color photographs come from a polarimetric inspection head with a coherent optical relay. Here is the measurement model in acquisition order. Each full section is a single 1536-column, 1104-row array before the head scans its six fields. A small common affine tilt and scale may affect the optical scene relative to the array. The relay itself is aligned with the array. Rotating a photograph moves pixels without relabeling its channels.

### Polarization camera

* An intermediate RGB image measures linear analyzers at 0, 60 and 120 degrees respectively. Zero is parallel to the guides. Positive angles run from down toward right in the scanned face. Before noise and exposure effects, the analyzer at angle A reads a common background level plus a positive amplitude times cos(2(P − A)). On the braid the amplitude is typically 45 to 80 counts. On the dark support around the tows it is zero. Angles P are axes modulo 180 degrees. The central opening is bounded by four thin polarizing reference strips of comparable amplitude to the tows.
* A spatially varying optical rotator adds an unknown angle to P throughout each section. In coordinates parallel and transverse to the guides this added angle is bilinear (a constant plus terms in x, y and xy) and may span several turns. Its coefficients vary by section. All four reference strips have P equal to zero before this rotation. The rotation changes by less than two degrees per pixel.
* Before the rotator, a visible tow's P equals its nominal tangent angle plus the lay angle of its wrap, a symmetric retardation profile across its width and the tension-dependent correction defined below. In front coordinates this profile is B sin²(π s / R). Here R is the half-width and s is transverse distance from the tow centerline. Use the horizontal separation at the same nominal row divided by the square root of one plus the squared local slope (horizontal displacement per unit downward travel). The ratio of R to course pitch is 9.5/60. The winding machine uses the three lay settings 0 and ±arctan(π × 43/60). Each tow has an unknown setting and an unknown signed peak B of magnitude 9 to 17 degrees. Both are reproducible along its length, including its straight solitary runs. The rear view mirrors the total angle. The spatial relay distorts positions independently of the polarization, so use nominal geometry for angles.
* The winding tools permit two tows to show exactly the same axis at the center of a junction. A centerline reading alone is insufficient. The coherent field across a tow remains available in the observations.
* Nominal slot pitch divided by course pitch is 43/60. Through fraction t of a course (0 to 1), a tow moving d slots laterally has traveled d(1 − cos(πt))/2 slots in the nominal geometry. The junction center is at t = 1/2. Small surface imperfections, blur and compression affect the readings.

### Tension controller

A cycle contains exactly the 172 courses of the braid. An upstream circular stand has 32 tensioning stations, one permanently connected to each incoming tow. Carousel position need not agree with the ordering of the entry slots. The stand does not move with later slot changes. Write R[j] for the entry identity at station j, counting clockwise from the station holding entry tow 1. The placement is unknown. The index j starts at 0 and wraps modulo 32.

At course k (0 through 171), each entry tow i has its own actuator command C[k,i], either +1 or −1. The control board repeats the program cyclically, including before course 0. Sensor corrections are coupled. There are four delayed paths, with respective delays h = 0, 1, 2, 3 courses. A path distributes the signed command to a group of five consecutive stations centered h² stations clockwise from its source. All twenty contributions at the receiving station add with equal gain. In symbols the resulting signed drive is

```
S[k,R[j]] = sum of C[(k−h) mod 172, R[(j−h²+d) mod 32]]
             over h = 0,1,2,3 and d = −2,−1,0,1,2.
```

The summed output passes through a rotary distributor downstream of the four paths. It is reindexed between courses, moving all 32 outputs together by a whole number of station pitches. Let q[k] be the input port offset in the clockwise station coordinates. The distributor is at its datum q[0] = 0 at the entrance. Each remaining course has its own unknown absolute setting from 0 through 31, with no further restriction. In that course the signed drive **reaching** each tow is

```
T[k,R[j]] = S[k,R[(j+q[k]) mod 32]].
```

The distributor affects only the transfer from the summed output to the coating. The delayed paths always take their inputs from the effective actuator commands C in the fixed station frame. All views of a course share its setting.

The coating is sensitive to a residual tension oscillation on either side of each junction. This is an idealized linear response in the polarization **angle**. With t the nominal fraction of the course, set u = min(60t,60−60t). For 4 ≤ u ≤ 22 define f(t) = sin(2π(u−4)/9) before the midpoint and its negative after the midpoint. Elsewhere f(t) = 0. For tow i in course k **add 0.16° × T[k,i] × f(t)** to its nominal front angle P, independently of the transverse position on the tow. The rear mirrors this term along with the rest of P. Apply corrections before occlusion and the optical rotator. The command changes neither the centerline nor the slot motion. The signed peaks B refer only to the transverse profile.

### Runout and geometric calibration

* Work in nominal pixel units with a course pitch of 60 and slot pitch of 43. The apparent centerline of the polarized coating has a small periodic displacement relative to the ideal tow. This models a repeatable lateral optical offset associated with the winding. Let q be the number of complete courses since entrance plus the fraction t within the current course. **In each scanned face with feed down**, add 0.37 sin(2q + φ) pixels to the right, before geometric distortion. The argument is in radians. The phase φ belongs to the tow and stays fixed across all scans. The offset has the same sign in both camera frames, so it changes sign when you mirror the rear image into front coordinates. Use this displaced centerline for the silhouette and s, retaining the ideal slope for width and polarization.
* Each section is sampled on a nominal pixel grid. The first course starts one nominal pixel above the boundary inferred from the guide holes. Nominal row centers within a course are at t = (j + 0.5)/60 for j = 0 through 59. Before resampling, the coverage at a tow edge is the value of R + 0.5 − |s| clipped to [0, 1].
* The smooth deformation acts on the entire braid within one section. In the inverse mapping from the deformed frame to the nominal frame, correct height first, then horizontal position using the corrected height. Both displacements are smooth sums of at most three sinusoids with arguments π(au + bv) plus constant phases, tapered by sin(πu) sin(πv). The frequencies a and b are integers of magnitude at most 7. The coordinate u spans the outer slot centers and v spans the 16-course interval given by the guide marks, both normalized to [0, 1] and clipped. Vertical displacement is at most 10 pixels and horizontal displacement at most 96 pixels. Coefficients vary between sections. The common affine transformation also affects the guides. These spatial resamplings use bilinear interpolation. A Gaussian blur of standard deviation 0.62 pixel precedes coherent encoding.
* In an isolated tow interior, the pre-rotator analyzer amplitude equals 68 times an illumination factor. Its spatial form is 0.95 + 0.13 cos(π(4u + 2v) + E) + 0.07 sin(5πv + C), with u in the scanned face and v evaluated after height correction. C and E are unknown angles per section. In an overlap, the nearer tow covers the farther one according to the edge coverage above. The reference strips have amplitude 73. A section-wide exposure factor between 0.9 and 1.05 multiplies the intermediate RGB values. Additive texture in their common brightness cancels out of the color differences.

### Coherent relay

The symbols U and W in this subsection denote optical fields only. Use frequency row and column zero for the DC component, with the forward DFT using the negative exponential convention.

* The guides and clamps are imaged in ordinary color in the intermediate image, bypassing the rotator. Their nominal RGB ratios are blue 49/137/201, copper 191/104/45, gold 1.215/0.9984/0.42 and silver 0.9/0.96/1. The blue guide is brighter than copper. The hole bores and rims are approximately neutral. The unused space outside the fixture is unpolarized.
* The instrument encodes the intermediate color differences as a coherent field Z = (2R − G − B + i√3(G − B))/3. In the Fourier plane a mirror array changes phase without affecting magnitude. It has unknown piston angles repeating every 48 **frequency rows** and 32 **frequency columns**. The angles are constant across the six fields of one section but change from section to section. In array coordinates with periodic boundaries the output is U = inverse-DFT(H × DFT(Z)), using ordinary two-dimensional discrete Fourier transforms, pointwise multiplication and |H| = 1. The relay acts on the entire section before any field cropping or rotation.
* A separate registration channel M measures the intermediate mean (R + G + B)/3 at the guides, clamps and exterior. The central opening, including the thin reference strips, is covered in this channel by a neutral diffuser with a mottled brightness near 105. This cover has no effect on Z.
* A second-harmonic detector doubles the phase of U. It normalizes the measured complex second harmonic by the local fundamental amplitude before color encoding. Thus its output is W = U² / |U| for nonzero U and zero otherwise. The fundamental and the normalization signal are unavailable separately.
* For each recorded pixel the final red, green and blue channels sample 44 + 0.72 M + 0.50 Re(W exp(−i A)) for A equal to 0, 120 and 240 degrees, respectively. Camera quantization, clipping, field stops and JPEG compression affect the delivered images. No piston settings or other exposures are available.

### Mirror drive

In this subsection S, A and B refer to the mirror controller only. The 27 sections have canonical numbers 0 through 26. First come the 13 front sections from entrance to exit, then the 14 rear sections from entrance to exit. The mirror driver cycles through the sections once per 27 writes, in an unknown order S. For instance S[e] is the section exposed on write e. S[0] = 0 and S[1] = 1. Subsequent section numbers need not increase. Each section has one exposure irrespective of the number of cropped fields.

The fine trim has a 48 by 32 array of binary contacts. The command at write e, row i, column j is X[e,i,j], always +1 or −1. A spatial sum models electrical spreading. The driver has four delayed paths, the last from a displaced bank. Its response is

```
F[e,i,j] = 2 X[e,i,j] + sum of X[e,i+a,j+b] for a,b each in {−1,0,1}
D[e,i,j] = F[e,i,j] + F[e−1,i,j] + F[e−2,i,j] + F[e−3,i−5,j−7].
```

The center enters the spatial sum as well, giving it total weight three. Indices start at zero and wrap modulo 27, 48 and 32 on the three axes throughout. The last write precedes write zero.

The fixed signal harness maps physical Fourier rows r and columns c independently onto bus lines A[r] and B[c], respectively. Each mapping is a permutation keeping lines 0 and 1 in place. A variable address origin (u[e],v[e]) adds a cyclic shift in those **bus** coordinates. The first write uses (0,0), all subsequent origins are unrestricted. For physical mirror (r,c), the forward phase in degrees of H on write e is

```
60 L[e,r,c] + b[r,c] + 0.52 D[e,A[r]+u[e],B[c]+v[e]]   modulo 360.
```

L is an unknown coarse setting from 0 through 5 at every mirror and write. Each mirror has its own unknown static offset b in [0,60) degrees. The fine response is additive in phase. The fine commands X also affect the polarity diagnostic described below.

This diagnostic cycle met the following qualification conditions on the ideal fine responses. At each physical mirror the span of its fine contribution is less than 30 degrees over the cycle. With each mirror's 27-write mean fine contribution removed, the following hold, using cosine similarity (normalized dot product) and cyclic adjacency.

* For either bus, the signal traces on adjacent lines are more similar than those on nonadjacent lines. Each trace spans all writes and all opposite lines. Compare line addresses before adding the variable origins.
* For distinct writes, compare the two response arrays with rows and columns in bus order. The similarities of adjacent writes at their actual relative translations exceed those of nonadjacent writes at any translation and those of neighbors at any false translation. The actual translations align equal indices (i,j) of D.

### Detector readout

The three detector outputs pass through a patch panel before the six photographs are cropped. Split the 1104 × 1536 detector into four identical-sized quadrants, each 552 rows by 768 columns. Each quadrant is a 46 × 64 grid of 12 × 12 pixel modules, starting at its upper left. Within each module a single unknown permutation of the three channel labels is applied to every pixel. All six permutations are possible. Channel order on the one-module-wide perimeter of **each quadrant** is always correct. The four quadrants use the same permutation at corresponding module addresses, without rotation or reflection. Each of the 27 exposures has its own table. This affects the whole array, including the margins. The next stage transports the three recorded components. Here and below, red, green and blue name the channel positions **after** the patch panel.

### Staggered fibre guides

A common pair of coherent imaging fibre guides transports the pixel triplets together. A dichroic separator then routes each of the three recorded channels separately. Red goes directly to the camera. Green passes through another pair of guides and blue through its own pair. Each pair consists of two stages in series. Each stage maps an array to another array of the same size. The six maps are independent and fixed for all 27 exposures.

The following specifications apply to each of the three pairs. Each guide transports square tiles of 24 × 24 pixels. All guides use the detector coordinate frame with feed down and the actual scanned face toward the observer. Coordinates start at zero and grow down and right. The mappings are identical in all 27 exposures.

* Guide 1 covers the entire detector with a 46-row, 64-column grid starting at pixel (row 0, column 0).
* Guide 2 takes the **output of guide 1**. Its 45-row, 63-column grid starts at pixel (12, 12). The outermost 12 pixels on each side pass straight through. Each tile in this guide spans four quadrants of four adjoining guide 1 output tiles.
* Within **each** grid, the first five rows, last three rows, first three columns and last three columns of tiles form fixed rails. Every rail tile remains in place with unchanged orientation. The remaining input tiles are mapped bijectively to the remaining output positions in the same grid. Each one can independently be reflected left to right and then turned by a multiple of 90° about its centre. No resampling, mixing or gaps occur. Neither guide changes the size of the array.

The camera combines red, green and blue at their respective final addresses without additional shifts. A given pixel of the resulting colour image can thus draw its three components from different detector positions. The camera then crops the six fields. Field stops, rotations of individual fields and JPEG compression apply only at this point.

## Polarity diagnostic

The effective actuator command C is the product of two signs. At course k and entry identity a, the original program U[k,a] is routed through a reversing switch W[k,a] so C[k,a] = U[k,a] W[k,a]. A switch may change independently every course. The textile responds only to C. Only U is graded. The 19 PNG images in /workspace record a **separate** optical diagnostic of W, with compensation from the tension and mirror controllers above. All diagnostic indices start at zero unless stated otherwise. The braid and its optical hardware do not scramble these PNGs.

### Probe of the reversing switches

Module j = 2k+s records the 16 switches of bank s (0 or 1) for course k. At its position n = 0..15 the switch is W[k,R[16s+n]]. A traversal of this module launches one of the modes l = 0..23. Set p = l. Start with a delay of 1/3 cycle if C[k,R[(16s+l+q[k]) mod 32]] is +1, and zero otherwise.

For t = 0..31 in sequence, perform all the following operations at the **same** module.

1. Read position n = 2(t mod 8) + floor(p/16) using the current p.
2. If that switch is +1, exchange even and odd modes within a pair (increase even p by one or decrease odd p by one). A −1 switch leaves p unchanged.
3. Add (p mod 3)/3 cycle using the resulting p.
4. Replace p by the output of relay Y[t,p]. No additional delay is incurred.

Let D(j,l) denote the accumulated delay in cycles. New traversals always reset p. The switches are read without changing them.

The fiber survey `/workspace/relay.png` gives Y. The dial for row t and input p has pixel center (53+50p, 53+50t) in (column,row) order, with the upper left pixel centered at (0,0). A white spot 16 pixels from the center marks the output mode w = Y[t,p] by its angle wπ/16 clockwise from the right. Its positional error is under 0.5 pixel. Each row is a permutation of 0 through 31 shared by all modules.

### Differential exposures

Define four labels of module j. Set h = floor(j/172), u = j mod 172, x = u mod 13 and y = floor(u/13).

```
L₀(j) = x
L₁(j) = y
L₂(j) = (u + h(1 + floor(u/24))) mod 24
L₃(j) = (2x + y + 2h) mod 5.
```

For launch mode l use g = floor(l/6). Let N(j,l) be the next module in the increasing list of **all** j from 0 to 343 with the same value of L_g, returning to the first after the last. A pair of equal-amplitude probe arms measures the difference A in cycles, with a fixed intensity bias as specified below. The final 140 acquisitions route the arms through two comparisons in succession, resetting the mode but retaining the accumulated phase, with the indicated additional delay.

```
A[24j+l] = D(j,l) − D(N(j,l),l)      for 0 ≤ j < 344, 0 ≤ l < 24
A[8256+r] = A[(103r+19) mod 8256] + A[(221r+817) mod 8256] + (r mod 3)/3
                                        for 0 ≤ r < 140.
```

The normalized bright-port intensity and integer camera command are

```
I[i] = cos²(π (A[i] + 1/12))
m[i] = min(2, floor(3 I[i])).
```

Only the modulator readout described below is available. The probe delays, intensities and commands are unobserved.

### Modulator addressing

Flatten the **unmixed** fine mirror contacts X[e,i,j] into a sequence X* of length 41,472 in write order, then row order, then column order (column fastest). For acquisition i let J[i] count the +1 contacts at these five addresses

```
(i + 8396n) mod 41472,  n = 0,1,2,3,4.
```

The red phase also receives three taps from the effective actuator bus. Flatten the commands in station order as C*[32k+n] = C[k,R[n]], n = 0..31. Add to J[i] the number of +1 entries of C* at addresses (i−d) mod 5504 for d = 0, 32, 96. Thus J[i] is an integer from 0 through 8.

Eight readout plates carry the following (a,b) identifiers in this **index order**, d = 0 through 7.

```
(0,0)  (-1,3)  (1,3)  (-1,-1)  (-3,0)  (3,0)  (-1,-2)  (0,3)
```

The plate apertures use signed integer coordinates (u,v). For plate (a,b) their possible locations are (x+az,y+bz) for x,y = 0..31 and z = 0..7, retaining distinct positions only. The microscope survey identifies the actual holes. This describes readout geometry only. The probe itself follows the routing above.

Sort all transmitting holes on all plates together by increasing (v,u,d), lexicographically. Acquisition i drives the hole of rank (2821i + 103) mod 8396 in that list. Each hole receives exactly one command. Write m for the command at a given hole.

Each port has **four** uncalibrated drive banks. For acquisition i, bank e = i mod 4 supplies the command delay. Each bank on each port has its own table F_e mapping the three possible commands to three distinct members of {0,4,8,12}, in any order. The tables may vary freely. In addition each port has its own unknown tilt and cross term, specified by three integers B,C′,G between 0 and 15 inclusive. Its effective red phase index at a hole is

```
Q = u² + uv + v² + Bu + C′v + Guv + F_e(m) + J[i].
```

The phase settings are fixed for all exposures. A separate pair of coherent sources reads the modulator at red and UV frequencies, the latter three times the former. The readout delays are nondispersive.

### Microscope survey

The eight `/workspace/pupil_*.png` files are in arbitrary order, one per readout plate (also called a relay below). Each shows an inspection plate. The white spots are the only transmitting rays. Each is routed into one of eight ports in its own relay. The other rays are stopped. The socket offsets on the inspection plate have no effect on the optical path.

The ideal plate uses U = u − min(0,7a), V = v − min(0,7b). Its axes point right and down. For **local socket** k, numbered 0 through 7, the white spot is at

```
(U + 0.30 cos(kπ/4), V + 0.30 sin(kπ/4)).
```

Each relay has three separate connector panels, left (L), middle (M) and right (R). The panel index is floor(3U / (32+7|a|)), where indices 0, 1 and 2 mean L, M and R. Apply this rule to the cell center before adding the spot offset.

A single optical port combines the fields of one socket from each panel coherently. Every socket is wired to exactly one port. Number the ports by their left-panel socket. M is connected by an unknown permutation of 0 through 7. R uses two keyed connectors, so its permutation preserves the groups {0,1,2,3,4,5} and {6,7}. Both permutations are fixed across exposures but may differ between relays. The wiring adds no phase. Spots show the local sockets only.

Each plate has the following colored fiducials. Colors below are nominal RGB.

| Mark | Color | Plate coordinates |
| --- | --- | --- |
| red | #FF5050 | (−2,−2) |
| green | #50EF78 | (54,−2) |
| blue | #5088FF | (54,54) |
| yellow | #FFCC44 | (−2,54) |
| magenta | #F060EA | (23,−5) |
| cyan | #49E1F5 | (29+0.8a,−5+0.8b) |
| white | #EFF6FF | transmitting spot |

Each plate has its own unknown projective camera transform from plate coordinates to undistorted pixels p. Recorded pixels are at p′ = c + (p−c)(1 − 0.022 ‖p−c‖² / 828²), with c = (827.5,827.5) and integer pixel centers starting at (0,0). The distortion is on its monotone branch. Bright spot centers can be localized to within 0.04 plate units after registration.

### Far-field exposures

The 10 detector photographs `/workspace/scan_01.png` through `/workspace/scan_10.png` are in arbitrary order. The instrument took one red exposure (h = 1) and one UV exposure (h = 3) at each of five shutter settings, with the diagnostic program held fixed. The two exposures in a pair use the same open ports. Neither the pairing nor the wavelength labels survive. There is no empty-holder exposure.

A shutter opens or closes one whole port of one relay. At most 31 of the 64 ports are open at a time. The settings are unknown.

A fixed phase corrector stays in place for all exposures. At spatial frequency (s,t) an open port contributes the following complex amplitude. Sum only over the transmitting rays of that port, using the signed ray coordinates, independent of the microscope display.

```
Σ exp( i h π Q / 8 − 2π i (su + tv) / 46 )
```

The power P recorded at that frequency is the **sum of squared magnitudes** of the open-port amplitudes over all relays. Distinct ports are mutually incoherent. There are no other terms or normalization factors. The two spectral detectors sample the same spatial frequencies. Each frequency index is an integer modulo 46. These are the actual sample spacings even for a pupil wider than 46 cells.

### Diagnostic detector readout

Read the native **16-bit grayscale** PNG samples without display conversion, resampling or normalization. Each frequency sample illuminates a 36 × 36 square of subpixels uniformly. The 46 × 46 squares tile the image with no margins.

The circular scan buffer lost its registration. For square column i and row j, both zero based from the upper left, the measured frequency is

```
s = (i + α + γj) mod 46
t = (j + β) mod 46.
```

Each photograph has its own unknown integer α and β from 0 through 45 and integer line drift γ from −5 through 5 inclusive. There is no other transformation.

Within a square, r = 0 through 1295 indexes subpixels in row-major order starting at its upper left. The digitizer uses stepped bias. The recorded value is

```
floor(6 P + (r + 0.5) / 1296).
```

No sample clips. The optics and readout in this simulation obey the specified equations without additional noise.

## Output

Write `/workspace/answer.json` as a regular UTF-8 file without a byte order mark, at most 65,536 bytes long. Submit a single JSON object with exactly one key, `primary`. Its value is an array of exactly 172 strings in order of increasing course k. Each string has 32 ASCII characters in order of **entry identity** from 1 through 32. For the primary sign U[k,a] use `+` for +1 and `-` for −1 at position a, counting from 1.

Reward is 1 if all 5,504 primary signs match exactly. Any wrong sign, missing file, malformed JSON, duplicate or extra key, or other format violation scores 0. Calibration estimates, switching states and braid diagnostics are intermediate quantities. Omit them from the answer.
