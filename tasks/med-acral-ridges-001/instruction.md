Reunite interrupted plantar dermoscopy fields with contrast-normalized central details and identify the whole-field parallel ridge pattern. All lesions are melanomas confirmed by histopathology. The outcome is a high versus low level of reader agreement on a specific visual sign, not malignancy.

F01.png through F10.png in `/workspace/assets/` contain the colour context outside a central disk of radius 140. The shuffled files T01.png through T10.png contain the green-channel detail within radius 124. The intervening annulus is missing. Each 448 by 448 image is centred at (223.5,223.5) using zero-based pixel centres. Tiles have been turned by multiples of 90 degrees without scaling or mirroring. Tile intensities are linearly normalized from their first to 99th percentiles, with clipping. Grey padding is not tissue.

Identify each field's tile, the clockwise quarter-turns needed to restore its orientation and the reader-consensus class of the original lesion. Class 1 means at least two thirds of readers endorsed parallel ridge pigmentation and at most one sixth endorsed parallel furrows. Class 0 means at most one sixth endorsed parallel ridges. No other cases are included.

Return keys F01 through F10 with values `["<tile stem>",<clockwise turns>,<class>]`. Use each tile exactly once. Turns must be an integer from 0 through 3 and class an integer 0 or 1. All components must match exactly.

Submit a single UTF-8 JSON object at `/workspace/answer.json`. Use the exact case-sensitive keys and array lengths specified. No extra, missing or duplicate keys. Integers must use integer JSON notation. Floats, booleans, non-finite numbers and null are invalid. A single failure scores 0. A fully correct submission scores 1.
