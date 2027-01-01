# Read twelve barcodes that are too small to see

The images `/workspace/label_01.png` to `/workspace/label_12.png` each show the bars of one EAN-13 barcode on a product. They were cut from phone photographs taken with a lens that could not focus, and then reduced in size. The narrowest bar is now only about 0.7 pixels wide, so narrow bars and gaps run together into grey.

Work out the 13 digits of every barcode.

## What is known

- Every image shows one complete EAN-13 symbol, from the first guard bar to the last, with a little of the light margin on both sides. The digits printed under the bars have been cut off. Small marks from the surrounding label may be visible at the edges.
- In every image the bars run roughly from top to bottom. They can lean by several degrees, and the bar pattern can be slightly wider at one end than at the other or slightly curved, because the photographs were hand-held.
- Some images are upside down (turned by 180°). They are not marked. No image is mirrored.
- The images are 8-bit RGB PNG files. The size was reduced by averaging over the pixel area. The amount of blur and the lighting differ between images.
- All twelve codes are different and follow the EAN-13 standard, including the check digit. In this standard, the pattern of odd and even parity in the left half encodes the first digit.

## Output

Write `/workspace/answer.json`:

```json
{
  "codes": {
    "label_01": "<13 digits>",
    "label_02": "<13 digits>"
  }
}
```

- `codes` must have exactly the twelve keys `label_01` to `label_12`. The example shows only two.
- Each value is a string of exactly 13 digits, without spaces, starting with the first digit of the EAN-13 code. Give the code as it reads when the label is the right way up.
- Extra, missing or repeated keys make the answer invalid.

## Scoring

The reward is 1 if all twelve codes are correct in every digit. Otherwise it is 0.
