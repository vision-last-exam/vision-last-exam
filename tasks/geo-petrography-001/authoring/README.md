Jiashun Zhu and Jie Yang, [Registered Angular Mineral Segmentation Dataset](https://zenodo.org/records/21704195), v1.0.0, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), based on Nanjing University Rock Thin Section Image Dataset. Uses two validation fields, views 1, 2, 4 and 6. Original registered photos are renamed, with metadata removed if present. Labels were prepared using SAM and geologist review. The task adds sparse seed masks and an interior-only scoring grid.

Unzip the source under SOURCE/field/mineral/, with dataset_composition.csv and val/ directly inside. Run python generate.py EMPTY_DIRECTORY SOURCE with Python 3.11, NumPy, OpenCV and Pillow. Read palette PNGs by index.

## Reproduce the checks

From the task root, use Python 3.11 or 3.12 with NumPy, Pillow and SciPy. Run with assertions enabled. The example and replay use the task files alone. The last command needs the extracted source directory containing dataset_composition.csv and val/.

```sh
python3 -B authoring/replay.py
example=$(mktemp -d)
python3 -B authoring/illustrative_solution.py environment/assets > "$example/answer.json"
python3 -B tests/evaluate.py "$example/answer.json" "$example"
python3 -B authoring/audit_source.py "$SOURCE/field/mineral"
```

For generation, use a fresh output directory and install OpenCV in the authoring environment. The final package includes a common JSON submission paragraph and verifier wrapper. The solver image contains only the eight JPEGs and two seed PNGs from this task. The files here are for reviewers.

See [verification.md](verification.md) for the interpretation of the checks and [NOTICE](../NOTICE) for attribution.
