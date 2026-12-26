D. Mair et al., [ImageGrains 2.0 dataset](https://zenodo.org/records/17866827), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See Mair et al. (2026), [ImageGrains 2.0, Earth Surface Dynamics 14, 527–551](https://doi.org/10.5194/esurf-14-527-2026). Adapted by selecting particle masks, centering, rescaling, smoothing, optionally reflecting and rotating them, and losslessly encoding the decoded photographs.

Extract APF_2 from IG2_data.zip under SOURCE/field/pebble/. Use Python 3.11, NumPy, OpenCV and Pillow. Run python generate.py EMPTY_DIRECTORY SOURCE. We used range reads with verification against ZIP member sizes and CRCs.

## Reproduction

Run the commands below from the task root. The grader and the reference answer need no external data. See [verification.md](verification.md) for the original results and limitations.

```sh
python3 -B authoring/replay.py
```

For the source check, set SOURCE to the extracted directory containing field/pebble/APF_2. This check uses the five JPEG and TIFF pairs listed in [the derivation](../solution/derivation.md). The audit uses NumPy, OpenCV and Pillow, independently of generate.py. Its columns are the cast number, photograph, source instance ID, fitted clockwise angle, normalized error of the closest match and normalized error of the next distinct instance.

```sh
python3 -B authoring/audit_source.py "$SOURCE"
```

To reproduce the authoring files in a new, empty directory, use the command below. Supply both arguments. The authoring step produces raw assets and reference data. Packaging adds the final JSON submission paragraph, the container, and the common evaluation wrapper. Compare decoded image pixels to avoid dependence on PNG compression settings.

```sh
out=$(mktemp -d)
python3 -B authoring/generate.py "$out" "$SOURCE"
```
