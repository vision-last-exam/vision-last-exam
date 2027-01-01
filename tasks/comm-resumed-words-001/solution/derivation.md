## Recovering the correction register

Compare the horizontal or oblique cancellation through the body of a word with nearby crossbars and the ordinary joins of this cursive hand. Then compare the surviving ascenders, descenders and terminal strokes against the later live form on that line. The entries below use the page number of the input. Heights y are approximate from the top of the original-resolution image, for inspection only. Brackets show deletion. The readings retain the base spelling, with long s normalized.

| Page | y | PAGE text records | Reading | Gap |
| --- | --- | --- | --- | --- |
| 05 | 2340 | 37 | [sy] die sy | 1 |
| 15 | 340 | 1 | [vnd] als vil es an im ist · vnd | 6 |
| 16 | 1020 | 13 | [die] ewicklich die | 1 |
| 16 | 1480 | 23 | [der] nun der | 1 |
| 19 | 880 | 10 and 12 | [er] so wurtt jm kain // gnäd mit getailt den er | 8 |
| 19 | 940 | 13 | [sich] hab sich | 1 |

* Page 05, bottom line. Look for the shaft descending through the short struck form after *durch*. The retained copy after *die* has the same descending y.
* Page 15, top line. Compare the darkened first conjunction with the conjunction after the point on the right. The point is punctuation. The six intervening words run from *als* to the first *ist* after it.
* Page 16. In one line *die* reappears after a long word beginning with e. Lower down, *nun* separates the two readings of *der*. Ignore the writing extending into the right margin.
* Page 19. The main line with the raised double referral mark between *kain* and *gnäd* continues to the right as far as *er*. Read across the mark without importing the marginal word. The much shorter earlier *er* carries the stroke. The next line begins with another cancellation. The tall initial long s can be compared with the one immediately after *hab*.
* Page 12 is an important near miss. The group *vnd ewig ist* is cancelled together and the next *ist* follows directly. No intervening word. On page 13 the cancelled *est* differs from *erst* even before considering the gap. Neither is a restart under this rule.

## Why these pages and readings

Use the [Berlin project edition by Nicole Eichenberger](https://doi.org/10.5281/zenodo.17978574), Staatsbibliothek zu Berlin, Ms. germ. oct. 842. All digitized images 163 through 184 (79r–89v) constitute the section of this codex that the catalogue assigns to Johannes Jäck's cursive hand. The task does not select individual pages for particular errors. Image numbers in the study are one-based. The JPEG and matching PAGE filenames start at zero.

The project describes machine-assisted transcriptions followed by intellectual quality control. The reference is the resulting edition, with U+0336 indicating cancellations, not a claim of perfect visibility of every obliterated letter. The complete 845 PAGE text records include 27 with a strike. They are segments, not necessarily physical lines. The facsimiles resolve this distinction.

There are two main-text continuations relevant to inspection of a struck line. On page 16, join records 24 and 26. The cancelled *clayb v* there does not match a later separate word. Record 25 lies in the right margin by record 23. On page 19 join 10 and 12, ignoring the marginal insertion in record 11. Ignoring this split would lose the *er* return. This join uses the printed geometry and identical referral signs. The spelling and strike status of every fragment come from the edition. The input explicitly counts words as laid out on the main line.

## Checks

`solution/readings.json` is the worked transcription ledger of all 27 marked segments with the two main-line continuations and their image boxes. The executable solution applies the rule to this palaeographic reading. It does not perform automatic handwriting recognition. `authoring/source_index.json` includes the number of candidate text segments per page. A simple word repetition search ignoring cancellation finds 248 segments with a repeated token of two or more letters and another such token between them. Removing the cancellation test loses the intended distinction.

The alternate verifier reads the original image and PAGE files through another XML parser. It associates nearby right-hand continuations by baseline position, checks the published readings and applies an independent word match, without the two-entry join list. The geometry diagnostic also tests admitting small nearby margin fragments. The dark-run controls are even given the marked rectangles. They only detect horizontal ink and cannot tell whether it cancels a word repeated later on that line. Full results are in `authoring/evidence.txt`.

## Reproduction

Unpack Ms_germ_oct_842.zip in SOURCE. Use Python with Pillow, NumPy and SciPy. The source checks need the original scan and matching PAGE XML files. The solution and verifier operate offline.

    python authoring/build.py SOURCE new_build
    python authoring/confirm.py SOURCE
    python authoring/geometry.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
