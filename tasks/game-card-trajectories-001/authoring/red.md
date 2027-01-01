# Chronology and card controls

**A registration algorithm recovers all eight signed orders.** Even the
greedy translation baseline recovers seven. The remaining challenge is
to read the displays and maintain card identities through the reconstructed
motion. These tests do not measure the difficulty of that second step.

## Reproduce

Use a writable scratch directory and set `TASK` to the absolute task root.
The tested author environment used Python 3.11, PyAV 14.2.0, NumPy 2.2.6,
SciPy 1.15.3 and opencv-python-headless 5.1.0.95. These are optional
author-side experiments. They run on CPU without a model or network.

```sh
python "$TASK/authoring/red.py" predict "$TASK/environment/assets"
python "$TASK/authoring/red.py" score "$TASK/tests/gt.json"
```

The first command reads only the eight exported videos and writes
`red-predictions.json` with their SHA-256 values and all candidate answers.
The second command compares these fixed predictions with the verifier
labels and writes `red-results.json`. No source video, landmark, reveal,
randomization seed or answer file is needed for prediction.

## Observed results

A signed slot requires both the correct block number and direction at
that position. A seam is a directed pair of consecutive signed blocks,
including the two joins to the fixed footage in each take. The card
column reports individual correct card positions. None of the controls
got all four card positions right in any take. All received reward zero.

| Method | Signed slots / 152 | Seams / 160 | Exact orders / 8 | Cards / 32 |
|---|---:|---:|---:|---:|
| Stored order | 4 | 2 | 0 | 0 |
| File size rotation | 2 | 1 | 0 | 0 |
| Packet sum sort | 0 | 5 | 0 | 2 |
| Packet length path | 4 | 3 | 0 | 0 |
| Raw MAE, greedy | 29 | 39 | 0 | 0 |
| Raw MAE, optimal | 46 | 56 | 0 | 0 |
| Raw extrapolation, optimal | 46 | 54 | 0 | 0 |
| Translation correlation, greedy | 145 | 155 | 7 | 0 |
| Translation correlation, optimal | 147 | 157 | 7 | 0 |
| Subpixel MAE, greedy | 145 | 157 | 7 | 0 |
| Subpixel MAE, optimal | 152 | 160 | 8 | 0 |
| Subpixel extrapolation, greedy | 145 | 157 | 7 | 0 |
| Subpixel extrapolation, optimal | 152 | 160 | 8 | 0 |

## Methods and limitations

Each silent 896 by 504 video has 570 displayed frames. The packet controls
use sizes sorted by presentation timestamp. File size rotates the stored
order modulo the block count. Packet sums sort the blocks by compressed
size. The packet path minimizes differences between log packet sizes at
successive seams.

Visual controls average each 4 by 4 grayscale cell. Greedy paths start at
the prefix and extend to the closest unused block endpoint. Optimal paths
minimize total seam cost with both outer ends fixed. The integer program
pairs exposed endpoints, excluding connections within a block. It cuts
off detached cycles until one path remains. Optimality refers to the stated
cost function.

Raw costs use mean absolute error (MAE). The registration controls match a
188 by 104 central patch across displacements of up to 18 by 11 pixels on
the 224 by 126 grid. Correlation costs average the two directed normalized
correlation losses. Only take B failed this approach. A follow-up test on
the same eight clips fitted quadratic peaks along both axes and evaluated
MAE after bilinear translation. Extrapolation projects each endpoint half
a frame outward by its last intensity difference. The same parameters
are used for all takes.

The card controls guess four aces, draw without replacement using file or
packet statistics, or use first-frame grayscale mean and standard deviation.
They deliberately skip face reading and motion tracking. Consequently their
zero rewards cannot establish a frontier model failure rate. The subpixel
test was added after inspecting the earlier aggregate results. Its success
demonstrates a reproducible chronology solution on this instance.
