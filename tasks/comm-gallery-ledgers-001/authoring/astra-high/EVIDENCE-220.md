# The sixty-dollar discrepancy

**One visual error in 199 lots.** Both ledgers associate stock no. 220 with the second panel of sales folio 151. The disagreement concerns a single handwritten digit. The submitted stock reading is 101.88 and the posted amount is 161.88. Both observations below are from the public task input. Dollar values refer only to the historic books.

## Check without trusting a current catalogue

1. In [the stock row](item-220-row.png) locate 220 at the bottom of spread 15, the next-to-last row. Follow Bruck Lajos across to the January 31 disposition. The destination and the reference to 151 distinguish it from neighboring rows. In [the amount](item-220-amount.png) the middle digit has an ascending extension above the oval, unlike the closed zeros in the nearby 2,000. The fraction is 88 cents.
2. In [the journal](folio-151-customer.png) the second of three lines in the customer bill has the same artist, the stock folio reference 15 and the amount 161.88. This is the first line **in scope**. Its neighbors are 140.00 on a different stock register, and 144.37 for item 352.
3. Independently read [the right-hand addition](folio-151-arithmetic.png). The posted total is 446.25. Subtracting 140.00 and 144.37 leaves **161.88**. A reading of 101.88 produces 386.25, short by 60.00. The in-scope charges total 306.25, with no conversion, credit or redistribution on this pair. This calculation is diagnostic. The original answer key and score have not been edited.

There is a further check in the CC0 Getty Provenance Index, record **K-240**, stock book 3, page 15, row 49. It agrees on sale folio 151 and 161.88. This item already had that value in the sealed pre-index reading. The two earlier corrections and the 16 index exceptions occur on other lots.

## Replay

Run `python difference.py TASK_ROOT answer.json` in a writable copy of this directory. It checks the integer arithmetic and the sole difference and regenerates the four native-resolution crops from the public scans. Every crop is a lossless excerpt, without overlaid ink. The input rectangles and digests are recorded in [amount-proof.json](amount-proof.json). A reviewer still needs to read the original handwriting.

For the whole-ledger cross-check, use `python ledger.py TASK_ROOT LABELS_JSON before-index.json answer.json`. Obtain the companion CSV pinned in the supplied `authoring/rebuild.py`. Select the same columns, pages and order as its `reference()` function, and save that function's `blob` before the checksum assertion as LABELS_JSON. The checksum is verified again by ledger.py. [observed.json](observed.json) records the output. The comparison uses the compiler's written observations for the wider stock-side check. It is not an independent full transcription. For line-by-line caveats, including the two early errors, see [authoring notes](../README.md).

The program's exact reading of 101.88 appears in [the solver's own stock notes](program/stock.txt). The stock item, panel, rank and amount are scored together in a linked register. The wrong digit changes an actual recorded charge. The entire rest of this attempt agreed. This single observation neither establishes a repeated failure nor by itself validates unrelated entries.

Source material courtesy of Getty Research Institute, Los Angeles, M. Knoedler &amp; Co. records, 2012.M.54, boxes 3 and 63. See [NOTICE](../../NOTICE) for credits. No redistribution of a modern editorial transcription is necessary for this check.
