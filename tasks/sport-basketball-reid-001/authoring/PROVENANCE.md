# Source, attribution and local verification

Elton Alencar and Rosiane de Freitas (Universidade Federal do Amazonas), *UVY: a Dataset of Sport User-Generated Videos from YouTube for Multi-Object Tracking Evaluation*, Zenodo dataset DOI [10.5281/zenodo.21303900](https://doi.org/10.5281/zenodo.21303900), Creative Commons Attribution 4.0. The source describes collection of sports videos under Creative Commons CC BY licenses, with automatic detection and manual correction via CVAT. Source members: `UVY/basketball_V04/vid_HqjBrKOjtDM.mp4`, `UVY/basketball_V04/gt/gt.txt`, and accompanying `video_info.txt`. Original video credited as *Fan's Perspective of Stephen Curry Game Winner VS OKC (2016)*, [source video HqjBrKOjtDM](https://youtube.com/watch?v=HqjBrKOjtDM). The original video is not redistributed here. Only cropped still pixels with no audio are supplied. These are actual source video images of sports action, not synthetic marker renderings. Annotation identity IDs are used only in constructing the grading key. All output crops are derived from source player boxes with upper quarter removed, and potentially overlapping annotated head regions masked. The small cropped body images exclude spectator stands and obvious faces; no face or name recognition is required. Task adaptation licensed CC BY 4.0.

Source hashes (SHA-256):
- video: `497a28f497a66d8bedbc0359363a5571bb7b438297e715811830be3a6b0f1f67`
- annotations: `bb5bd76ca1b3937b77e4e26270abdb1763e84d91b33461a48d254b0428d3c0d0`

Five non-overlapping clips are indexed by (first 1-based source frame, source-frame stride): (109,15), (199,15), (298,21), (397,24), (604,21). Each comprises five samples; 30 fps source. Two tracks with severe truncation are excluded in clips 03 and 04 (the same source identity at different excerpts), leaving 9 players in each, and 10 in the other clips. Candidates are shuffled independently per sample and re-labeled only by alphabetic labels. Selection required geometry-only tracking to fail, while an independently computed appearance/motion reference recovers the source annotation IDs. All five clips contain real close passes/overlap and camera/pose changes. The source annotations are not available in the solver environment; source frame identifiers, names and global tracking IDs are absent from the proposals.

Independent reference code reconstructs the exact correspondence using ONLY solver-visible body PNGs and anonymous locations, via spatial RGB histograms, appearance momentum, motion prediction and one-to-one assignment. It does not load source tracking labels, video, selected source frame IDs or grading answers. Default reference 192/192, with identical correct solution for broad appearance weights 1600–2600. Minimum second-best cost gap 34.08 at default parameters, all 20 assignments uniquely optimized. Geometry-only baseline: 131/192. The reference output exactly matches source-derived gold; all discrete association labels are uniquely specified by the annotated track and first-frame anchor. A one-association near miss and swapped-pair control score 0, as do malformed types, missing keys, blank and missing outputs.

Local entrypoints:
```sh
mkdir -p /tmp/basket-reference /tmp/basket-logs
cp -a environment/assets /tmp/basket-reference/assets
VLE_WORKSPACE_DIR=/tmp/basket-reference bash solution/solve.sh
VLE_WORKSPACE_DIR=/tmp/basket-reference VLE_LOG_DIR=/tmp/basket-logs bash tests/test.sh
```
The environment assets contain only the original 240 visible PNG crops and proposal JSON (241 byte-identical files), copied unchanged to /workspace/assets during image build. PNG widths range from 23 to 61 pixels and heights from 35 to 67 pixels; the original variable crop geometry is retained. Actual Docker/Harbor execution is not claimed.
