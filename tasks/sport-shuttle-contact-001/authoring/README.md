# Building and checking the contact sheets

Download `scone-dataset-v1.0.zip` from [Nowisz & Kopania, version 1.0.0](https://doi.org/10.5281/zenodo.21984503).
From this task directory, with Python 3.11+, Pillow, NumPy 2.2.6 and
opencv-python-headless 4.12.0.88:

```sh
python authoring/rebuild.py /path/to/scone-dataset-v1.0.zip /tmp/shuttle-rebuilt
diff tests/gt.json /tmp/shuttle-rebuilt/tests/gt.json
python authoring/check.py
```

The builder checks the archive SHA-256. It transposes each full source
patch as described in section 4 of the source README. Each sheet uses a
different flight, with neither frame interpolation nor lossy compression.
Compare decoded pixels if PNG implementations differ. The builder takes
event indices exclusively from `info.xml` (`ground_touch`), not the
tracking coordinates, solver predictions or the secondary TSV index.

The camera tracks the shuttle through a crop. The background therefore
often moves in the opposite direction to the shuttle. `solution/solve.py`
matches peripheral patches, detects reversals and filters out weak motion
and rebounds with implausible speed gain. This last check matters because
a racket can also reverse the direction. The solver uses the same rule on
all sheets, with no per-flight parameters or access to annotation files.

This is a curated task, **not** an estimate of generalization on SCONE.
The test split was inspected during development. Windows were selected
for visual legibility, absence of visible faces, different contact counts
and agreement of the pixel-only reference method with the annotations.
The method can fail on other flights, especially with weak texture or
rapid perspective changes. Do not use these examples for training and
then report results as held-out SCONE test performance.

Section 7 of the dataset README reports 80.6% exact and 99.5% within-one-frame
inter-annotator agreement on 372 clips used for timing comparison. We
therefore allow one frame in either direction but require all event counts,
including the negative flight, to be correct. Local checks obtain 21/22
exact events and 22/22 within tolerance; `report.json` additionally records
per-sheet exactness and timing errors. The smoke tests include a missing
answer, swapped order, spurious and omitted contacts, JSON type errors,
duplicate keys and offsets of one and two frames in both directions.
