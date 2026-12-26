# Infer hidden masses from coupled lever equilibria

In /workspace/assets/beamG_J.png, G runs from 0 to 3 and J from 0 to 5. Each group of six simulated equilibria uses its own set of masses. The top legend shows coral, turquoise, yellow, violet and white from left to right. Within a group all blocks of a given color have equal mass. A white block is always 10 grams. The four other masses are positive whole grams and may change between groups.

Each beam is horizontal and in static equilibrium about its orange central pin. The beam's weight acts through the pin. Cords are massless. The equally spaced attachment holes are one unit apart, with the pin at zero. Each hanging block acts at the hole where its cord meets the beam. Count repeated blocks separately. Cord length does not affect the moment arm. The total clockwise moment equals the total counterclockwise moment.

Return four arrays in group order. Each contains the four unknown masses in grams in the order coral, turquoise, yellow, violet.

Write a UTF-8 JSON array to /workspace/answer.json, at most 65536 bytes. Use integer literals only, without decimal points or exponents. All entries must match exactly in the specified order. Missing or extra entries, malformed output and wrong types fail. The binary reward is 1 for a complete correct answer and 0 otherwise.
