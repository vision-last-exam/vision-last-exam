# Follow four annual growth bands around a pine cross section

Use only the 1842 × 1842 colour scan in `/workspace/scan.png`, the coordinates
in `/workspace/probes.json` and local computation. Do not look up the source
image or annotations. Work in original pixel units. Coordinates are [x, y],
with (0, 0) at the centre of the top-left pixel, x increasing rightwards
and y downwards. Use the supplied `center` as the pith O.

Each of the four labelled points A, B, C and D is inside a different
annual growth band. One band includes both the lighter and darker growth
zones of a year. Trace it between two consecutive annual boundaries.
Where a crack or stain interrupts a boundary, continue the boundary by
continuity. Do not subtract the area of a crack.

1. Rank the four bands by increasing **whole-band area**. This is the
   area enclosed by the outer boundary minus the area enclosed by the
   inner boundary, integrated around the entire disc.
2. For each point P, locate **the same band on the opposite side** of
   the pith. Follow the ray O + r (O − P) / ‖O − P‖ for r ≥ 0. Let
   r_in and r_out be the distances from O to the intersections of that ray
   with the band's inner and outer boundaries. Estimate (r_in + r_out) / 2
   in pixels. Report a distance from O, not from P.

Write one UTF-8 JSON object in a regular file at `/workspace/answer.json`
of at most 4096 bytes. Use exactly these two keys and no duplicate keys
at any level.

- `order` is a four-character string using each uppercase letter A through D
  once, from smallest area to largest.
- `radii` is an object with exactly the keys `A`, `B`, `C` and `D`.
  Each value must be a nonnegative JSON integer for that label's opposite
  midpoint distance. Do not use floats, strings or booleans.

The score is 1 only if the order is exact and every distance is within
10 pixels, inclusive, of the corresponding unrounded midpoint in **each**
of three independent manual tracings. Otherwise the score is 0.
