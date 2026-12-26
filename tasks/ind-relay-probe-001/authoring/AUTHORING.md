# Relay bench

The four boards, contacts, switch motions and measurements are original simulations. `build.py` uses seeds 38507, 84312, 180 and 61697. Layout seeds run from 744 to 747. The silent video contains no recorded equipment footage.

Run from `ind-relay-probe-001/` with assertions enabled. Replay uses Python 3.12.14, NumPy 2.3.5 and an H.264 decoder. The solver tries ffmpeg, then macOS Swift with AVFoundation, then OpenCV. If available, ffprobe also checks stream count, format, duration and tags.

```sh
set -e
tmp=$(mktemp -d)
python3 -B solution/solve.py environment/assets instruction.md > "$tmp/pixels.json"
cmp tests/gt.json "$tmp/pixels.json"
python3 -B authoring/check.py
```

To regenerate in the same scratch directory, use macOS with Pillow 13.0.0, Swift 6.2.3 command line tools, AVFoundation and the installed font `/System/Library/Fonts/Supplemental/Arial Bold.ttf`.

```sh
python3 -B authoring/build.py "$tmp"
cmp authoring/boards.json "$tmp/boards.json"
cmp tests/gt.json "$tmp/answer.json"
python3 -B authoring/render.py "$tmp"
python3 -B authoring/check.py --rebuilt "$tmp"
```

The checker compares wiring, commands and readings at offsets −3, 0 and +3 frames. It enumerates all 364 fault pairs per panel and replays adaptive and fixed plans. The ablations drop one reading, treat normally closed contacts as normally open, remove vertical branches, change hold semantics and reset the second step. Each changes the candidate count or merges outcomes. `proof.json` pins the packaged video SHA-256. AVFoundation may change encoded bytes on rebuild, so `--rebuilt` compares every proof field except that hash.

## Scoring checks

Run `python3 -B authoring/regression.py` on Linux or macOS to test the grader on permuted object members, duplicate keys, malformed submissions, file boundaries and single-field mutations. The grader runs offline. See [NOTICE](../NOTICE) for media credit and licensing.
