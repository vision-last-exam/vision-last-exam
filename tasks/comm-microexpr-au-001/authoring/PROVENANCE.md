# Source and selection

Petr Husák, Jan Čech and Jiří Matas, [MEVIEW](https://cmp.felk.cvut.cz/~cechj/ME/). See the [corrected spreadsheet](https://cmp.felk.cvut.cz/~cechj/ME/MEVIEW_v2.xlsx) and the [event codes](https://cmp.felk.cvut.cz/~cechj/ME/show_videos/index.html).

| File | Source | FINAL frames | Decoded frames | Resolution |
|---|---|---|---|---|
| F.mp4 | sub01-1 | 48–61 | 23 | 520×520 |
| G.mp4 | sub16-2 | 43–59 | 24 | 500×500 |
| H.mp4 | sub06-1 | 15–26 | 21 | 552×552 |

The supplied videos are silent face crops at source frame rate. Each crop preserves one annotated interval with a short margin. The face is necessary to compare brow and lip motion. The spreadsheet and gallery are excluded from the solver environment. Each participant appears once across the two proposed tasks. The final subsets were selected after exploratory pilots, so these observations do not estimate performance on unseen events.

The key uses the gallery AU numbers for events matching the FINAL intervals. Drop side prefixes and compare sets without intensity or ordering. For H, the second worksheet also records an earlier movement at frames 4–7. It is outside this crop.

The oracle replays the key. The source identifiers follow the [MEVIEW source index](https://cmp.felk.cvut.cz/~cechj/ME/links.txt) and the VideoFile column. See NOTICE for individual sources.

## Local reproduction

F and H are included directly. G is from DVTV on Aktuálně.cz, outside the YouTube category. We request review of this hosting arrangement. A separate Docker build stage retrieves the [official source](https://cmp.felk.cvut.cz/~cechj/ME/show_videos/cuts/sub16-2.mp4), checks its SHA-256 against the archive member and reproduces the same 500×500 crop. Only the muted clip enters the final image. Evaluation is offline.

The build checks all 24 decoded YUV420p frames against the pilot. The MP4 container bytes can differ across encoders. The build fails if the source is unavailable or either checksum differs. The procedure below independently verifies all three original pilot files.

Use the authors' [me-cuts.zip](https://cmp.felk.cvut.cz/~cechj/ME/me-cuts.zip). From the task directory, with `imageio-ffmpeg==0.6.0`, run

```sh
python3 authoring/prepare.py /path/to/me-cuts.zip /path/to/empty-directory
```

The reference build used the bundled macOS arm64 FFmpeg 7.1. Other encoders may produce different bytes. The script verifies SHA-256 for the archive and each output against the original pilot files.
