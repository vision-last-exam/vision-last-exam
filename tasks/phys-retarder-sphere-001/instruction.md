# The stalled lantern

Which **three clutches** failed on the last stroke of the lantern in `/workspace/dome.mp4`?

This is a calibrated simulation. The large openwork globe is the drive master. Twelve concentric spherical rotors run inside the closed optical head. The six smaller views are cameras on the *same* stationary detector sphere surrounding those hidden rotors. Each beam samples a whole moving stack of crystal windows. You never see any individual rotor's transfer or its actual motion.

## Motion

Use right-handed lab coordinates X right, Y up, Z toward the master camera. Rotations are active. The common indexing geometry is the regular icosahedron with vertices the cyclic coordinate permutations of `(0, ±1, ±φ)`, with independent signs and φ the golden ratio. The **60 ports** are the orbit of the unit vector along `(50,97,100)` under its proper rotation group. Each orientation in this group therefore carries ports to ports. At each port the transverse frame is the corresponding rotation of the base pair (unit vector along `(-97,50,0)`, then the base port direction crossed with this unit vector). This frame turns with a window and agrees with the receiving frame whenever the ports register.

The master takes 40 strokes. Each turns its outer shell one fifth of a turn, right handed about one of the twelve **lab** vertex directions. A decorative inner counter-rotor runs at twice the speed in reverse. The master camera is orthographic, center (960,540), outer radius 406 px. Each red jewel sits at a port on the outer shell. Their arrangement is symmetrical at rest. The intervening motion is essential.

Each stroke occupies eight frames starting at frame zero. Offsets 0 through 6 show equal angular steps from the starting pose through the full turn. Offset 7 is a second stationary frame. Number the strokes 1 through 40. Head readings update at offset 6 and hold until the next update. The initial display is idle. All image coordinates use the upper left corner as origin and pixel centers at half-integers.

Number the hidden rotors **1 through 12, innermost first**. Each has its own clutch and a fixed delay in strokes. The first pair of rotors uses delays 0 and 1, the next 2 and 3, and so on through delays 10 and 11. Within each pair the two leads may be interchanged. All delay assignments stay fixed. On stroke t a rotor with delay d copies the full lab rotation of master stroke t−d, doing nothing for t−d ≤ 0. All start at identity. On stroke 40 exactly three clutches fail and those rotors stay where they were at the end of stroke 39. Everything else runs correctly.

## Light through the stack

Sixty independent pencil beams run radially outward. At every stop each ray passes through exactly one window on each rotor in order. The windows are fixed to their own rotors. Each window contains an unknown finite stack of ideal quarter-wave plates with axes individually set at 0° or 45° to the first transverse axis. A clear window is allowed. The stack can differ at every port. For a plate with axis unit vector a at the given angle and perpendicular b, its action on the two-component complex electric field E is

```
E' = a (aᵀ E) + i b (bᵀ E)
```

Ignore overall phase. For unit intensity define Q = |E₁|² − |E₂|², U = 2 Re(E₂ E₁*), V = 2 Im(E₂ E₁*). An ideal linear analyzer at angle α transmits fraction (1 + Q cos 2α + U sin 2α)/2. The simulation neglects reflections, depolarization, cross-talk, beam width and misalignment.

* Strokes 1–11 drive the rotors while calibrating the detectors directly, bypassing the stack. The injected (Q,U,V) repeats (1,0,0), (0,1,0), (−1,0,0), starting from the first of those.
* Strokes 12–39 measure light launched from the center in state (1,3,5)/√35, after it passes through all twelve rotors.
* Stroke 40 uses the same path with input (1,1,1)/√3. The analyzers switch to uniform 0° for this final exposure.

## Detector views

Each orthographic image has radius 155 px, center x = 180 on the left or 1740 on the right and center y = 180, 540 or 900 from top to bottom. Camera axes are given as (screen right, screen up, toward camera).

|Row|Left|Right|
|---|---|---|
|Top|(Y,Z,X)|(−Y,Z,−X)|
|Middle|(Z,X,Y)|(−Z,X,−Y)|
|Bottom|(X,Y,Z)|(−X,Y,−Z)|

Each circular detector covers a spherical cap of angular radius 0.168 rad centered on its lab port. A beam is expanded across its detector with uniform polarization in the port frame. Through stroke 39 a radial analyzer mosaic uses the local azimuth about that port plus a fixed unknown mounting angle for that detector. The angular coordinate increases from the first transverse axis toward the second. The response in green display units is a stable dark level plus a positive gain times the transmitted fraction. Gain can vary radially. Switching to uniform analysis at the end preserves dark and gain. Avoid rims, specular ornament and edge-on views. Compression is present.

Instrument accuracy is sufficient for the discrete optics. In the most face-on view of each detector the interior out to 0.125 rad gives Q and U within 0.10 each by linear least squares against the three averaged direct calibrations, using the midpoint of the opposite pair as the intercept. The same bound applies to the final Q using the amplitude of that pixel's two calibration responses around the midpoint as modulation gain. The master camera resolves red cores on a majority of front-facing jewel appearances across the five moving frames of each stroke. For this camera check, use direction cosine greater than 2/3 toward the camera and the six-pixel-radius disk around the projected center rounded to its containing pixel. A red core has R greater than twice both G and B over a majority of the disk.

## Submission

Write `/workspace/answer.json` as one UTF-8 JSON object with just the key `"stalled"`. Its value must be an array of three distinct JSON integers in 1 through 12 giving the physical rotor numbers, in any order. Only an exact match scores 1. Invalid JSON, duplicate or extra keys, other types including floats or booleans, or any other answer score 0.
