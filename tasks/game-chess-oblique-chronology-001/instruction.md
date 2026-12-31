## Task

**Over-the-Board Chess Chronology From Free-Viewpoint Photographs**

Recover the exact chronological order of the 20 photos and the exact half-move played between each pair of consecutive photos.

## Inputs

`/workspace/assets/photos/` contains **20 smartphone photographs** (`photo_01.jpg` .. `photo_20.jpg`, each `1600x1600` px) of a **single real over-the-board chess game** played on a printed roll-up mat. The photo labels were assigned in random order.

## Requirements

### Physical Setup

1. **Consecutive positions:** Each photo was taken right after one half-move (ply). The 20 photos show **20 consecutive positions** of the same game. There are no gaps and no duplicates. Two photos that are adjacent in time differ by exactly **one legal half-move** under standard FIDE rules. Castling, en passant, and promotion all count as one half-move.
2. **Free camera viewpoint:** The handheld camera moves between photos. Viewing angle, viewing side, distance, and in-image rotation of the board all change from photo to photo.
3. **Board orientation:** The mat border prints the file letters `a`–`h` and the rank numbers `1`–`8`. Use these printed coordinates. White's pieces are the light/cream set and Black's pieces are the black set. In standard orientation, `a1` is a dark square at White's lower-left.
4. **Off-board pieces:** Pieces standing on the table outside the mat have been captured and are no longer on the board.

## Output Format

Write `/workspace/answer.json` as a UTF-8 JSON object with exactly these four keys. The values below are **placeholders, not answers**:

```json
{
  "chronological_order": ["<photo_XX.jpg earliest>", "<...>", "<photo_XX.jpg latest>"],
  "moves_uci": ["<uci move 1>", "<...>", "<uci move 19>"],
  "first_mover": "<white|black>",
  "total_captures": "<integer>"
}
```

- `chronological_order`: a list of all **20** filenames (`"photo_01.jpg"` .. `"photo_20.jpg"`), each exactly once, from earliest to latest position.
- `moves_uci`: a list of exactly **19** moves. `moves_uci[i]` is the half-move that turns the position in `chronological_order[i]` into the position in `chronological_order[i+1]`. Use lowercase **UCI coordinate notation**:
  - from-square then to-square, e.g. `"g1f3"`;
  - castling is written as the king's two-square move: `"e1g1"`, `"e1c1"`, `"e8g8"`, or `"e8c8"`;
  - en passant is the capturing pawn's from-square and to-square;
  - promotion adds the lowercase piece letter: `"e7e8q"`, `"b2b1n"`.
- `first_mover`: `"white"` or `"black"`. This is the colour of the side that plays `moves_uci[0]`.
- `total_captures`: a JSON integer. It counts how many of the 19 moves capture a piece, en passant included.

## Scoring

### Grading (binary, `reward` in {0, 1})

- The JSON must be an object with **only** the four keys above. Duplicate or whitespace-padded keys, extra keys, `null`/`NaN`/`Infinity`, booleans or strings in place of `total_captures`, wrong list lengths, repeated or unknown photo names, and malformed UCI strings all score `reward = 0`.
- `reward = 1` requires **all** of the following:
  1. `chronological_order` matches the true order exactly, at all 20 positions;
  2. `moves_uci` matches the true move sequence exactly, for all 19 moves;
  3. `first_mover` is correct; and
  4. `total_captures` is correct.

Anything else scores `reward = 0`.
