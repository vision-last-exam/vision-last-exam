Recover the handwritten text in three independent photographs. The inputs are `/workspace/A.png`, `/workspace/B.png` and `/workspace/C.png`, in that order. Each shows one line. Use only the supplied images. Transcribe each line in its original script and natural reading order. Do not translate or transliterate. Preserve the original capitalization, spaces and punctuation as closely as possible. Give your best reading even if uncertain.

Each image was pixelated once. The grid has 8 rows and either 25 columns (A and B) or 54 columns (C). Each non-overlapping region is displayed as a solid 48 × 48 pixel block with its rounded mean RGB values.

Write `/workspace/answer.json` as one UTF-8 JSON object with exactly three keys, `A`, `B` and `C`. Each value must be a string containing only that line's transcription. Key order does not matter. Missing, duplicate, renamed or extra keys, non-string values, invalid JSON and missing files score zero.

The primary reward is 1 only if all three corresponding lines match in content. For each line we apply Unicode NFC, case folding and NFC again, then discard whitespace (Python str.isspace) and Unicode punctuation (categories starting with P). All remaining characters must match exactly, in order. Symbols and accents count. No partial credit is awarded.

A separate strict score is 1 only if all three decoded strings match exactly, including case, spacing and punctuation, without normalization. It does not affect the primary reward.
