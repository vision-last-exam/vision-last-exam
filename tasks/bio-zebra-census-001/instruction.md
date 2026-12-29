# Reunite three field photographs per zebra

In /workspace, P01.png through P32.png show an oblique front-right or rear-right view of the right flank of 32 different Grevy's zebras. A01.png through A24.png show hindquarter-side crops, and B01.png through B24.png show shoulder-side crops. These crops come from more lateral views. The two sets refer to the same 24 animals in independently shuffled order. For each animal, all three views come from different photographs. There are eight unused P images.

Match every A and B to its P using the supplied images only. All source flank boxes were normalized to 600 by 300 pixels before cropping. A covers columns 12 through 251 and B columns 348 through 587, both on rows 48 through 239 (zero-based). Expect pose changes, variable framing and local contrast enhancement.

Write /workspace/answer.json as a UTF-8 JSON object with exactly two keys "A" and "B". Each value is an array of 24 distinct integer P indices from 1 to 32 in ascending query order (01 through 24). Both arrays must use the same set of P indices. No extra fields, prose or duplicate keys. Reward is 1 only if all 48 assignments are correct, otherwise 0.
