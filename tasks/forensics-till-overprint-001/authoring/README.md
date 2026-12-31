# Separating two receipts

## Read D02 from both ends

The [D02 comparison](layers/D02.png) shows the upright prices, digital overlay, inverted prices and second receipt in reading order. The upside-down 47,619.00 on the bottom line stands alone. The same amount appears again at the top, this time overlapping 78,000. The upright column starts with 78,000, 30,000 and 297,490. The reverse column starts with 47,619, 30,303 and 34,632.

The [18 comparison sheets](layers) separate the source layers for inspection. On D01, D04 and D07 the subtotals allow three, four and three different splits of the pooled prices respectively. Even a unique split leaves the line order open.

## Building the overlays from photographed prices

The [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) test and validation data give printed price fields, text and quadrilaterals. Keep receipts with at least three one-token menu prices, a single numeric subtotal and an exact subtotal check. Require the sequence to occur once. All 36 qualifying receipts enter the task. [Source records](source.json) link split, row, image digest and every field. The [oracle](../solution/compute.py) rebuilds the original top-to-bottom columns from those records.

Centre each photographed field in a slot with a 68 px pitch. Reverse one column, rotate it clockwise by 3.2° and translate by (+10, −8) px. For upright and inverted fields a and b, [replay.py](replay.py) computes `round(251 exp(−1.55a − 1.29b))` at each pixel. From the task root run `python authoring/replay.py PARQUET_DIR` with the two pinned files to check all source annotations and composite pixels. Dependencies are PyArrow, NumPy and OpenCV.

## What does the second layer cost?

The journal admits 3 splits on D01, 4 on D04 and 3 on D07. The other 15 strips each have one feasible pair of price multisets. A split fixes which amounts belong to each bill, leaving their row order to be read.

| Journal splits | Strips | Journal only | Whole-page OCR | Row OCR | Same rows, layers separated |
| --- | ---: | ---: | ---: | ---: | ---: |
| Multiple | 3 | 3/41 | 7/41 | 10/41 | 38/41 |
| Unique | 15 | 26/137 | 47/137 | 56/137 | 119/137 |
| All rows | 18 | 29/178 | 54/178 | 66/178 | 157/178 |
| Complete receipts | | 1/36 | 4/36 | 6/36 | 29/36 |

[Per-direction counts and preprocessing variants](row_results.json) include the original [whole-page readings](ocr.json). The table uses grayscale for the whole-page control. Row OCR scores 25/88 upright and 41/90 reverse. The isolated-layer control scores 71/88 and 86/90. All 91 recovered rows have an entry on both sides of the strip. The six rows opposite a blank slot score 5/6 in both conditions.

### Read in both directions

1. Use the upright image for U. For R, undo the exact second printing pass (3.2° clockwise about the image center and a shift of +10, −8 px), then rotate by 180°. Giving the control the printing transform removes the need to estimate it.
2. [Crop each line](row_crops.py) in its own reading direction at row 39 + 68i, starting with i = 0. Enlarge the 236 × 48 px slot 3×. Run Windows OCR on grayscale, Otsu and fixed-threshold (160) versions. Keep digits in horizontal order.
3. [Score the readings](row_control.py) against each journal amount by edit distance, allowing a printed trailing .00. Sum the three costs before any assignment. Enumerate the length- and subtotal-compatible splits and find a minimum-cost assignment within each column. Keep the split with the lowest joint cost. Repeated prices occupy separate slots.
4. Repeat with the first and third panels of the [comparison sheets](layers) as inputs, one printing pass at a time. The geometry, OCR and journal constraints stay fixed. Only this control sees separated layers. The answer key is opened after the predictions have been made.

### Replay

Run `python authoring/row_control.py` from the task root. It reads the stored [overlay](rows_combined.json) and [separated](rows_separated.json) digits and checks all counts against [row_results.json](row_results.json). The regular task uses only the overlays and journal.

To repeat recognition, run the following in Windows PowerShell 5.1 from the task root. The stored run used the Windows `zh-Hans-CN` recognizer, OpenCV 4.13.0, NumPy 2.4.6 and SciPy 1.17.1.

```powershell
$run = Join-Path $PWD 'row-replay'
python authoring/row_crops.py "$run/combined"
python authoring/row_crops.py "$run/separated" --separated
./authoring/read_rows.ps1 -Folder "$run/combined" -Result "$run/rows_combined.json"
./authoring/read_rows.ps1 -Folder "$run/separated" -Result "$run/rows_separated.json"
python authoring/row_control.py --readings $run
```

### D04 gives four ways to balance the books

Read the upright column from top to bottom on the [D04 sheet](layers/D04.png). The combined row OCR control puts two amounts from the other receipt into this column. Both candidate columns have five entries and add up to 250,909 rupiah.

| Upright D04 | Row 1 | Row 2 | Row 3 | Row 4 | Row 5 |
|---|---:|---:|---:|---:|---:|
| Photograph | 29,091 | 42,727 | 19,091 | 60,909 | 99,091 |
| Row OCR and assignment | 19,091 | 25,000 | 42,727 | 65,000 | 99,091 |

The reverse subtotal is 238,000 in both assignments. Inspect the alternative order from the task root with

```python
from authoring.row_control import run

report, predictions = run()
print(report["splits"]["D04"], predictions["combined_sum"]["D04U"])
```

## Blind runs and controls

GPT-6.3 Astra [High](high.json) and [xhigh](visual.json) each recovered **36/36 receipts** (`reward = 1`). Each received the [instructions](../instruction.md) and released assets in a fresh context with local tools and a no-network instruction. High flagged several faint digits on D13R. The xhigh run separated the slots and used the strokes extending beyond the opposite layer. Both recovered all 178 line positions.

| Control | Correct receipts | Reward |
|---|---:|---:|
| [Prompt only](text.json) · Guessing amounts and row counts | 0/36 | 0 |
| [Metadata only](sidecar.json) · Choosing the first subtotal-compatible split of each journal | 1/36 | 0 |

From the task root, `python authoring/regrade.py` checks the [input hashes](manifest.json) and replays the four [saved answers](runs.json) through the verifier.
