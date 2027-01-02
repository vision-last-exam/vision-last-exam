# Which keys failed to advance their own number wheel?

Watch the old adding machine in `/workspace/bench.mp4` with the original sound in `/workspace/bench.wav`. The files start together. Count a stroke when a finger operates a numbered key and the metal arm above that column's wheel dips and returns. Fingers can also rest on other keys.

Find every key that **at least once** left its own wheel with **no net forward step**. Compare the settled wheel immediately before the stroke and after release. Even a single numeral of retained advance counts as success, including through a wrap. Ignore movement on neighboring wheels. The extra wheel at far left has no numbered keys.

Write `/workspace/answer.json` with exactly one key `keys`. Its value must be an array of distinct two-digit strings. The first digit is the column of numbered keys, 1 to 8 from left to right. The second is the number printed on the key. The exact set in any order earns 1. Missing or extra keys, duplicates and malformed answers earn 0.
