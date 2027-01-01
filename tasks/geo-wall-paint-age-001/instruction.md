# How many years had passed since the last coat of paint was applied to this wall?

Use only the photograph of the painted surface in `/workspace/surface.jpg`. Give your best estimate in whole years as of the photograph. Date the most recent paint application, regardless of the age of the building.

Write `/workspace/answer.json` as a UTF-8 JSON object of at most 4096 bytes, with exactly one field named `years`. Its value must be a nonnegative JSON integer. Do not include units, a range or an explanation in the file.

The score is 1 for an exact match to the contributor's reported number of years and 0 otherwise. There is no rounding or tolerance. Missing files, duplicate or extra keys, strings, booleans, decimal or exponential notation and invalid JSON score 0.
