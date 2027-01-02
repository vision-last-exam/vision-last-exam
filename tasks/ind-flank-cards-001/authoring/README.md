# One tray, one wear band

The earlier nine trays kept near neighbours apart. Of the 210 pairs in the present tray, 101 would have been separated by that rule. Joining two cards whenever their widths differ by less than 0.20 mm **and** their areas by less than 0.17 mm² connects all 21 cards. Each card now competes for the same photographs.

## Where to look

Compare the corner at the upper right with the marked examples. Follow the working edge up to the start of the rounded nose, trace the exposed flank below it and use the image scale to convert distances and enclosed area. A specular streak can continue onto the nose.

![The six photographs affected by at least one visual error, with the operator's strokes on the right](overlap.png)

The labels above are measurements from the archived strokes. In each pair the view on the left is the unmarked task crop at native scale.

* **X04 and X05.** Their perpendicular spans are effectively equal after scale correction. The left boundary on X04 steps inward and then runs almost vertically. On X05 it tapers to a point. The enclosed areas measure 0.206 and 0.180 mm². The bright strip to the right of the trace on X05 is outside the measured land.
* **X13 and X15.** The area readings are identical on the cards. The downward extent is different by about 17 pixels at the same magnification. A wide bright patch extends to the right of the measurement line on X13.
* **X14 and X21.** Follow the notch at mid-height on X14. X21 has a broader continuous upper region. Integrating the marked regions gives 0.502 and 0.585 mm². The C readout of 6.43 mm on X21 is unusually long for the visible outline. The width and area alone distinguish this pair.

## Measurement records

[Nika Brili’s microscope archive](https://doi.org/10.5281/zenodo.19239342) has 82 inserts with a complete image triplet. This tray includes every complete triplet with reported VBmax in [0.80, 1.20) mm, between two and three 0.4 mm nose radii. The eight calibration inserts are unchanged. The photographs and cards were shuffled independently before testing.

The table supplies width and area. The C field comes from the [original microscope readouts](perimeters.png), in the third source image listed for each insert in [source.json](source.json). The recorded readings describe an operator trace, including any irregularities along the boundary. The raw photographs shown to the agent have no query marks or readings.

The grading key joins records by original insert ID. The oracle resolves the shuffled card IDs from those measurements. For a separate precision check, [ruler.py](ruler.py) measures the span between the caliper bars and the area inside the polygon from the [held-back strokes](strokes). It reads neither the printed measurements on the images nor the perimeter column. It minimizes squared discrepancy in hundredths of mm and mm², multiplying the area residual by a weight before squaring. For weights 0.25, 0.5, 1, 2 and 4 the assignment is unique and [matches 21/21](ruler.json). At equal weight, the optimum costs 14.009 and the next assignment costs 16.964. The audit finds that alternative by forbidding each chosen edge in turn. This tests the resolution of the marks. The visual task is to recover the boundaries from the bare metal.

## Blind trials

Both fresh GPT-6.3 Astra sessions received the identical 37 images, instructions and measurement table. Local Python was enabled. Windows MXC denied outbound connections, search was disabled and the first command in each session returned `ISOLATION 1 10013`. [Run records](runs.json) include the exact settings and hashes.

| Input | Correct | Reward | Assignment errors |
| --- | ---: | ---: | --- |
| [High](high.json) | 19/21 | 0 | X04 ↔ X05 |
| [xhigh](xhigh.json) | 15/21 | 0 | X04 → X05 → X13 → X15 → X04 and X14 ↔ X21 |
| [High, metadata only](metadata.json) | 1/21 | 0 | Scales and full table, no photographs |
| [High, prompt only](prompt.json) | Invalid keys | 0 | Guessed the specimen prefix |

An arrow points to the true owner of the card the model chose. High made a single swap. The xhigh four-cycle crosses four old trays and includes an exchange between two inserts with equal area and different widths. In the [previous version](https://github.com/vision-last-exam/vision-last-exam/pull/512#pullrequestreview-6585701636), Astra High and xhigh both scored 74/74, and Opus and Fable each scored 72/74. Together they solved 34/36 trays exactly.

## Controls and replay

The [213 image controls](diagnostic.json) all use the new tray. The best height-plus-area threshold gets 4/21, the best three-measurement component estimate gets 5/21 and the strongest ridge model using the eight calibration photographs gets 6/21. Numeric ID order gets 0/21. The best of 13 valid order, scale and file-size rules gets 3/21.

Run the following from the task directory with Python, NumPy, SciPy and OpenCV.

```sh
python authoring/regrade.py
python authoring/controls.py
python authoring/ruler.py
python authoring/inspect_wear.py OUTPUT_DIR
python authoring/comparison.py OUTPUT_FILE.png
```

With the original `images.zip` and `Measurements and classification.csv` in one folder, run `python authoring/replay.py SOURCE_DIR`. It checks the cohort against all 82 triplets, the source hashes, both table columns, the perimeter readout crops and the released pixels and strokes.
