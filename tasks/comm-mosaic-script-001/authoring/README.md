# Three independent handwritten lines

Each line comes from a separate original photograph. The writer confirmed
the reference texts before the joint blind trial, independently of the
model's predictions. One previously pixelated PNG
is used byte for byte as A. B and C each come from one crop of a different
photograph. The source photographs are excluded. A random permutation
assigned the three files to A, B and C before evaluation.

| Image | Crop | Block averaging | Display |
|---|---|---|---|
| A | Already pixelated | 25 × 8 cells | 1200 × 384 |
| B | 500 × 160 | 25 × 8 cells of 20 × 20 source pixels | 1200 × 384 |
| C | 2160 × 320 | 54 × 8 cells of 40 × 40 source pixels | 2592 × 384 |

The longer crop uses more columns to preserve the aspect ratio. Every
block in B and C was checked against independently summed RGB values
during encoding. Crops do not overlap each other or supply different
views of the same text. The model sees only these PNGs and the task
instructions. The oracle replays the labels to test grading.

## Signal and limits

Run `python3 authoring/analyze.py` with Pillow from the task directory.
The script reads only the three PNGs. It checks that every tile is opaque
and constant in color and that the files contain only IHDR, IDAT and IEND
chunks. It estimates paper brightness per column by linear interpolation
between the first and last rows. For each column it reports the largest
brightness deficit relative to that estimate, using RGB weights 0.299,
0.587 and 0.114.

The number of contiguous column groups at or above each exploratory
threshold is shown below. Thresholds use an 8-bit brightness scale.

| Image | 4 | 6 | 8 | 10 | 12 |
|---|---:|---:|---:|---:|---:|
| A | 3 | 4 | 4 | 5 | 5 |
| B | 4 | 4 | 4 | 4 | 4 |
| C | 5 | 6 | 7 | 8 | 10 |

As an exploratory check after the trial, we merged groups separated by
just one below-threshold column. This tests how much the apparent spacing
depends on isolated light columns within a stroke or word. The same rule
was applied to all three inputs.

| Image | 4 | 6 | 8 | 10 | 12 |
|---|---:|---:|---:|---:|---:|
| A | 1 | 1 | 1 | 2 | 2 |
| B | 3 | 4 | 4 | 4 | 4 |
| C | 5 | 5 | 5 | 5 | 5 |

At threshold 8, the second and fourth groups in B occupy columns 8–10
and 21–23 (zero-based). The script's `cells_at_threshold_8` output gives
the following patterns. A hash marks a cell at least 8 brightness levels
below the paper estimate. Bridging affects only grouping, never the cells.

```text
row   second   fourth
 0     ...      ...
 1     ...      ##.
 2     #..      ##.
 3     #..      .#.
 4     #..      .#.
 5     ###      ###
 6     ...      ...
 7     ...      ...
```

The second group has a vertical stem and a rightward foot. The fourth
has a narrower middle and a broad base, compatible with more than one
handwritten form. Stable groups in C suggest spacing, but a group need
not correspond to a word. The thresholds were examined with the labels
known. These observations alone do not identify a unique transcription.

## Scoring

Run `python3 authoring/check_verifier.py` to exercise both scores through
`tests/test.sh`. The content result is the only Harbor reward. The
separate exact result and per-line indicators in `report.json` distinguish
formatting differences from transcription errors. A missing or malformed
answer invalidates both scores. No model answers from earlier prompts
or variants are used as evidence for this task.

## Joint trial and held-out-image control

The plan fixed one joint trial and one control before inference. A Docker
tag lookup failed before any model call. We then selected the same cached
image by ID. Both sessions completed. No trials were repeated on the basis
of their scores.

GPT-6.3 Astra xhigh ran in fresh Codex CLI sessions with hosted inference.
The client disabled web search, memory, host shell access, apps, plugins
and delegation. The only solver tools were a shell and a PNG viewer in a
fresh Docker container with networking disabled. Its root filesystem
was read-only, all capabilities were dropped, the user was unprivileged
and no host directories were mounted. The task manifest's public network
setting is required by the scheduler. The independent blind runner
enforced the offline tool configuration.

The joint trial received the three PNGs in A/B/C order both as attachments
and in the empty workspace. The control received neither and was asked
to guess. Both original submissions were scored after inference through
the same test.sh. The client checked the network namespace, interfaces,
routes, privileges and mounts at entry, before each tool and at exit.
Only loopback was up. Both local route lookups returned ENETUNREACH on
all 142 checks. This evidence concerns the solver containers. It cannot
attest to the network of the inference service.

| Run | Seconds | Calls | Checks | Content hits | Strict hits | Reward |
|---|---:|---:|---:|---:|---:|---:|
| Joint | 1179.22 | 136 | 138 | 0/3 | 0/3 | 0 |
| Control | 31.14 | 2 | 4 | 0/3 | 0/3 | 0 |

The only nonzero tool exits were calls 40 and 54 in the joint run.
A formatting error in a diagnostic command was corrected on call 41.
An intermediate PNG lookup failed, then the model listed its files and
opened another image successfully. Both submissions were valid and on
time. In B, removing spaces still leaves a final letter versus digit
mismatch. A and C differ in content. The measurements cannot separate
the model's perceptual limits from ambiguity in the remaining signal.

See `isolation.json` for tool counts, network checks by address family,
answers, scores and checksums of the evaluation materials. The summary
omits wall-clock timestamps, local software versions, machine identifiers,
raw commands and checksums of private files.
