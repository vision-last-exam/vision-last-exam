# Dense bacterial microcolony lineage tracking: provenance

## Dataset, access and licence check

- **STrack** — "A tool to Simply Track bacterial cells in microscopy time-lapse images", Zenodo record `7670637`, DOI `10.5281/zenodo.7670637`, published 2023-02-23 by Tania Miguel Trabajo, Helena Todorov and Jan Roelof van der Meer (Department of Fundamental Microbiology, University of Lausanne).
- Zenodo metadata: `access_right = open`, `license.id = cc-by-4.0`, **CC-BY-4.0**. The four species archives were downloaded from the record on 2026-12-29 and their MD5 digests match the record exactly:
  - `Pveronii.zip` 33,997,273 B `ad054533f2df2d7d48358be2b025e76e`
  - `Rahnella.zip` 23,748,660 B `7c5a8a92c0603e98cd4b4ebdd092cab6`
  - `Pputida.zip` 26,625,225 B `2503e34b674b7a423a9bf55fbc45c79c`
  - `Lysobacter.zip` 29,011,049 B `59c1523f78bebed1486c9dc1468e5fdb`
- Inside the archives there is **no separate README/LICENSE file** and no additional terms; the only licence statement is the CC-BY-4.0 record metadata. The record description points to the STrack GitHub tool (no data restrictions). No conflict with redistribution and derivative works. `Rahnella` was inspected but not used (its colonies divide asynchronously between frames and several transitions are ambiguous; see Phase 0 analysis).
- Layout per species: `Time-lapse_dataset1..5/{raw_images,manual_segmentation_masks}/*.tif`. Raw frames are 512x512 16-bit phase-contrast (`BF_positionN_timeMMMM.tif`); masks are 512x512 uint8 **per-frame instance-ID masks** (`mask_positionN_timeMMMM.tif`, background 0, cells 1..N).

## Clips and deliverables

Five windows were selected, each starting on a frame whose annotated colony contains exactly four cells; all four are designated founders. The fixed square crop is the union of the mask bounding boxes over the window plus 36 px padding, and every clip is resized to 448x448 with one global intensity window per clip (1st/99.5th percentile of the crop over all frames) and encoded as silent H.264 at 1 fps.

| clip | species / sequence | source frames | cell counts per clip frame | crop (x0, y0, side) | 16-bit window [lo, hi] |
|---|---|---|---|---|---|
| `clip_01` | *P. veronii* / dataset5 | 8-14 | 4, 4, 4, 5, 8, 8, 12 | 304, 8, 208 | 859, 1882 |
| `clip_02` | *Lysobacter* / dataset1 | 9-14 | 4, 6, 6, 7, 8, 11 | 288, 23, 224 | 648, 1427 |
| `clip_03` | *P. putida* / dataset4 | 6-10 | 4, 4, 6, 8, 9 | 324, 245, 188 | 924, 2145 |
| `clip_04` | *Lysobacter* / dataset3 | 7-11 | 4, 4, 5, 5, 9 | 353, 281, 159 | 635, 1461 |
| `clip_05` | *P. veronii* / dataset3 | 7-11 | 4, 4, 4, 8, 8 | 254, 62, 258 | 836, 1761 |

No mask pixel touches the 512-pixel source border in any selected window, so no lineage leaves the field of view inside a clip. Inspection of every crop shows that the annotated colony is the only cell body present; the founder coordinates and all reference values are therefore complete for the delivered field.

Founders are listed in `environment/assets/founders.json` as frame-0 centroids in the delivered 448x448 grid (origin top-left pixel centre, x right, y down), ordered by (y, x) and named F1..F4.

## Objective lineage reconstruction (no solver output used)

The masks carry instance IDs per frame but **no persistent track identities**, so every transition `t -> t+1` is resolved by an exact dynamic program over the expert masks: each mother cell must take **one or two** daughters and each next-frame cell must belong to exactly one mother, maximising the summed intersection-over-minimum-area (IoM) between the two masks. The DP enumerates all valid partitions, so for these small cardinalities the optimum is exact rather than a heuristic. A second-best solution is computed as well.

Across the 23 transitions of the five clips (5-7 frames each, 20 founder lineages, 29 division events, 49 final cells):

- every accepted link has **IoM >= 0.376** and is at least **0.273** better than the best alternative mother (minimum over all links),
- the second-best global assignment is worse by at least **0.029** mean IoM per daughter (equivalently, the swapped daughters lose 0.15-0.4 IoM each; see `authoring/lineage_audit.json` for every link),
- each clip's minimum is: `clip_01` IoM 0.432 / margin 0.352; `clip_02` 0.553 / 0.421; `clip_03` 0.377 / 0.377; `clip_04` 0.376 / 0.273; `clip_05` 0.432 / 0.336.

The same audit records, for each clip, the per-frame lineage sizes and the final-frame centroid of every descendant. Reference values (`tests/gt.json`) are exactly these quantities: `division_count` = final descendants - 1, `first_division_frame` = first frame in which the lineage contains two cells, `final_descendants`, and the final centroids. No image-processing prediction and no solver output enters the ground truth.

In the delivered grid, the minimum separation between any two final centroids is 22.6 px (`clip_02`), 28.6 px (`clip_01`), 29.5 px (`clip_04`), 37.4 px (`clip_05`) and 47.5 px (`clip_03`); the median nearest-neighbour spacing across all 49 final cells is far larger. The 8-pixel inclusive matching tolerance is therefore well below the minimum target separation, so a swapped lineage cannot be matched accidentally, while remaining far above the sub-pixel centroid error of expert masks.

## Solvability reason

The five clips are real phase-contrast time-lapses in which the expert masks separate every rod, so each founder's lineage is fully determined by exact frame-to-frame overlap links whose weakest accepted link is still 0.38 IoM and 0.27 above any alternative. A solver can segment the rods in each frame and link them across growth, contact and division to recover each founder's division count, first division frame and final descendants. The 8-pixel tolerance is far above the sub-pixel precision of the expert-mask centroids and far below the 22.6-pixel minimum final separation, so only genuinely correct tracking can satisfy all 20 lineages. Dense touching rods and fused phase halos make plain thresholding fail, which is the intended difficulty.

## Asset construction and privacy

- Each clip: fixed square crop (no per-frame crop), one global 16-bit window, cubic resize to 448x448, H.264 (`crf 10`, `yuv420p`), `-an -map_metadata -1`, bitexact flags. Total assets **2.94 MiB** (limit 30 MiB for Git, 28 MiB in this track).
- `ffprobe` shows only generic container/stream tags (`major_brand`, `handler_name`, `language`, `vendor_id`, `encoder`); no location/GPS, URL, source or GPS metadata.
- **Zero faces:** YuNet `face_detection_yunet_2023mar.onnx` at score threshold 0.50, on every decoded frame at both 1x and 2x, returns **0 detections for all five clips** (`authoring/face_audit.json`). The source is bacteria microscopy and contains no people. An earlier 480x480 framing produced two isolated spurious responses (scores 0.508 and 0.531) on dense rod texture; the final 448x448 framing with 36-px padding is free of them at the required threshold.
- Delivered assets: `clip_01.mp4`-`clip_05.mp4` and `founders.json` (frame-0 coordinates only). No mask, later-frame coordinate, or lineage information is present under `environment/`.

## Scoring and chance bound

Reward is binary: every clip and founder must have exact `division_count` and `final_descendants`, `first_division_frame` within ±1 frame, and its final centroids matched one-to-one to the true descendants within Euclidean distance 8 px inclusive (exact decimal arithmetic, duplicate-key and non-finite-value rejection). There are 20 lineages with 49 final cells. Guessing the centroid of even one cell inside the 448x448 frame hits a 7-px-radius disc with probability `pi*8^2/448^2 = 0.0010`, and satisfying all lineages simultaneously is far below 5%; the first division frames and exact counts additionally reject static or count-only strategies.

## Offline ablations (`authoring/ablate.py`, real verifier)

| baseline | reward |
|---|---:|
| zero-pixel / initial-coordinate static answer | 0 |
| constant answer | 0 |
| single-frame (first/last) segmentation + area ratio | 0 |
| template matching / local template displacement | 0 |
| Otsu + connected components + centroid Hungarian + division heuristic | 0 |
| Otsu (3px blur) + connected components | 0 |
| Otsu + distance-transform watershed | 0 |
| adaptive Gaussian (31,5) + connected components | 0 |
| adaptive Gaussian (21,3) + connected components | 0 |
| adaptive Gaussian (31,5) + watershed | 0 |
| DoG (1,3,0.04) + connected components | 0 |
| DoG (1,3,0.04) + watershed | 0 |

The broad classic-CV probe therefore cannot reach reward 1 in any of eight parameterisations (plus four non-tracking baselines). The recovered lineages fail on exact counts, division timing and final centroid sets.

## Oracle and limitations

- `solution/solve.sh` writes `solution/golden_answer.json`, i.e. the reference answer derived from the dataset's expert manual segmentation masks (the same deterministic DP described above). This is disclosed honestly: the oracle is a gold-standard-backed answer, not a blind pixel-only tracker. The blind pixel-only tracking problem is the task itself.
- Clips are short windows (5-7 frames) chosen where every transition is unambiguous; windows with asynchronous or ambiguous divisions elsewhere in the dataset were excluded. `Rahnella` and the later dense frames (>=16 cells) were not used because frame-to-frame overlap becomes ambiguous there.
- No frontier-model evaluation was run locally (per task instructions the Controller runs the offline `gpt-6.3-astra` evaluation).
- Reproduce everything with `authoring/build.py` (host scientific Python; point `SOURCE_ROOT` at the extracted STrack archives), then `authoring/ablate.py` and `authoring/audit_media.py` (YuNet model path argument).
