# Recovering the column breaks

## Solvability

Each printed cue is one continuous vertical strip. Its ten
numbered ticks give a common indexing convention when several letters
share a brush stroke. The manuscript retains the top and bottom of
every full-size column. Match the beginning of a printed quotation
to the bottom of one manuscript column. Check that the rest begins
at the top of the next column on its left. Verify the first and last
characters of the quotation as well as the join. Historical
kana variants can look quite different in isolation. The ten
consecutive characters, their order and both visible column ends
provide the evidence for a match.

The task requires searching across two different witnesses, 80
manuscript columns and 1,302 manuscript character positions.
Transcribing the excerpts alone leaves all 24 physical locations
and break counts unresolved. A modern edition cannot establish
this particular manuscript's column breaks.

## Excluding alternatives

Both sets of readings come from the published Kuzushiji Dataset.
The entries use standard kana readings for alternative letterforms.
The comparison drops combining voicing and semi-voicing marks after
Unicode decomposition. Every target already matches its cue before
this step. No target contains an iteration sign. The oracle keeps
kanji distinct from their phonetic readings.

For each cue there are 8 pages × 9 possible starting columns × 5
legal splits, or 360 candidate windows. All 24 have a single exact
match. The audit distinguishes three checks.

- Across all 359 incorrect windows, at least 6 out of 10 **fixed
  positions** differ after normalization (Hamming distance). The
  bound still holds if each iteration sign can match any single symbol.
- The 355 windows using a different page or starting column also
  require at least 6 insertions, deletions or substitutions
  (unit-cost Levenshtein distance).
- Shifting the split by one on the **same** column boundary overlaps
  nine consecutive characters. Its edit distance is just 2. The
  end of the first column, start of the second and numbered outer
  characters resolve that shift. Do not infer a six-edit margin here.

For Q19, the last four characters of column 8 on page 1 read
`のみこは`. Column 9 starts with `右大臣の女御`. Starting one character
earlier would include `一` before the first cue character and lose the
final `御`. Starting one character later would lose the first `の`
and take a further `の` at the other end. The large `右大臣` at the top
of the second column is a useful visual anchor.

## Source and preparation

See [CODH's dataset](https://doi.org/10.20676/00000340) and the
license and attribution in `NOTICE`. The task uses the 2019-11
v2 archives for [the printed copy](https://codh.rois.ac.jp/char-shape/book/200003803/)
and [the manuscript](https://codh.rois.ac.jp/char-shape/book/200010454/).
All adaptations of these images and annotations are CC BY-SA 4.0.

- Each original coordinate CSV is read in its main text block B0001.
  Column boundaries are large vertical resets of more than 500 native
  pixels. All eight manuscript pages have ten columns, descending
  horizontally from right to left. Each quote stays within a single
  printed column.
- The 24 cues are a curated subset with ten matching characters in
  the two copies and at least three on each side of the break. Cue
  IDs do not encode manuscript order. Side glosses are not indexed.
  The numbered ticks align with the vertical centers of the published
  character boxes. The original text pixels inside each continuous
  rectangle are preserved apart from resampling.
- `anchors.json` records source image IDs, one-based printed column
  and first-character indices, crop and paste frames, scaled character
  boxes and the SHA-256 digests of all 11 inputs. Source frames are
  [left, top, right, bottom) and destination rectangles are [x,y,w,h].
  The manuscript crop is [64, 200, 1728, 2200) at 62.5% linear scale.
- Source archive SHA-256 values are
  `8bff12c5e246cffb837b769fafe3e1ee30062d946c6ad8b5ccfc0a4a20daa9f0`
  for 200003803 and
  `1da58f73cf14e50a9be8efcf3c2cb10608ece1326944b478dc928091ac97ea2e`
  for 200010454.

## Reverse check

Run `python -B authoring/audit.py --output /tmp/genji-check` with
Pillow and NumPy from the task root. Each generated sheet puts
printed characters on top and manuscript characters below, in
reading order. A vertical line marks the column break. Inspect
connected strokes against the continuous originals. All 1,542
source boxes have visible ink variation on the shipped images.
Minimum 90th-to-2nd percentile grayscale differences are 139 in
the printed strips and 80.68 in the manuscript. Contrast checks
guard against blank crops. The actual readings are supported by
the full image sequences and the independently published annotations.

To verify the readings, all coordinates and image content against the
archives, add `--source DIR` pointing to a directory with the unmodified
[printed archive](https://codh.rois.ac.jp/char-shape/dataset/v2/200003803.zip)
and [manuscript archive](https://codh.rois.ac.jp/char-shape/dataset/v2/200010454.zip).
The script reconstructs every scored window and checks `tests/gt.json`.

The reference solution is transcription-assisted. It enumerates the
windows using source readings in `solution/readings.json`. It does
not perform automatic handwriting recognition. Only the 11 images
are copied into the workspace.

## Frontier evaluation

GPT-6.3 Astra High received the complete instruction and all supplied images, with no web search (`web_search = 0`) and no access to the reference. A direct JSON answer matched 21/24 fields and scored 0. A separate request generated one Python program. It ran unchanged offline without model feedback, matched 16/24 fields and scored 0. The records in `authoring/model_eval.json` and `authoring/program_eval.json` include input digests and predictions.

The direct answer located 21 of the 24 page and column pairs. The one-shot program located 16. Including the exact character at the break left 21 and 16 complete matches respectively. All eight errors in the program were on the wrong manuscript leaf. For Q03 it returned [7, 5, 6], which reads あはせつゝなけくさる. The matching boundary on leaf 3 after column 7 reads みつになり followed by 給とし御は.

These trials are a screening result from selected candidates. They do not measure repeated or interactive agent performance. Human solve time has not been measured.
