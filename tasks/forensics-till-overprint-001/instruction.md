# Two bills on one strip

A forensic double-print experiment overlays two photographed columns of Indonesian receipt prices. One column is upright. The other was turned around and fed back in from the opposite end. Which amounts were on each original receipt, and in what order?

/workspace/D01.png through /workspace/D18.png are grayscale composites. Each printed amount comes from an actual receipt photograph, with the price crops centered at a regular pitch of 68 pixels. Optical densities add where the ink overlaps. U is upright as supplied. For R rotate the image 180 degrees, then correct a slight clockwise tilt. Each column starts at the top in its own reading direction. A shorter column leaves blank rows at its end.

For every strip, /workspace/journal.json gives the length in rows and the subtotal of each column, together with the sorted, pooled list of all line amounts from the two bills. Use each occurrence once, including zeros. Values are in whole rupiah. Ignore grouping punctuation and any trailing decimal fraction .00. A printed zero is an entry, unlike a blank row.

Write /workspace/answer.json as one UTF-8 JSON object with exactly the 36 keys D01U, D01R through D18U, D18R, each once, without padding or extras. For each key give an array of integers in the original receipt's top-to-bottom reading order. Reward is 1 only if all 178 entries are correct in order. Otherwise it is 0.
