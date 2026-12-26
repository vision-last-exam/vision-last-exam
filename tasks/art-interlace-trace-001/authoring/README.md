# Checking the woodcut traversal

The source is [The Sixth Knot, Met 18.13.4](https://www.metmuseum.org/art/collection/search/388375). The single input is the lower-right ornament. The box in DP816466.jpg is x = 2150 through 2589 and y = 2800 through 3239 inclusive, in native pixels. The crop excludes the other three corners and the main roundel. See [NOTICE](../NOTICE) for the original file and rights.

## Visual reconstruction

The requested code records the two visit numbers of each crossing, in the style of unsigned Dowker notation. It describes this particular drawing. Even a small loop that could be removed without changing the knot type contributes a crossing.

[tracing.json](tracing.json) is a visual transcription made from an enlarged scan during development. Each entry in `crossings` is an approximate [x, y] center in the supplied crop. The 72 entries in `walk` are one-based indices into that table. No points or path indices are included in the task input.

From the seed the first gap goes under the steep strand at about (131, 191). Continue right across the next strand near (174, 189). On the return to that first crossing, the cord comes up from the small bend at the left. These encounters with the first crossing have visit numbers 1 and 54. Inspect the bottom-right cluster especially carefully. The three little turns there account for the consecutive pairs 21–22, 23–24 and 25–26. The upper-left cluster gives three more at visits 57 through 62.

## Independent pixel reconstruction

The oracle reads only detail.png. It extracts the longest skeleton path of each cleaned light arc. A prospective continuation must join two facing ends through a transverse light ridge. Each candidate specifies two ends and the crossed ridge. Cover every end exactly once, then follow the directed circuit. The search does not require one overpass per visible arc. The number of overpasses per arc and the alternation emerge from the image. The result is one closed traversal, with both visits to every crossing accounted for.

The constants are tuned for this scan. Uniqueness of the exact cover is conditional on the extracted paths and the continuation rules. The separate visual walk, a reverse traversal, and three segmentation thresholds check that this interpretation is stable. The nearest marked crossing agrees for every visit. No external dataset supplied knot labels.

Run from the task directory with the image dependencies in environment/Dockerfile. NetworkX and Pillow are dependencies of scikit-image.

```sh
python3 authoring/check.py
python3 authoring/verify.py
```

Optionally pass the original DP816466.jpg to check.py to validate both its SHA-256 and the crop pixels. No download occurs in the scripts. verify.py checks malformed and missing answers, all 630 swaps, input hashes and the saved model responses using the offline grader.

## Gap reconstruction controls

All methods below start with the oracle's cleaned skeletons. Columns after the first two count correctly joined gaps out of 36, before numbering a traversal.

| Gray threshold | Candidate bridges | Mutual nearest | Minimum total length | Greedy after geometric filters | Exact cover |
|---|---:|---:|---:|---:|---:|
| 110 | 38 | 23 | 32 | 36 | 36 |
| 115 | 41 | 24 | 32 | 36 | 36 |
| 120 | 39 | 23 | 31 | 36 | 36 |

The distance-only matching forbids pairing the two ends of the same visible arc. The greedy variant uses the same endpoint tangent and transverse-ridge tests as the oracle and takes the best aligned free pairs first. It succeeds on this image. Exact cover supplies an exhaustive consistency check. A text-only rule pairing consecutive visits gets 6/36 and reward 0. A uniform guess among the output permutations succeeds with probability 1/36!.

## Model trials

[trials.json](trials.json) records the exact final responses, input hashes, client identifiers and delivery note. Each CLI received the instruction followed by a newline, its own delivery note and the task PNG. The clients ran in separate empty directories with the effort settings recorded in trials.json and no tools, search or reference material. These are direct visual development tests. A full tool-enabled Harbor evaluation may perform differently. An independent coding assistant given the blind files did recover the complete answer using a threefold enlargement, visual tracing and a short pairing script. No human panel was tested.

Even allowing all cyclic starts and both directions, the best matches were 6/36 for Opus and 5/36 for DeepSeek. A different numbering origin alone cannot explain the errors.

| Model | Effort requested | Correct pairs | Reward |
|---|---|---:|---:|
| DeepSeek-V4.1-Flash | high | 1/36 | 0 |
| claude-opus-5-6 | high | 0/36 | 0 |

Both final responses were legal permutations. The Opus delivery note asked for a 3,000-token total budget including reasoning to fit a limited connection. This was a textual request, not a measured or enforced token count. DeepSeek had no such request. Three prior Opus runs (high twice, medium once) were stopped by the wrapper during recovery following reasoning-only events. None yielded a final answer. They are excluded. These trials show failure in the stated settings only.
