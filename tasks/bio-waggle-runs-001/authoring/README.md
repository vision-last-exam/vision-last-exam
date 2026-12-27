# Waggle runs — authoring and reproduction

This is a simultaneous-event reconstruction task, not a question about the message of a dance. A single motion maximum is not enough. Several bees rock at once; turns, walkers and other runs occur in the same excerpts. A solver must bind both boundaries and a directed line to each **same** run. Only `comb.mp4` goes into the workspace. The count, annotation IDs, key and audit below are private to task preparation.

## Source and frame contract

Sylvain Galopin, Guillaume Touya and Freddie-Jeanne Richard (2026), [Impact Of Honey Bee Waggle Dance Recording Framerate On Computer Vision Process](https://doi.org/10.5281/zenodo.21529070), Zenodo record [21529070](https://zenodo.org/records/21529070), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See `NOTICE` for changes.

- `Videos.zip` (1,085,947,754 bytes): first nonempty member `Videos/Record_2022-6-28_13-9-17_csi0.mp4`, DEFLATE 242,839,745 bytes → 249,050,235 bytes, CRC32 `00d8e5e7`, SHA-256 `22db8d97b6b26b8e4d7fecefb689317baac55e329660c45d689ee135be0b98e0`. `fetch.py` reads the final 65,536 bytes for the directory and only bytes 69–242839931 inclusive for the member, in bounded ranges. No code from the record is used.
- `Ground_truth.zip` (40,624 bytes, publisher MD5 `b4490f196768605173355e7a7d765fb6`): `Ground_truth/Full_annotations_2022-6-28_13-9-17.csv` is the native table. All 522 unique `id` values are **annotation** IDs, neither bee identities nor chronological ranks. ID 347, for example, starts at frame 354 before ID 1 at 10427. Both timestamp columns agree to the recorded microsecond with `2022-06-28 13:09:17+02:00 + frame/60`, consistent with the movie's UTC creation time. The 15/30 fps tables use `row_number`. Their coordinate and interval multisets exactly match the native table with both frame numbers floor-divided by 4/2. They are not independent votes.
- Use zero-based **sample order**, not container time seeking. The original has 36,007 AVC samples, no B frames, an IDR every 30 and irregular PTS (average 60.02776 fps). At native frame 33000, PTS × 60 is already 13.27 frames behind its index. `make.py` copies whole GOPs, one source sample per output frame, and replaces the time table by 100 ticks/frame at 6000 ticks/s. No interpolation, second encode, crop, overlays, titles, sound or camera date. Pixel origin is top left on the native 1280×720 image, y down. `audit.py --native` compared all 4,200 decoded BGR frames to a sequential native decode: all equal.

Intervals below are inclusive. Guard is the minimum distance in frames from the query to **any** native annotation boundary. `+` marks several records of one visible track.

|Clip|Output frames|Native frames|Native query|Guard|Native IDs in key order|
|---|---:|---:|---:|---:|---|
|A|0–599|31620–32219|31920|26|127, 246, 233, 133+391|
|B|600–1199|7710–8309|8010|37|357, 466|
|C|1200–1799|25980–26579|26280|23|3+59+506, 222|
|D|1800–2399|32700–33299|33000|22|375, 370, 350|
|E|2400–2999|6960–7559|7260|33|504, 121, 355|
|F|3000–3599|24990–25589|25290|20|185, 84, 29|
|G|3600–4199|2910–3509|3210|80|473, 289|

## Key and agreement

`make.py` checks that every native row spanning each query is included exactly once. There are 22 such rows and 60 other rows intersecting the clips. The two grouped sites each show just one oscillating patch, not neighboring dancers. Within either group the maximum pairwise differences are 9 frames at either boundary and 8.61 pixels or less at either point. We do not know who supplied each mark. This gives 19 distinct run events, **not** a claim of 19 different animals.

For each group average the six measurements (start/end frame, origin x/y, end x/y) before any rounding. Subtract the clip's first native index, take the spatial midpoint of the endpoints, and use `atan2(end_y-origin_y, end_x-origin_x)` in degrees modulo 360. Round to nearest integer, ties to even. The key uses no detected times, solver output or hand-entered pixel corrections. No two scored midpoints in a clip are closer than 61.18 pixels; the 18-pixel acceptance disks are disjoint.

**Why these precisions?** We screened out questionable intervals, partial targets, conflicting marks and extra sustained oscillators at the query. We checked the chosen shots in two ways, using the pinned runtime. These are selection/solvability checks on this task, not a held-out accuracy study or an inter-annotator reliability estimate.

1. `audit.py` scans the **whole** query frame neighborhood with a 24-frame Hann periodogram at half spatial resolution and full temporal resolution. For the smoothed 10–17.5 Hz power fraction (regularized denominator), the weakest target and strongest remaining peak scored 0.447 and 0.320 respectively (rounded); a 0.40 cut gave 4, 2, 2, 3, 3, 3, 2 peaks. Their median distance from linearly interpolated marks at the query was 11.64 px (max 23.50). A rocking tip at that instant is **not** the scored run midpoint. For a separate trajectory check, the audit searches around each annotated path, extending beyond both temporal edges, then fits a line to the coherent spectral centroids. All 19 episodes cross the query; each had a median dominant bin of 12.5 Hz (2.5 Hz bins, not exact frequency labels). This latter check is annotation-guided.
2. `solution/solve.py` sees only the movie. It looks for local reversals of pixel motion, then follows each patch in both time directions until evidence dies away. Averages of the early and late swings estimate position and heading. It has no region list, count, IDs or per-clip tuning. The scoring key is independent of both image measurements.

|Absolute error over 19 runs, median / maximum|First (frames)|Last (frames)|Midpoint (px)|Heading (degrees)|
|---|---:|---:|---:|---:|
|Spectral trajectory check|4 / 18|7 / 17|8.89 / 15.24|5.64 / 13.05|
|Visible-only reference|5 / 17|8 / 18|9.85 / 16|4 / 14|
|Inclusive allowance|20|20|18|18|

The bounds allow for gradual onset/settling, the displacement of the rocking abdomen from the body center and a curved rather than perfectly straight advance. They do not imply frame-exact manual marks. A weak control given even the correct number per clip takes the strongest spatially separated mean absolute frame-difference peaks in frames 285–315. Only **9/19** match the reference midpoints. Always predicting down with otherwise perfect information gets **12/19** headings. Neither can pass.

The verifier computes maximum one-to-one matches separately for diagnostics. Only `joint` requires the same pairing for all fields. For example, swapping the intervals of the first and fourth A records leaves 19 timing and 19 spatial matches but only 17 joint matches, reward 0. Missing, extra and duplicate runs, out-of-range entries, non-integers and duplicate JSON keys fail. Reordering runs is valid. `reward.txt` contains only `0` or `1`; `report.json` includes per-clip and total counts and event F1.

## Reproduce locally

Run from the trusted VLE directory with Python 3.11, NumPy 2.2.6, OpenCV headless 4.12.0.88 and SciPy 1.15.3. Keep downloads in separate new temporary directories; do not unpack or run any publisher code. With the existing files, set `VIDEO` to the verified native MP4 and `GT` to the annotation ZIP. Otherwise, the optional author-only range fetch (curl ≥ 7.84) prints the movie path on its last line:

```sh
V="$PWD"; T="$V/field/tasks/bio-waggle-runs-001"; P="$V/work/runtime/bin/python"
"$P" -I "$T/authoring/fetch.py"                  # set VIDEO to its printed MP4 path
GT="$(mktemp -d /tmp/vle-waggle-gt.XXXXXXXX)/Ground_truth.zip"
curl -q -fsS --proto '=https' --max-filesize 40624 -o "$GT" \
  https://zenodo.org/records/21529070/files/Ground_truth.zip
```

Rebuild separately, then use the actual Harbor entry points. Only the MP4 is copied into the solve workspace.

```sh
set -eu
V="$PWD"; T="$V/field/tasks/bio-waggle-runs-001"; P="$V/work/runtime/bin/python"
mkdir -p "$V/work/waggle"
R="$(mktemp -d "$V/work/waggle/check.XXXXXXXX")"
"$P" -I "$T/authoring/make.py" "$VIDEO" "$GT" "$R/rebuilt"
for f in environment/assets/comb.mp4 tests/gt.json; do cmp "$R/rebuilt/$f" "$T/$f"; done
export VLE_WORKSPACE_DIR="$R/workspace" VLE_PYTHON="$P" VLE_LOG_DIR="$R/logs"
mkdir "$VLE_WORKSPACE_DIR"
cp "$T/environment/assets/comb.mp4" "$VLE_WORKSPACE_DIR/"
"$T/solution/solve.sh"
"$T/tests/test.sh"
printf %s 1 | cmp - "$VLE_LOG_DIR/reward.txt"
"$P" -I "$T/authoring/audit.py" "$GT" --native "$VIDEO" --answer "$VLE_WORKSPACE_DIR/answer.json"
```

Expected asset: 29,257,221 bytes (27.90 MiB), one H.264 video stream, 60/1 fps, 70.000 s, SHA-256 `eae556283879ebde41e59b2b60ef4e2e3af1715861facd78cb32267c04ca063c`. Expected reference result: 7/7 clip counts, 19/19 joint, `1`. No network or source files are needed for solving or grading.
