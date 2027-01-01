# What separates two cuts of the same apple?

A slicer photographed the remaining fruit through a transparent plate before each cut. A suction cup restrained rotation as the machine advanced roughly 4 mm toward the calyx. Two consecutive photographs therefore show different sections through the same seed chambers and surrounding tissue.

## A close call

In the first row below, the compact central mark in C02 shrinks in C03 and remains visible in C04. By C05 the centre is diffuse. The first dark radial slits appear at C06. Swapping Q06 and Q13 would put the diffuse region before the compact mark. With both photographs oriented correctly, that swap raises the four-link cost from 1.943512 to 2.030633.

![Three short sequences in recorded order with corrective rotations](comparisons.jpg)

The last row is the closest alternative for the reference method. The dark material in the lower arm of the core in F08 gives way to an open cavity in F09, then recedes at F10. Restoring the recorded order costs 1.818956. Exchanging the middle photographs costs 1.830441.

## Independent labels

The [acquisition record](https://zenodo.org/records/8167285) describes the machine, cutting direction and plate camera. The archive stores each fruit in its own directory with a numbered sequence. We used the first six numerical IDs with at least fourteen photographs, retaining ten central consecutive frames from each. This leaves at least two outer views at each end and avoids using the recognizable poles of the fruit. The IDs are 1, 2, 4, 5, 6 and 7.

For each source photograph, take the central 1320 by 1320 pixels, area-resize to 440 by 440 and retain a disc of radius 210 pixels. Keep positions 1, 4, 7 and 10 per fruit. The permutation and random quarter turns use NumPy's default generator with seed 508773. The applied counterclockwise turn count is the clockwise correction. [capture.json](capture.json) gives the archive path, SHA-256 digest, original slot and rotation. The numbered files and logged operations define the answer independently of the visual method.

## How the reconstruction works

Within the aperture, relative green-to-red intensity traces browning, while a locally detrended green channel preserves small seed and vascular marks. For each gap, test 36 × 35 ordered pairs and 16 joint rotations. The three transitions in a candidate gap must agree with the two fixed ends and with each other. A binary optimization chooses one path per gap and consumes every loose photograph once.

The optimum costs 25.455331. Requiring at least one ordered pair to change gives 25.466815, the F08/F09 exchange. Holding the routing fixed and changing a rotation costs at least 0.112085 more. These certify uniqueness for the stated objective. The source record establishes which sequence was actually photographed.

| Method | Correct position and turn |
| --- | ---: |
| PNG byte count and interpolated file size | 2/36 |
| Closest filed end with a one-to-one assignment | 13/36 |
| Both filed ends, weighted by depth | 30/36 |
| Full path constraints with grayscale or RGB correlation | 32/36 |
| Full paths with local structure alone | 22/36 |
| Full paths with relative colour alone | 34/36 |
| Both cues with joint paths at 80, 110 and 140 pixels | 36/36 at each width |

The [template audit](templates.json) varies image width, channel representation and the weight on the more distant anchor. Across 36 two-ended assignments the best gets 32/36. Fitting each two-slice gap separately gets at most 20/36 and uses at most 22 distinct loose photographs. Enforcing one-use across all gaps changes which pairs can be placed together.

Can each fruit be solved on its own? [Keeping the three gaps of each fruit together](coupling.json), with the same colour and tissue costs and no repeat within that fruit, places 10/36 correctly and uses only 14 distinct photographs across the six fruits. Q01 and Q07 are each claimed by all six. Three versions that centre the costs per photograph reach 10–15/36. These offsets cancel in the global fit because every loose photograph has exactly two neighbours. Enforcing one shared inventory gives 36/36.

The RGB method reverses C03/C05 and F08/F09. Colour alone reverses A08/A09. See [diagnostics.json](diagnostics.json) for every mismatch.

## Blind test and reproduction

GPT-6.3 Astra High placed 34 of 36 photographs and oriented all 36 correctly in a fresh tool-enabled run. Its [answer](visual.json) exchanges C03 and C05, for binary reward 0. The run used local Python with network use prohibited by instruction and no web search.

From the task root, run the following commands with Python, NumPy, SciPy and OpenCV. The first command needs the source archive. The remaining commands use only files in this task.

```sh
python authoring/replay.py /path/to/slice_photos_crop.zip
python authoring/controls.py
python authoring/templates.py
python authoring/coupling.py
python authoring/compare.py
```

## Trial records

[Run records](runs.json) include the tool-enabled visual answer, a prompt-only answer, the file metadata control and the image-only reference. [Input hashes](input_hashes.json) identify the exact images. Run `python authoring/regrade.py` from the task directory to verify the files and score the four answers.
