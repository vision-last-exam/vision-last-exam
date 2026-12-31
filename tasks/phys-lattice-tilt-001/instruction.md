Determine the mean local cubic lattice parameter of the Pd core and the Pt shell of one strained nanoparticle. Estimate both values in ångströms from the supplied electron microscopy tilt series. The crystal is approximately face-centered cubic (FCC) and coherent across the interface. Bulk reference values need not describe this specimen.

The 33 aligned 300 × 300 projections are numbered from 01 in the order of `angles.csv`. Angle units are degrees. Image values are on a common linear scale with near-zero background. For these images Pt contributes stronger scattering than Pd. Treat them as approximately parallel projections. Positions below use pixels (0.3530 Å per pixel).

- In the acquisition frame a site at (X,Y,Z) contributes at zero-based row 150 + X cos θ − Z sin θ and column 150 + Y. Rows increase downward. Trigonometric arguments must use the angle units appropriately.
- `frame.csv` is a 3 × 3 orientation calibration. Multiply a column vector expressed in the nominal cubic axes by this matrix to obtain its acquisition-frame coordinates. The calibration sets directions, not spacings.

Use the mean of **local** conventional unit-cell parameters for each central species. The reference uses atom positions and a translated, rotated, uniformly scaled FCC fit at each assigned site with its available first-shell neighbors. The small surface population of Pd separate from the compact core is excluded. Report cell edges, not distances between nearest atoms.

Write `/workspace/answer.json` with just the two finite numeric fields `Pd` and `Pt` in Å. Each must be within 0.020 Å of the respective mean, inclusive.
