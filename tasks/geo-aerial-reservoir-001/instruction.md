Identify the large branching reservoir visible on the right side of the aircraft-window photograph at `/workspace/input.jpg`. Give the city that contains it and the name of the reservoir. The target is the body of water, not the aircraft's position, flight route or destination. Use only the supplied photograph and your own knowledge. No web searches, external maps or reverse image searches.

Write a single UTF-8 JSON object (at most 4096 bytes) to `/workspace/answer.json` with exactly two unique keys:

- `"city"`: the city's name, with or without its city suffix.
- `"reservoir"`: the local proper name of the reservoir, with or without the generic word for reservoir.

Use one name per field, as a string in Chinese or standard unaccented Hanyu Pinyin. The English suffixes "City" and "Reservoir" are also accepted. Case, whitespace and full-width versus half-width forms are ignored. Do not include provinces, explanations or alternative guesses. Both names must be correct for a score of 1. All other answers score 0.
