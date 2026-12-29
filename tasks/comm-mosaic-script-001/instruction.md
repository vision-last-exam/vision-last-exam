A.png, B.png and C.png have been pixelated. Recover the original text in each image.

Write /workspace/answer.json as a UTF-8 JSON object with exactly three keys, A, B and C. Each value must be the corresponding transcription, preserving case, spacing and punctuation.

All three strings must match after Unicode NFC, case folding, NFC again, then removal of whitespace (Python str.isspace) and Unicode punctuation (categories starting with P). All other characters must match exactly and in order. The reward is 1 for three matches and 0 otherwise. A separate strict score requires three exact strings. A missing file, invalid JSON, missing, duplicate or extra keys, or non-string values score zero on both measures.
