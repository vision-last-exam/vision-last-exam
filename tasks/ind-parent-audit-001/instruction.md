Where should a metallurgist re-examine the reconstruction of this steel? A reconstruction from the quenched state can absorb an annealing twin into a neighbouring grain. Map **all sites** in an audit window where the reconstructed austenite and the measured high-temperature austenite have the orientation relationship of a twin.

The observations cover the same SA540 surface. Use the 349 × 349 hot grid. Coordinates start at (0,0) at the upper left, with x increasing to the right and y down, one micrometre per pixel centre.

* `reconstruction.png` is the computed parent orientation, in its own unregistered cold scan. The three 1166 × 1166 panels have 0.3 micrometre spacing.
* `survey.png` gives the high-temperature orientation on a sparse grid. Both x and y run through 0, 4, 8, …, 348. The dense hot orientation scan is reserved for checking.
* `quality.png` is the band contrast recorded with the dense hot scan. `relief.png` is a thermal-etch view at four pixels per micrometre. It has been approximately aligned to the same extent. Local boundary positions can differ.

Each orientation PNG has three panels side by side. In `survey.png` each panel is 349 × 349. Both scans use the upper-left centre convention and the same axis directions. At the same pixel in each panel decode the unsigned 16-bit values v as (v − 1)/100 degrees. A zero code marks unavailable data. Use the three angles (a,b,c) as the active crystal-to-sample rotation Rz(a) Rx(b) Rz(c) on column vectors. Orientations are equivalent under right multiplication by a proper cubic symmetry.

The specimen was repositioned. Expect a small affine displacement (less than 15 micrometres per axis in the audit region) and a common change of stage orientation below 2°. The two grids are in the same nominal units. Most valid reconstructed parent orientations agree closely with the hot parent at the corresponding location. Register them. The reference audit uses an independent alignment to the original child-phase scan and samples the nearest reconstructed pixel.

Use the following definition for the audit.

1. In the square 55 ≤ x,y ≤ 293, compare the reconstructed rotation P to the dense hot rotation H. Discard points without both austenite measurements.
2. Count a point when the relative orientation H⁻¹ P is within 5° of a rotation of 60° about a ⟨111⟩ axis, allowing cubic symmetries on either side. The distance between two rotations is the angle of their relative rotation. Use the hot measurements and images to infer the orientation between sampled points.
3. Include every qualifying point, even an isolated one. Do not fill gaps in the reference definition.

Write `/workspace/answer.json` with a single key `mask`. Its value is a list of 239 strings in increasing y order. Each string contains 239 characters in increasing x order. Use `1` for a qualifying point and `0` elsewhere. The first character of the first string represents (55,55).

The Dice overlap between your positive set and the reference must be **at least two thirds**. This is twice the number of common sites divided by the sum of the two set sizes. The scale of this tolerance is the change in overlap from displacing the reference by one hot pixel.
