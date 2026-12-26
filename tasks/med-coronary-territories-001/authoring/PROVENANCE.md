# Coronary angiogram review

This Harbor 1.4 task evaluates D02 Clinical Medicine × II. Hyper-Capacity. The reader must keep 104 decisions aligned with 40 case IDs and reconcile projections of branching vessels and moving coronary trees. The two parts use different cohorts. There is no matching between images from different patients or between datasets.

## Sources and attribution

- **A01–A16** use [ARCADE, Zenodo record 10390295](https://zenodo.org/records/10390295), released under [CC0 1.0](https://api.datacite.org/dois/10.5281/zenodo.10390295). The [study](https://www.nature.com/articles/s41597-023-02871-z) describes the retrospective acquisition, removal of DICOM metadata, approval for release and expert annotation. We use the SYNTAX test split with [standard segment names](https://syntaxscore.org/index.php/tutorial/definitions/14-appendix-i-segment-definitions). ARCADE publishes separate data for anatomical segmentation and stenosis detection. Numeric filenames do not establish a cross-task or patient pairing. The paper allows up to 12 frames per patient. These are 16 different views with unknown patient linkage.
- **L01–L24** use [CADICA V1, Mendeley Data](https://data.mendeley.com/datasets/p9bpx9ctcv/1), released under [CC BY 4.0](https://api.datacite.org/dois/10.17632/p9bpx9ctcv.1). The [study](https://doi.org/10.1111/exsy.13708) and [label protocol, section 3.3](https://arxiv.org/pdf/2402.00570) describe a retrospective series of 42 patients, anonymization, keyframe selection and annotation by a team of cardiologists assisted by computer scientists. The patient and video directories permit a verifiable sample of 24 different patients. The source marks lesion regions with rectangles. A point inside a rectangle is a localization proxy and does not measure anatomical lumen diameter or identify a histological plaque center.

See [the attribution notice](../NOTICE) for the credits and modifications. A comparison against a public ARCADE mirror was used during screening. All distributed pixels and grading labels were checked against the original publishers' archive members.

## Extraction and privacy

The upstream archive identifiers below are publisher metadata. We fetched selected members by HTTP range and checked the uncompressed size and CRC-32 against each official central directory. We did not recompute the full archive hashes.

| Archive | Published bytes | Published digest |
| --- | ---: | --- |
| [arcade.zip](https://zenodo.org/api/records/10390295/files/arcade.zip/content) | 451573813 | MD5 `c5b1973ade06f7dff210f878161e1a76` |
| [CADICA.zip](https://data.mendeley.com/public-files/datasets/p9bpx9ctcv/files/3d00fcc4-e555-47e8-bf7d-fa39aa4bf56e/file_downloaded) | 3073760035 | SHA-256 `dea049d6f0773a017bd2df1902dcef65da6c2b9a2e5c7567edb7674312b2c1c3` |

[selection.json](selection.json) maps the shuffled case IDs to the original frames and fixes the panel order. [uniqueness_audit.json](uniqueness_audit.json) records the SHA-256 hashes of 209 source members and 40 final PNGs, the source COCO annotation IDs, point measurements, run labels and frame annotations. For every CADICA case we fetched both official video lists and the selected keyframe list. The source membership checks apply to all three panels. No clinical spreadsheets or patient demographics were used.

The public assets consist of 40 PNGs and a single file of query coordinates. They occupy 9,197,825 bytes (8.77 MiB). [audit.py](audit.py) decodes all 88 original 512 × 512 grayscale frames and compares them pixel by pixel with the delivered images. All PNGs have only IHDR, IDAT and IEND chunks. Pillow finds no metadata or EXIF. The only transformations were selection, renaming, juxtaposition of the three temporal samples and lossless encoding. All pixels retain their native orientation and scale. Only the review sheets generated outside the environment contain overlays or contrast enhancement.

The authoring agent reviewed each native-resolution frame, including both supporting frames in every strip, and found no human faces, burned-in patient details, text or scanner interface. Catheters, pacing leads and other equipment in the actual X-ray field are retained. [visual_review.json](visual_review.json) records an observation about every case. This review used the reference annotations and serves as quality control. It is not an independent clinical reading.

## Segment evidence

We screened 300 SYNTAX test images by mask distance and local contrast. Fifty-four images had five or more eligible segment codes. We selected 16 distinct frames after reviewing the coronary course, ostial entry, foreshortening, overlap, branching landmarks and proximity to frame boundaries. Eleven images show left coronary trees, including crowded left bifurcations and elongated LAD views. Five show the right coronary tree with varying acute-margin turns and crux projections. We adjusted four points to avoid overlap or improve separation from a branch origin and checked the final locations at native scale. No numeric C-arm angles or angle labels accompany the selected PNGs. The projection diversity is visual and cannot certify exact LAO, RAO, cranial or caudal settings.

The task uses the COCO image corresponding to each original filename. The reference is the annotation's category **name**, which can differ from its integer category ID. All 14 vocabulary entries occur. The 80 locations each have exactly one containing annotation under both the original floating-point contours and OpenCV rasterization of rounded contours. The following minima are over all 80 query points.

| Check | Minimum |
| --- | ---: |
| Signed interior distance to the continuous polygon edge | 4.560 px |
| Distance to the nearest background pixel of that mask | 5.000 px |
| Distance to the nearest pixel of any competing annotation | 20.591 px |
| Local lumen contrast, Gaussian smooth at σ = 8 minus σ = 1.55 | 9.635 grayscale units |

These tests establish spatial separation of the **released labels**. Coronary segments are defined by branch origins and anatomical course. Following the projected vessel is important where a diagonal and a marginal branch take a similar direction. A single 2D angiogram can partially obscure a landmark, and mask geometry cannot prove universal reader agreement on every anatomical convention.

## Triage and localization evidence

We selected one run per patient using 24 different CADICA patient directories. Each strip contains the scored image on the left and two other keyframes of the same run. The authoring review compared all three frames, looking for persistent focal caliber change on the same vessel and excluding runs with prominent alternative targets. The full frame and its temporal context remain visible to the solver.

- **Eight controls** come exclusively from `nonlesionVideos.txt`, are absent from `lesionVideos.txt` and have no ground-truth boxes in the archive directory. Section 3.4 of the [CADICA study](https://arxiv.org/pdf/2402.00570) defines these as runs with no visible lesions. This classification does not establish an instrument reading of exactly 0% narrowing or exclude disease elsewhere in that patient. No low-grade positive label was converted into a control.
- **Sixteen positives** occur in `lesionVideos.txt` only. Each of the 48 selected positive frames has exactly one five-field annotation, strictly within the frame. The scored frames have four `p50_70`, eight `p70_90` and four `p90_98` labels. The maximum side of any selected box is 65 px. L11 changes severity band across frames but all its labels are at least 50%. Severity is never graded.

For a lesion the official rectangle `[x,y,w,h]` defines the closed region `[x,x+w] × [y,y+h]`. A predicted integer point qualifies at squared Euclidean distance at most 9. Each fixed oracle midpoint has at least 8 px of clearance to its closest edge, before any dilation. The largest accepted region occupies 1.393% of a frame. A control requires JSON `null`. Each run has one scoring target, with multiple admissible pixels for a positive case. No comparison of lesion severity across patients is required. The distinct run annotations do not guarantee absence of every other apparent narrowing under projection.

## Verifier and baselines

The [oracle](../solution/solve.sh) writes the 80 external segment labels and 24 case answers as fixed JSON. [check.py](check.py) invokes the actual shell verifier 80 times in a temporary workspace. The oracle scored 80/80 codes and 24/24 cases. No answer scored 0. A valid submission with 78 codes and 23 cases passed. Dropping either score by one failed. Tests include null versus point mismatches in either direction, exact 3 px offsets, Euclidean corner distances, symlinks, missing or duplicate keys, nonfinite numbers, floats, booleans, out-of-range coordinates, malformed UTF-8, and valid JSON padded to 65,536 versus 65,537 bytes.

[baselines.py](baselines.py) was run from a clean directory containing only the baseline script and a copy of the public assets. It uses no labels, fixed case layouts, segment inventories per image, known class counts or downloaded models. For anatomy it applies coarse branching rules to the five points. The first method uses Euclidean distances alone. The next two use shortest paths on an eight-connected grid with costs derived from a morphological skeleton or multiscale Hessian vesselness. The last averages normalized distance matrices. The lesion detectors search twelve directions and three scales for weak signal between stronger flanks. The temporal method uses Farnebäck optical flow to combine support-frame evidence with target-frame responses. Each detector splits its own peak-prominence scores by Otsu thresholding across the public runs to choose between a point and null.

| Anatomy distance and lesion method | Codes / 80 | Controls / 8 | Localized / 16 | Cases / 24 | Reward |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coordinates and morphological black hat | 51 | 5 | 1 | 6 | 0 |
| Skeleton paths and distance-transform widths | 61 | 5 | 0 | 5 | 0 |
| Hessian paths and vesselness gaps | 63 | 5 | 1 | 6 | 0 |
| Combined distances and optical flow | 63 | 3 | 1 | 4 | 0 |
| Fixed oracle | 80 | 8 | 16 | 24 | 1 |

The [saved predictions and verifier results](baseline_results.json) also show that replacing either half of a baseline submission with perfect answers still gives zero. The results characterize these four heuristics only. The thresholds and 3 px allowance are benchmark choices without clinical validation.

## Reproduction

Run from the task root with the publisher archives or extracted directories containing `arcade/` and `CADICA/`. The audit checks the distributed images by default. Its optional `--rebuild-images` writes the selected images from those sources. PNG compression and numerical results may vary across library versions.

```bash
work="$(mktemp -d)"
run_python() {
  uv run --python 3.11 --with numpy --with scipy --with pillow \
    --with opencv-python-headless --with imageio-ffmpeg python -B "$@"
}
run_python authoring/audit.py /path/to/arcade.zip /path/to/CADICA.zip > "$work/audit.json"
diff -u authoring/uniqueness_audit.json "$work/audit.json"
run_python authoring/review.py "$work/frames" --enhance
run_python authoring/review.py "$work/details" --focus
for panel in 0 1 2; do
  run_python authoring/review.py "$work/panel$panel" --panel "$panel" --show-answers
done
run_python authoring/baselines.py environment/assets "$work/predictions"
run_python authoring/check.py "$work/predictions" > "$work/results.json"
diff -u authoring/baseline_results.json "$work/results.json"
```
