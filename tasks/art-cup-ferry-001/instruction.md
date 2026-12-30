# Lantern Pool

A clockwork garden stages the floating-cup custom. The water is sculpted lacquer. The 36 lidded cups glide on concealed carriers and look alike. Eight carry one brass insert each. At the **long intermission halfway through the performance**, a curator wants to lift just those eight for inspection. Which berths must they visit?

Use the simulated film `/workspace/garden.mp4` (16 frames/s, frames numbered from zero). The performance continues after intermission without anyone actually touching the cups.

## Reading the garden

Look from the edge nearest the camera, as in the first shot. Number the six berths in the front row 1 to 6 from left to right, then the next row 7 to 12, continuing to 36 in the far right corner. Use the artwork's own axes throughout, even when tilted. Distances below are in berth pitches.

* Frames 0–15 show the level rail bed. The circular ferries overlap at the berths. Frames 16–47 are four successive calibration loads of eight frames each. Each visible gold stack is equivalent to **one** insert. Frames 48–63 show the garden dressed for performance with empty cups as the deck relaxes.
* Each change of loading takes effect immediately after the preceding frame was measured. Nothing resets the deck. The deck starts level and motionless. At frame 64 the inserts are in place. The first stroke starts at frame 72. There are 24 strokes of 16 frames each, with **16 extra frames with carriers stationary after stroke 12**. Report the berths in that extra rest. No inserts move between cups.
* For each stroke the mechanism selects either rows or columns. It pairs adjacent lines as 1–2, 3–4, 5–6 or as 2–3, 4–5. Within each paired strip, it pairs positions along the strip in either of those same two ways, independently per strip. This activates one circular ferry for every resulting square of four berths. Every activated ferry carries its four cups through a quarter turn, independently clockwise or counterclockwise. Unpaired sites stay put. The choices may change at every stroke.
* All active ferries move together. At within-stroke time j in frames (including fractional times) the fraction of the turn completed is 3u² − 2u³ with u = min(j/12, 1), 0 ≤ j ≤ 16. The lids are about 0.22 pitch above the berth plane.

## Mechanics and optics

The platform pivots about the center of the berth plane. Two opposite pairs of linear vertical springs along the two diagonals resist tilt. Within a pair the stiffnesses are identical. The pairs can differ. Two more pairs of vertical viscous dampers act along the row and column axes, possibly with different damping along each axis. The springs respond to height differences between opposite points on the rigid deck and dampers to the time derivatives of such differences. The bare structure and decoration are counterbalanced. Each insert acts at its berth-plane center, traveling with the carrier. The empty carriers balance even while turning. Gravity is vertical. Balance torques continuously including linear viscous resistance. The model neglects inertia and dry friction. The platform has no yaw drive. From level the deck follows the shortest rotation into its tilted plane. The camera and lower plinth stay fixed.

The bearing axes on each diagonal are fixed in the deck, symmetrically spaced about its center. The four green corner inlays are centered on the berth plane at the corners of a concentric square of side 6.70 parallel to the grid. The ideal pinhole camera aims at the pivot. Its focal length is 1830 pixels, with principal point at (720, 475.2) measured from the upper-left boundary of the image. There is no lens distortion.

## Submission

Write `/workspace/answer.json` as a UTF-8 JSON object with exactly one key `loaded`. Its value must be an array of eight distinct JSON integers in 1–36. Order does not matter. Exact set agreement earns 1 and everything else earns 0. Duplicate or extra keys, fractions, exponent notation, strings in the array, booleans and nonfinite values are invalid.
