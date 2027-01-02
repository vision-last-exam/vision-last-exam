# Lost over Bennu

Locate 24 laser-altimeter swaths on an optical map of asteroid Bennu. You have unlimited offline access to the supplied raster data in /workspace/assets. Do not use external data.

The 1600 by 1600 grayscale atlas.png is a real orbital optical mosaic. One map pixel represents 5 cm on the map projection. The upper-left pixel center is (0, 0), with x increasing rightward and y downward. The image records reflected brightness, including rock shadows, varying albedo and mosaic seams. It is not a height map. The lighting direction is unknown.

Each P01.png through P24.png is an independent three-row, 257-column, single-channel unsigned 16-bit range product. Read it at native bit depth. It samples an independently measured laser terrain model regridded to the atlas projection. Subtract 32768 to obtain relative surface radius in millimeters, with one common arbitrary vertical offset per swath. Larger values indicate higher terrain. These tracks were sampled from a real terrain model for this task, not flown as a formation.

The three rows are parallel, straight tracks. All distances below are in atlas pixels. Let A be the starting point of the swath centerline and u its unit direction. Define v = (-u_y, u_x). Sample column j of row i measures the location A + j u + (24 i - 24) v, with indices starting at zero. The centerline therefore coincides with row 1. Find A and the directed end B = A + 256 u for each swath. All tracks fall inside the map. Swaths may overlap. Expect some residual registration error between sensors.

Write /workspace/answer.json as one UTF-8 JSON object, at most 16384 bytes. Use exactly keys P01 through P24. Each value must be [[xA, yA], [xB, yB]] in that order. Coordinates are finite JSON numbers in [0,1599], possibly fractional. Duplicate keys, strings in place of numbers, booleans, malformed JSON and incomplete or extra entries are invalid.

A swath is correct when BOTH directed endpoints are within Euclidean distance 16 pixels inclusive of their respective references. The reward is 1 for a valid submission with at least 21 correct swaths and 0 otherwise. Reference positions are defined by the georeferenced sampling geometry. No rounding before comparison.
