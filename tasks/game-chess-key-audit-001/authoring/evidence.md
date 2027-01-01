# Historical chess keys and their continuations

## Solvability reason

The Roman numeral above each board identifies an Arabic-numbered solution row, and the complete grid shows piece type, colour and location with White at the bottom. Decode the first White move using the file table, then filter noncapturing legal moves from the transcribed position by moving piece and destination. Exactly one legal move fits the printed key in each of the twenty diagrams, including two diagrams where multiple opening moves can force mate. Enumerating all legal continuations under the fixed horizon gives discrete counts, so no numerical tolerance is warranted.

## Source and visual task

The [1886 Library of Congress copy](https://commons.wikimedia.org/wiki/File:Chess_problems_(IA_chessproblems00carp).pdf) of George E. Carpenter's *Chess Problems*, Part II, provides both the diagrams and their printed solution keys. Wikimedia Commons identifies the US publication as public domain. NOTICE gives the attribution. The five plates each arrange four excerpts from separate pages. The three solution excerpts preserve the corresponding numbered entries along with unselected entries for context. The running headers, library barcode and excess margin were omitted. There are no faces, audio tracks, text layers or machine-readable positions in the input images.

The task belongs to D08 Games & Magic, II. Hyper-Capacity. The player must bind two kinds of historical notation across pages and follow the state transitions that each reconstructed board permits. Recognizing the letters in the solution column alone leaves the position, key origin and entire reply tree unresolved. The original edition gives selected continuations and omits many others. The requested totals were calculated for this task. The frozen game challenges predominantly cover object tracking in video, such as shuffles and sliding puzzles. This task involves recovering and validating variation trees in a printed document.

## Source-to-answer audit

The board for problem n is on one-based PDF page n + 4. Plates are read across the top and then across the bottom. The table provides the correspondence for inspection.

| Plate | Upper left | Upper right | Lower left | Lower right |
| --- | --- | --- | --- | --- |
| 1 | LXVII · 67 | XL · 40 | LI · 51 | XXXIX · 39 |
| 2 | XLIII · 43 | LXXII · 72 | XXXVII · 37 | L · 50 |
| 3 | LXX · 70 | XLVIII · 48 | XLII · 42 | LXIX · 69 |
| 4 | XXXVIII · 38 | LXVI · 66 | XLV · 45 | LXVIII · 68 |
| 5 | XLIV · 44 | XXXV · 35 | LXXI · 71 | XLIX · 49 |

The top-to-bottom image ranks are 8 down to 1. Cross-hatching denotes dark squares independently of the colour of a piece. Black pieces use solid ink or dark internal bars. White pieces have an open or pale interior. For example, the queen on a4 in XLII is White. The queen on g8 has the filled bars of a black queen. A white bishop has a tall mitre with a cross, distinct from the shorter pawn. Plate 4, upper right, contains both colours of rooks on the h-file and gives a direct comparison.

`solution/positions.json` records the transcribed piece placement in FEN order and first move as printed, with spaces removed. Each digit is a run of blank squares and uppercase letters are White. The Python oracle starts from that transcription, checks legal status, resolves the first move and enumerates the trees. It has no access to the reference totals and performs no optical recognition. The following checks distinguish the source transcription from the rule-based calculation.

- `inspect_plates.py` projects all 1,280 squares onto the final plate pixels. After a 1.4-pixel Gaussian blur to suppress the diagonal screen, grayscale standard deviation in each central 40 × 40 patch was at most 12.802 for the 1,017 blanks and at least 14.323 for the 263 occupied squares. The threshold of 13.5 lies within this observed gap. This is a consistency check calibrated on these pages.
- For every occupied square, the script compares the central pattern to pieces from **other diagrams only**. It normalizes brightness and searches translations up to eight pixels in each axis to account for typesetting and scan shifts. Each of 263 best matches has the same colour and type as the transcription. The smallest margin occurs on h5 in LXVI. The best black rook correlation is 0.9711 against 0.9210 for the best different label. This check uses peer labels. It could miss a systematic relabeling across all diagrams, so the independent move validation below is also important.
- The printed solutions occupy PDF pages 86–88. Each first move selects exactly one legal noncapture, including the abbreviated destination files. The remaining analysis columns have no bearing on which Black replies contribute. After the printed move every legal Black reply admits at least one White second move satisfying the specified mate test.
- The independent chessops traversal in `verify.mjs` tested **all 867 legal initial moves** for forced mate in at most three White moves. It reproduced the entire set of 140 scored fields and found 18 positions with a unique winning first move. The remaining two positions have multiple winning moves but only one matching the printed notation. Both engines use the same image transcription. The visual checks above address that shared input.

## Cases where the sheet or rules decide between alternatives

- In XXXV, the printed QB3 means queen to a bishop file on rank 3. The queen on f5 can move to f3 and cannot reach c3. After the black king captures on e5, White's c2c4 wins. Both e5e6 and e5d6 then permit f3d5 mate. Count that White continuation once, although it covers two defenses.
- In LXVI, d2d3 and b8b1 both force mate. Key sheet 3 specifies QQS1, which uniquely requires the queen to b1. In LXIX the bishop moves c5f2, c5b6 and c5a7 also win. SK4 requires the knight c3e4. These two positions rule out recovering the published keys merely by choosing an arbitrary forced mate.
- In LXX the final digit of RKR2 is lightly printed. Its interpretation is independently constrained by the stated mate guarantee. Of the 40 legal initial moves only h3h2 forces mate within the limit. The following QKB8 in LXXI is similarly corroborated by the unique f5f8 among 28 legal moves.
- Across the twenty keys, 244 Black replies generate 10,488 branches. Of these, 1,721 give check, including 122 immediate mates. Exactly 458 force mate within the limit, and 106 Black replies admit at least two such continuations. Five White second moves stalemate Black. Requiring a legal Black move before testing forced mate on the following turn prevents counting those five as wins.

## Reproduction and limitations

The PDF SHA-256 is `9830c8e48b7be9a866301b43b5ac167a94a9ae7137edeb0c2c4e5e979b5ef46a`. The render script checks the hash. From this task directory, with the source PDF saved locally, the following reproduces all eight PNGs using PyMuPDF 1.26.5. Pixel values can vary with other versions. The plate check needs Pillow, NumPy, SciPy and chess 1.11.2. The independent check needs Node.js and chessops 0.15.2 installed in an ancestor directory.

```sh
python3 -B authoring/render.py /path/to/chessproblems00carp.pdf /tmp/chess-plates
diff -rq environment/assets /tmp/chess-plates
python3 -B authoring/inspect_plates.py
node authoring/verify.mjs
```

All eight regenerated files matched. Static validation passed with zero warnings. Local execution of the oracle and verifier scored 1. All 164 missing, malformed or incorrect answers returned 0 normally, including a one-field error at each of 140 positions. A text-only baseline predicting a1a2 and six zeroes for every supplied identifier also scored 0. Uniformly guessing just the key of problem 35 among its 38 legal moves with every other field provided would succeed with probability 1/38. This is an illustrative guessing baseline. There has been no human timing study. A human chess reader can transcribe individual boards and a rules library can enumerate the tree once the transcription is correct.

## Frontier evaluation

GPT-6.3 Astra High received the complete instruction and all supplied images, with no web search (`web_search = 0`) and no access to the reference. A direct JSON answer matched 92/140 fields and scored 0. A separate request generated one Python program. It ran unchanged offline without model feedback, matched 134/140 fields and scored 0. The records in `authoring/model_eval.json` and `authoring/program_eval.json` include input digests and predictions.

The direct response solved 2 of 20 diagrams completely. It also counted 28 replies to the key in problem 42. The generated program solved 19 diagrams and misread the black queen on g8 in problem 42 as white. Replacing only that queen in the reference position reproduces all six erroneous counts, including 28 rather than 36 legal Black replies. The crown fills differ at g8 and a4. Using the patch comparison in authoring/inspect_plates.py, the g8 glyph correlates at 0.976 with the black queen at h3 in problem 43 and at most 0.864 with a white queen in another diagram. The program had access to the Python chess rules library.

These trials are a screening result from selected candidates. They do not measure repeated or interactive agent performance. Human solve time has not been measured.
