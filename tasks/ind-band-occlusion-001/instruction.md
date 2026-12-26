# Decode clipped five-band resistors across paired exposures

The six simulated racks in /workspace/assets/rackG_V.png have G from 0 to 5 and V either 0 or 1. The two exposures show the same four components in the same positions and orientations. The clips move between exposures. Every band can be seen in at least one. Each view has its own color cast. The swatches across its top show, from left to right, black, brown, red, orange, yellow, green, blue, violet, gray, white, gold and silver. Match band interiors to these local references.

Read each component starting at the end opposite its gold or silver tolerance band. The first ten swatches encode digits 0 through 9 in order. The first three bands form a decimal integer and the fourth gives the exponent of ten by which to multiply it. The fifth band means 5 percent for gold or 10 percent for silver. The raised dark clips and their pins are not bands.

Return a flat sequence of 24 pairs [resistance_in_ohms, tolerance_in_percent], one per component in increasing rack order and top to bottom within each rack. Report the positive tolerance magnitude.

Write a UTF-8 JSON array to /workspace/answer.json, at most 65536 bytes. Use integer literals only, without decimal points or exponents. All entries must match exactly in the specified order. Missing or extra entries, malformed output and wrong types fail. The binary reward is 1 for a complete correct answer and 0 otherwise.
