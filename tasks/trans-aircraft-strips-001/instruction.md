## Task

**Restore an aircraft recognition archive**

Reconstruct 60 entries of an aircraft recognition manual. Each entry describes a different aircraft design with six drawings and four halftone photographs. The drawings were shuffled and the photographs were cut into vertical pieces. Recover every photograph and return it to the correct entry. No aircraft names are needed.

## Inputs

The file `/workspace/assets/inventory.csv` lists 2,760 pieces by string ID, PNG sheet and rectangle. Coordinates start at zero in the upper left, in pixels. Crop with `image[y:y+height, x:x+width]`. Keep the full rectangle, including all white padding. The numbers within each kind of ID were shuffled independently.

Each entry has one drawing from each of six decks.

| View | Silhouette with linework | Shaded drawing |
| --- | --- | --- |
| Planform from above or below | P | U |
| Head on | F | V |
| Side profile | S | W |

The shaded drawings are printed diagonally. Within an entry the three silhouettes are at approximately one scale and the three shaded views at approximately another. Neither scale is fixed across designs. Viewing direction and small details can differ between drawings.

## Requirements

### Photographs

Each of the 240 photographs was centered on a white field 1,536 pixels wide and 1,200 pixels high before cutting. From left to right it consists of a 384-pixel left margin piece (L), eight 96-pixel interior strips (T) and a 384-pixel right margin piece (R). All pieces are 1,200 pixels high. The cuts have no gaps or overlaps. Both margin pieces are upright and have stayed at their original height. Their pairing is unknown. All 1,920 interior strips are in one pool.

Each interior strip may be reversed horizontally, vertically or both, and displaced vertically. The original pixels are retained without resizing. To restore a strip, first apply one of these operations to the stored rectangle.

| Code | Operation |
| --- | --- |
| N | Leave it unchanged |
| H | Reverse the columns, exchanging left and right |
| V | Reverse the rows, exchanging top and bottom |
| R | Reverse both axes, a 180-degree rotation |

Then translate the result vertically by **dy** pixels, chosen from `-24, -12, 0, 12, 24`. Positive means down. Fill newly exposed rows with white and discard rows outside the rectangle. A correct placement discards no printed ink. The order of the reflection and translation matters.

All four photographs of a design must be found in the common pool. The four were originally printed on one page in two columns of two. Widths within a column and the total heights of the two columns often agree approximately, with exceptions. There is no fixed viewpoint, scale or order. Some photographs show a formation. Paint, markings, equipment and even wheels versus floats can vary between examples of the same design.

## Output Format

Write a UTF-8 JSON array to `/workspace/answer.json`, at most 262144 bytes. Submit only the array.

- The outer array has 60 entries, in any order.
- Each entry is an array of seven items. The first six are drawing ID strings in the order **P, F, S, U, V, W**. The seventh is an array of the four photographs for that design, in any order.
- Each photograph is a three-item array containing its left margin ID string, an array of its eight interior strips in **left-to-right order**, and its right margin ID string.
- Each interior strip is a three-item array containing its T ID string, the uppercase operation code string, and the integer **dy** in pixels. Report the corrections to apply, with reflection first. Use JSON integers for dy, without a decimal point or exponent.

Use every ID exactly once, exactly as listed.

## Scoring

The score is 1 if all entries, pieces, orientations and translations are correct and 0 otherwise.
