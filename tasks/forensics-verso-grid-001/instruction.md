## Task

**Restore the binding order**

An archive contains narrow strips cut from photographs of both sides of 16 manuscript leaves. All the strips were mixed together. None is marked with a leaf number or a reliable orientation. Recover the original sequence of leaves in the bound volume.

## Inputs

- `/workspace/H001.png` through `H064.png` are horizontal strips from the front photographs (864 × 84 pixels each).
- `/workspace/V001.png` through `V064.png` are vertical strips from the back photographs (84 × 1296 pixels each).
- Every leaf contributes four H and four V strips. Neighboring cuts leave **at least 24 pixels of missing material** on a face. Within one front, the left edges of its strips differ by at most 90 pixels. Within one back, the top edges of its strips differ by at most 156 pixels.
- Each image can be flipped left to right, top to bottom, both ways or neither, independently. Apart from these flips the grayscale crops are unchanged. There are no adjoining cut edges to match. The two photographs of a leaf may differ slightly in scale, tilt and paper curvature. Faint marks can show through the paper.

## Requirements

These leaves form a single consecutive run with no missing pages. The back of one leaf faced the front of the next. Traces from a facing page can be much fainter than marks from the opposite face of the same sheet. Neither end of the sequence is marked.

## Output Format

Identify each leaf by the smallest numbered H strip among its four front strips. Write one UTF-8 JSON object at `/workspace/answer.json` with the single key `order`. Its value is an array of the 16 distinct leaf IDs in their original order, first to last. Use the uppercase H, three digits with leading zeros, and no extension. The back of the first listed leaf faced the front of the second, and so on.

## Scoring

The exact directed sequence scores 1. Any other answer scores 0, including missing, extra or duplicate keys, incorrect types, invalid JSON or files over 1,048,576 bytes. Only the sequence is graded.
