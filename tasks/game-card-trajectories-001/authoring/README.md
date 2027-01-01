# Reconstructing a fragmented card wash

Eight real four-card shuffles were cut before the reveal. The shuffled part of each file is a set of short, independently cropped observations of one physical process. A good match for an apparent splice may connect two different visits to almost the same pose. Even after the time axis is restored, a smooth center track can jump between two sheets as they overlap. Both errors matter.

## What is new

The frozen game-card-shuffle-001 asks for three cards at the end of an ordered video. The two game-card-position tasks ask for the depth of a card in a deck. This task removes the order and direction of the observations themselves. Reconstructing time is necessary to submit the signed permutations, and it also restores the motion evidence for following the sheets. The clips include two source takes shared with a prior two-round four-card benchmark concept and six other takes. Every export comes from the public archive. No third-party benchmark cut, grader or prompt is redistributed.

## What fixes the answer

Google DeepMind's [Perception Test](https://github.com/google-deepmind/perception_test) distributes the source videos under CC BY 4.0. See `../NOTICE` and `source_ranges.json` for attribution, archive generations, member offsets and SHA-256 values. All eight cuts are new exports of these members. The views show hands, bodies below the face, props and illustrated playing cards. There are no recorded human faces or voices in the task inputs.

Each opening and each withheld display is indexed **by the slot the card came from**, left to right, independent of the direction of turning. Each row of `observations.json` gives opening frames, opening codes, reveal frames and reveal codes. All indices start at zero. Follow the pickup back to the table when checking the readings. A separate original-source review covers the [blue](blue.md), [green](green.md), and [red and yellow](red-yellow.md) backs. The order remains fixed between the cut and the first pickup.

| Clip | Source | Inclusive cut | Withheld frame for each final slot | Relevant event |
|---|---:|---:|---|---|
| A | 70 | 0–503 | 589 656 765 837 | Two different paths around the crossing arms |
| B | 7766 | 109–550 | 840 763 696 592 | Near and far members of each pair pass in opposite directions |
| C | 7311 | 195–707 | 930 874 818 754 | A three-sheet packet sheds one sheet, then splits |
| D | 7830 | 0–568 | 865 790 710 620 | A pair moves underneath the other pair in the image |
| E | 9075 | 154–648 | 888 816 768 692 | A raised corner follows the left pair toward the glass |
| F | 8196 | 80–516 | 565 625 685 735 | One back overhangs another at a shallow angle |
| G | 10567 | 0–432 | 616 574 534 462 | Camera motion coincides with a three-card exchange |
| H | 595 | 129–678 | 927 860 812 722 | The near card changes direction and crosses again |

G has glare on the corner index at the third withheld display. A diamond remains visible. The other three displays are clear and the four distinct opening faces fix the remaining identity by elimination. Only the final card positions and original signed chronology are graded. No inferred intermediate identity enters the answer key. The reveal gives a unique observed outcome even where the hidden trajectory is uncertain.

The other 152 answers are properties of the captured time series. The private export manifest records which nine consecutive source indices went into each block. Inverting that map gives the signed order. This requires neither image matching nor an inference about hidden identities. `reveal.py` verifies source hashes, rebuilds both parts of the answer and exports contact sheets. `media.py` compares every mapped crop to the corresponding delivered frame.

## Recovering time directly from pixels

The code in `solution/decode.py` first reads the luma planes and uses the block counts given in the prompt. Compare both ends of every block with every other end and the two fixed boundaries. High-pass phase correlation gives an initial translation. A local search then compares both intensity differences and half-frame forecasts in a common interior region. The forecast uses the slope over the two preceding samples on each side.

A splice uses two exposed ends. Match each end once at minimum cost, excluding within-block connections. If an assignment contains detached cycles, add inequalities excluding those cycles and solve again. Walk the resulting path from the end of the prefix to recover signed block indices. Excluding the optimum and resolving gives a minimum gap of 1.594 cost units across the eight videos. This establishes uniqueness for this cost on these files. It does not prove that every physical motion has a unique reconstruction. Registered greedy matching can also succeed. The [red-team audit](red.md) includes a second implementation and ablations.

## What the card tracker knows

This is an **annotation-assisted replay**. It does not access tests, the withheld part of any video or an answer table. Its private reference data were made specifically for these takes. It is not a general-purpose tracker or independent blind result.

After reconstructing time, the tracker places each observed frame in a common field of view. The private landmark data include one sparse 13 by 25 luma sample grid per presented block from its first stored view before cropping. Search the even-pixel crop grid by squared residual on the public image. All 152 offsets are recovered. These templates are indexed in stored order and contain neither time labels nor direction flags.

1. For each of four named opening displays, the reference has a sparse luma thumbnail from before encoding. A one-to-one least-squares match against delivered frames locates the shows in time. The annotated show direction gives the opening row.
2. The authoring agents marked four unordered centers in each of 411 keyframes, estimating obscured centers from exposed corners and adjacent motion. Some estimates coincide. `measure.py` stores each point as a coarse cell plus a 16 by 16 grid of luminance samples at three-pixel spacing. The private landmark files contain hexadecimal sample bytes. The oracle locates each patch within its cell in the **decoded MP4**, sorts the resulting centers and restores the 640 by 360 observation coordinates. No identity tags are attached to centers.
3. For each pair of consecutive observations, consider all 24 bijections. Divide displacements by source frame gaps and minimize the sum of changes in velocity plus one quarter of the sum of speeds. A dynamic program retains the incoming matching so velocity belongs to the same sheet across steps. C and E have roughly 80 by 20 projected backs. Scaling the vertical coordinate by five is an approximate perspective correction.
4. During packet contact, the program also retains the permutation relative to contact onset. A link `[t,i,u,j]` says that the i-th center at source frame t and the j-th at u belong to the same sheet, with zero-based indices. A path violating that constraint is removed. The following visual judgments supply the links.

| Clip | Source-frame link | Observation |
|---|---|---|
| C | 590[2] to 622[3] | The lower sheet stays on the cloth as the two displaced edges move away. |
| C | 590[3] to 656[3] | The sheet crossing the near edge becomes the bowed upper rim of the surviving pair. This assumes the hidden packet keeps its layer order. |
| C | 656[3] to 660[3] | The right fingers pull the upper rim clear of a stationary lower corner. |
| E | 544[1] to 565[0] | A raised back remains above the diagonal as the pair travels toward the glass and reverses. |

The observations came from source inspection. Some annotators had already seen the reveals. Contact links were added after testing center association alone. A link is a visual interpretation of local layer motion, so this construction cannot by itself demonstrate an annotation-free solve. In particular, the intermediate paths inside the packet in C need not be unique. A separate [testing record](blind/README.md) describes the evidence from trials without the annotations.

## Controls and limits

- [Motion audit](motion-results.json). Matching anonymous points within each observation gives 11 scalar changes of one pixel across 411 sets of four centers. Center association alone recovers 28/32 cards. Perspective correction alone also gives 28/32. With the contact links the answer is 32/32. Adding independent Gaussian perturbations with standard deviation one observation pixel per axis gives 69/100 exact final rows for C and 96/100 for E. The other six retain 100/100. These are sensitivity checks on privileged observations.
- [Media audit](MEDIA.md). All 4,560 displayed frames were compared to the sources. The weakest local regions are in G. Visible edges survive there, but fine texture is softer. Brightness and motion vary naturally. Re-encoding unifies the presentation format without forcing identical byte counts.
- [Card controls](card-results.json). The prompt-only control proposes four aces in stored block order. There are no other text or coordinate files in the workspace. All eight stream headers have the same tested fields. Both prompt and metadata guesses fail. Even granting exact chronology, crop offsets, opening identities and anonymous start/end locations, 32-pixel color histograms get 8/32 card positions, texture correlation 10/32 and median Lucas-Kanade flow 5/32. None recovers a complete row. The baseline restores each crop to a common canvas with edge replication for the flow calculation only.
- Under independent uniform permutations, given the correct four faces and even perfect chronology, a uniform guess of the eight final rows succeeds with probability 24^-8 (about 9.08e-12). The null model assumes uniform guessing. Model errors can be strongly correlated. Exact joint grading is deliberately sensitive to one missed crossing.

## Reproduce

Use Python 3.11, PyAV 14.2.0, NumPy 2.2.6, SciPy 1.15.3 and Pillow 11.3.0. The optional optical flow audit used OpenCV 5.1.0. The exporter uses FFmpeg 7.0.2. Only source retrieval requires network access. From the task root, use a scratch directory outside the task.

```sh
work=$(mktemp -d)
python authoring/source_ranges.py "$work/sources"
python authoring/reveal.py "$work/sources" "$work/reveals"
python authoring/export.py "$work/sources" "$work/clips"
mkdir "$work/landmarks"
python authoring/measure.py "$work/sources" "$work/landmarks"
diff -qr solution/landmarks "$work/landmarks"
python authoring/media.py "$work/sources" > "$work/media.json"
python authoring/motion_check.py > "$work/motion.json"
python authoring/regression.py
VLE_WORKSPACE_DIR="$work/clips" bash solution/solve.sh
VLE_WORKSPACE_DIR="$work/clips" VLE_LOG_DIR="$work/logs" bash tests/test.sh
cat "$work/logs/reward.txt"
```

For a media-only review of the crucial packet splits, run
`python authoring/restore.py environment/assets "$work/review" CE`.
Omit `CE` to process all eight recordings. Each FFV1 file plays in recovered order at 10 frames per second. It preserves crop jumps and does not use the templates, source manifests or ground truth. Its sidecar maps each restored frame to a stored index. This script uses only the temporal recovery functions from `solution/decode.py`.

Run the two instructions in [red.md](red.md) for the block controls. For card baselines and API answer replay, from the task root run

```sh
task=$PWD
python authoring/replay.py
(
  cd "$work"
  python "$task/authoring/baselines.py" prepare "$task"
  python "$task/authoring/baselines.py" predict "$task/environment/assets"
  python "$task/authoring/baselines.py" score "$task"
)
```

`cuts.json` stores a randomized letter assignment seed and the [first, last, x, y, width, height] source windows. The start of each clip is retimed with whole-frame repetitions. Its final 153 or 225 frames are contiguous native samples before permutation. `layout.json` and `crop_seeds.json` fix the block transforms. The central 896 by 504 region is retained outside the blocks. Within each block a single crop of that size is selected from the same 960 by 540 canvas. No synthesized pixels or time interpolation are used. The committed MP4s in [media-results.json](media-results.json) are canonical. On the author host a clean rebuild reproduced all eight MP4s and eight landmark files byte for byte. H.264 encodes can differ on other builds.
