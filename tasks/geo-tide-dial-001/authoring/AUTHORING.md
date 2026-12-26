# Circular tide records

## Provenance

The measurements come from [NOAA NOS CO-OPS](https://api.tidesandcurrents.noaa.gov/api/prod/) monthly water-level responses for June 2019. Times are GMT. Each height is relative to that station's own mean sea level. The cross-station difference is a rule in a simulated museum exhibit. It has no navigational interpretation. See [NOTICE](../NOTICE) for attribution and licensing.

`source.json` records station IDs, query URLs, original response hashes, chart start times, offsets, thresholds and image hashes. `levels_mm.json` freezes the 1,152 selected observations as signed integer millimetres, grouped by sheet, channel A to D and increasing sample index. The source extractor takes every fifth six-minute observation and checks each station, timestamp, verification status and quality flag.

The source-side computation uses integer millimetres. The independent pixel solution uses the printed thresholds and scale endpoints transcribed into `solution/solve.py`. It determines centres, point positions, sequence, direction and radial distances from the images. The task container contains only the four PNGs.

## Offline verification

Run from the task root with assertions enabled. The recorded environment used Python 3.12.14, NumPy 2.3.5 and Pillow 13.0.0. The pixel solution also runs in the pinned task image. The exact render additionally depends on the font rasterizer and PNG compression build.

```sh
set -eu
tmp=$(mktemp -d)
python3 -B solution/solve.py environment/assets instruction.md > "$tmp/pixels.json"
cmp tests/gt.json "$tmp/pixels.json"
python3 -B authoring/verify.py > "$tmp/verification.json"
cmp authoring/verification.json "$tmp/verification.json"
python3 -B authoring/build.py "$tmp"
cmp tests/gt.json "$tmp/answer.json"
for i in 1 2 3 4; do
  cmp "environment/assets/T$i.png" "$tmp/T$i.png"
done
```

The verifier checks the archived pixel hashes, per-sample measurement error and angular and radial clearance. Across all readings the maximum measured error is under 0.185 cm. The smallest margin on the source side is 23 mm. Seven shortcuts fail on each sheet, including a shared direction, fixed centre, common calibration and matching by angle. The independent pixel and source computations give identical intervals and boundary codes.

## Optional source check

To compare with the six original monthly downloads, run the following in the same shell, outside the task environment. A revised archive or even a formatting change can trigger a digest mismatch. The offline verification above always uses the submitted snapshot.

```sh
mkdir "$tmp/raw"
python3 - "$tmp/raw" <<'PY'
import json, pathlib, sys, urllib.request
root = pathlib.Path(sys.argv[1])
meta = json.loads(pathlib.Path("authoring/source.json").read_bytes())
for station, record in meta["stations"].items():
    with urllib.request.urlopen(record["url"], timeout=60) as response:
        (root / (station + "-201906.json")).write_bytes(response.read())
PY
python3 -B authoring/verify.py --raw "$tmp/raw" > "$tmp/archive-check.json"
cmp authoring/verification.json "$tmp/archive-check.json"
```

## Scoring checks

Run `python3 -B authoring/regression.py` on Linux or macOS to test the grader on permuted object members, duplicate keys, malformed submissions, file boundaries and single-field mutations. The grader runs offline.
