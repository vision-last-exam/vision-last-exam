## Task

Reconstruct 36 circular study indexes from mixed-up cards showing historical Japanese handwriting. A card may have been turned upside down as a whole. Recover its orientation, the class of its first character and its successor in the index. The indexes are constructed from real glyphs and carry no linguistic message.

## Inputs

The files are in /workspace/. All numbering starts at zero.

Reference plates

Each of atlas0.png through atlas6.png contains 7 rows and 4 columns of 28 × 28 pixel glyphs, with no gaps. All reference glyphs are upright. On plate p row j shows four different examples of class 7p+j, where j ranges from 0 to 6. There are 49 classes numbered 0 through 48. Historical forms of the same character can differ considerably.

Index cards

Each index is a circle of 26 distinct classes drawn from the 49. The subset and order are unknown and can vary between indexes. Each class has one card. With that card upright, its own glyph appears above a glyph of the next class clockwise. The two appearances of a class in the same index are independently written examples. A class occurs exactly once in each role.

In excerpts.png each of the 36 rows, from top to bottom, is a separate index. There are 26 cards in a row, numbered 0 through 25 from left to right in their displayed positions. A card is 28 pixels wide and 56 high. Each half is one 28 × 28 glyph. Cards touch without borders. The cards in each row are shuffled. Independently, each card was either left upright or rotated by 180 degrees, which swaps the halves and inverts both glyphs. The file format.json summarizes the dimensions.

## Requirements

- "turn" is 0 if the displayed card is upright, 1 if it needs a 180-degree rotation to become upright.
- "first" is the class ID of the upper glyph AFTER correcting the orientation. The 26 IDs in a row must be distinct.
- "next" is the displayed card ID whose corrected upper glyph has the class of the current card's corrected lower glyph. Each row must form one directed cycle of length 26.

## Output Format

Write /workspace/answer.json with exactly three keys. Each value must be an array of 36 arrays of 26 integers, in displayed row and card order.

Use the original card IDs even after turning cards.

Submit a regular UTF-8 JSON file of at most 65,536 bytes. No extra keys, duplicate keys, floats or booleans.

## Scoring

Reward is 1 only when every orientation, class and link matches the source records, and 0 otherwise.
