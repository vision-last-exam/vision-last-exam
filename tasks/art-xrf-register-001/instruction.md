# Register the XRF maps

A conservation lab scanned part of a reconstructed oil painting with X-ray fluorescence (XRF). In this exercise, three signal maps have lost their element labels and the orientations of two maps are unknown. Four short line scans from the same measurements survive. Use only `/workspace/plate.png` and the rules below to restore the registration and locate the scans.

## Maps

Each 17 × 17 map represents one of Fe, Cu and Pb, once each. A is the coordinate reference. For B and C independently, find the operation to **apply to the displayed map** to align it with A. The eight possibilities are:

- N0, N1, N2, N3 — rotate clockwise by 0, 1, 2 or 3 quarter turns.
- H0, H1, H2, H3 — first flip left to right, then rotate clockwise by that many quarter turns.

The map codes refer to the cells only, excluding the surrounding text. Use zero-based [x, y] cell coordinates in A, with x increasing rightward and y downward. Each line T1 through T4 visits four consecutive cell centers in a straight line. Each step is the same one-cell move in one of the eight compass directions, including diagonals. Different scans may intersect or share directions. All four use the same registration.

## Reading the line scans

The plot columns below the maps are Fe, Cu and Pb from left to right. Each panel overlays four spectra, one per site. Start at the numbered orange squares on the left, **site 1 at the bottom**. Each starting square marks that spectrum’s own zero. Follow each dark line to the right through nine equally spaced energy bins. At a line crossing continue straight. Only orange squares are data markers. Follow the straight segment between consecutive marker columns even if it crosses several other segments. Do not count intersections as data points.

Use marker centers in the original raster. Height is the vertical distance in pixels above that spectrum’s starting square. The nine bins have equal energy width. The middle three bins in the shaded region cover the characteristic line. The other six bins measure local background. Estimate net signal by summing the three central heights and subtracting half the sum of the six background heights. The zero marker is excluded.

Each panel has its own vertical scale. The maps also have independent contrast stretches. Compare **only the strict order of the four sites** within each panel. Greater net signal must correspond to a brighter cell on the registered map for that element. A tie on any of the four sites within one element is not a match. Do not compare absolute intensities between panels or assume that map gray values are proportional to the measured heights.

## Submission

Write `/workspace/answer.json` as one UTF-8 JSON object of at most 4096 bytes. Use unique keys and exactly these three fields:

- "elements" is an object with keys "A", "B", "C". Each value is the element symbol "Fe", "Cu" or "Pb" with the capitalization shown. Use each once.
- "align" is an object with keys "B", "C". Each value is one operation code from the list above.
- "tracks" is an object with keys "T1", "T2", "T3", "T4". Each value is an array [x1, y1, x4, y4] giving the first and last sites in that order. Coordinates must be JSON integers from 0 to 16, excluding booleans and floating-point values.

All labels, operations and directed endpoints must be correct for credit.
