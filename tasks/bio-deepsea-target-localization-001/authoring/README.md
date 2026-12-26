# Deep-sea pixel-only target localization

**D03 Life Sciences & Agri-Food · II. Hyper-Capacity · Multi-image · Strict zero-face · Binary reward**

Underwater surveys require dense visual recognition over camera motion, weakly textured seafloor imagery, nonrigid targets, scale change and exits from the camera field. This task provides only an initial bounding box per selected individual and actual source-resolution frames. Unlike candidate-box association, no later detection or position annotation is provided; the agent must localize each individual at the pixel level and infer whether it has left the field of view.

## Real data and objective truth

The source is the expert-annotated DeepSea-MOT dataset of MBARI remotely operated vehicle recordings, pinned to revision `61ecbda8acb2749f3771d7192c51341267da2f37`. We copy 53 original source JPEGs byte-for-byte from two successive benthic windows (one boundary frame shared) and three disjoint midwater windows. Their chronological timestamps and neutral filenames are supplied; source track IDs, annotations and provenance are kept outside the solver environment. Ground-truth target boxes are the original source expert MOT boxes. For absent targets, original annotation disappearance was audited against boundary proximity and outward movement with no re-entry. No human faces or audio are present.

The criterion is exact visibility, and for visible targets standard bounding-box IoU ≥0.50 and center error in each axis ≤max(3 px, ¼ corresponding annotated box dimension). This object-relative localization check complements conventional IoU while allowing subpixel/annotation precision. Binary reward requires all 166 decisions, including five genuine boundary departures, to meet the stated criteria.

## Whole-track query calibration before model testing

Target checkpoints were fixed by temporal sampling before trying the reference. For an initial object to qualify, its anchor box dimensions had to be at least 12 pixels and its source track had to be visible in at least two requested later checkpoints. If any sampled source annotation was absent, source annotations had to support a clear edge exit: the last annotated box was close to the boundary, moved outward, and never reappeared. We calibrated complete trajectories using an independent image-only tracker, retaining every eligible trajectory whose complete set of requested boxes/visibility passed with a margin (reference IoU ≥0.53 and center error ≤90% of the stated cutoff; exact null). This avoids selecting isolated easy frames or ambiguous source tracks. The benchmark cutoff remains IoU 0.50, independently specified before blind model testing.

| Clip | Scene | Eligible initial objects | Verified full trajectories | Requested predictions | Absent |
|---|---|---:|---:|---:|---:|
| A | benthic | 41 | 11 | 77 | 3 |
| B | benthic | 31 | 10 | 50 | 2 |
| C | midwater | 14 | 5 | 15 | 0 |
| D | midwater | 13 | 4 | 12 | 0 |
| E | midwater | 18 | 4 | 12 | 0 |
| Total | | 117 | 34 | 166 | 5 |

## Independent reference

The reference performs image-only motion propagation by dense flow, forward/backward-checked local pyramidal optical flow, shape/scale estimation and multiscale photometric template matching. It consumes the same frame manifest, images, and anchor boxes available to agents. It does not load any later annotation, reference answer, source ID, verifier, or score during inference.

Run the Harbor Oracle:

```sh
harbor trial start -p tasks/bio-deepsea-target-localization-001 -a oracle
```

Local reference replay:

```sh
python solution/reference.py --assets environment/assets --output answer.json
python tests/evaluate.py --gt tests/gt.json --pred answer.json --reward reward.txt --report report.json
```

See `authoring/validation/` for frozen hashes, genuine local reference replay, controls and score reports. See `authoring/provenance/` for the exact source records and query/annotation audit.

## Attribution and license

Kevin Barnard, Elaine Liu, Kristine Walz, Brian Schlining, Nancy Jacobsen Stout, and Lonny Lundsten. *DeepSea MOT: A benchmark dataset for multi-object tracking on deep-sea video*. arXiv:2509.03499, 2025. [Paper](https://arxiv.org/abs/2509.03499) · [Dataset (pinned)](https://huggingface.co/datasets/MBARI-org/DeepSea-MOT/tree/61ecbda8acb2749f3771d7192c51341267da2f37).

Imagery and annotation-derived data remain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); see `authoring/provenance/LICENSE.assets.md`. Benchmark code and documentation follow repository MIT license.
