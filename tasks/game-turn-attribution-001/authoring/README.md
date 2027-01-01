# Turn attribution from masked fingers

## What has to be inferred

The test is a correspondence problem. The cube reports 1,250 layer
turns across 14 physical solves. None of those readings identifies a
movie, a grip or a time. The camera shows 28 fragments with no readable
face colors. The two clips belonging to a log need not be adjacent or
play in the same direction.

In the existing `game-rubik-blind-001`, there is a single history and the
result is a terminal face grid. Here even perfect geometry for the puzzle
leaves the whole association unknown. Absolute sticker reconstruction by
itself cannot match a log to a particular fragment. The new bottleneck is
inferring a shared relation between finger motion and relative layer
changes across separate recordings by the same player.

## Ground truth

The release is [Cubed Solve Captures](https://huggingface.co/datasets/cubed-core/cubed-data-v1/tree/8389a6784342fdb4437cd12556dc0e92a51b33f2)
by Manas. See `NOTICE` and `sources.json` for attribution, revision,
capture IDs, hashes, sampling indices and the exact permutation. The
official task inputs are only `input.mp4` and `recorder.json`. No original
recording or training example is needed for the solution.

- The source of each clip, interval and direction is the actual sequence
  of camera indices selected when cutting the original recordings. The
  sequence in the manifest is an author-side audit record. Log order and
  clip order were separately shuffled. Within each interval all 240 raw
  frame indices are distinct and strictly increasing before reversal.
- The sticker key starts from the app's published scramble facelets for
  each capture and applies each recorded Bluetooth quarter turn in order.
  The independent forward code in `verify.py` tracks eight corner slots by
  face-name cycles. It checks that all corners finish solved. The source
  reports complete solved replay by two engines for each of the fourteen
  captures. Per-event sampled facelet strings can lag or be reordered and
  are never used. The supplied solution instead walks 54 geometric
  facelets backward from solved. The two programs agree on every target.
- The raw recordings are 1080 × 1920 at measured rates of approximately
  119.54–119.93 Hz and last 635.21 s in total. The 28 intervals together
  span about 519.37 s of original footage. Progress-normalized playback
  takes 672 s at 10 fps. These are real camera exposures from separate
  solves. No frame is interpolated or generated.
- A single time offset per recording was estimated offline by comparing
  image-change energy with a smoothed series of Bluetooth events. This
  establishes approximate progress. `verify.py` reproduces all 6,720
  indices using those offsets, the measured frame rates and isotonic
  projection to distinct integers. The largest adjustment from the
  offset-adjusted target exposure was 81.58 ms. This is a sampling
  displacement, not a bound on clock synchronization. The task asks about
  nominal log positions, never the instantaneous mechanical state in a
  blurred transition.
- Source images are resized by area averaging to 270 × 480 and cropped to
  columns 24 through 235 and rows 160 through 351. A fixed color mask,
  morphological opening and erosion retain part of the hand luminance.
  The result is grayscale with a black background. It can contain pieces
  of clothing and holes in the fingers. No faces, audio, frame counters,
  source IDs, turn timestamps, orientation quaternions or metadata labels
  are provided. Each clip occupies one independently seekable GOP.

## Reconstruction from the two challenge files

1. Measure the absolute luminance difference over one and three frames
   for the whole field and four quadrants. Center the temporal stencil
   so reversing a clip reverses its feature sequence. Smooth, center and
   scale each of the ten signals.
2. Build a response basis for each candidate chronological interval.
   Relative layer changes, repeats at short lags and direction flips
   affect grip adjustments even when the camera-facing side changes.
   Spread 36 context channels over five lags in units of turns.
3. Try both polarities of individual motion cues to initialize distinct
   signed permutations. Each associates 28 log intervals with 28 clips.
   Two playback directions compete for the same clip. For each hypothesis
   form the cross-covariance of its whitened design with the observed
   motion. Seek agreement between the response matrices of different
   intervals. The objective is the squared norm of their sum minus the
   sum of their squared norms, so a fragment gains nothing for agreeing
   with itself. Iteratively maximize a linear lower bound by bipartite
   assignment, then test all two-interval swaps and sign choices among
   the strongest starts.
4. Use the winning signed links to select the last nominal state in
   playback order, and report the three stickers at U/R/F in that state.

## Uniqueness and sensitivity

The player model is learned jointly. Its nonlinear search is a constructive
solution and does not claim an exhaustive global bound. A second,
conditional test makes the remaining discrimination measurable. Remove both
clips of one inferred solve, fit ridge regression on the other thirteen
and predict motion for each interval of the removed solve. Repeat for all
solves. Compare each prediction to every clip in both directions, using
the same one-to-one constraint. The resulting fixed score matrix has a
unique optimum. To bound the runner-up, forbid each chosen signed edge in
turn and resolve exactly. Every different map omits at least one such edge.

For penalty 0.30, optimizing each row independently gives 21/28 correct
links and reuses clips. Enforcing the bijection gives all 28. At all five
penalties the blind joint fit and the subsequent assignment give the
same 28 signed links, corner states and exact answer. The schedule and
answer were frozen before model evaluation. The held-out check is
conditional on the inferred associations of the other solves and uses
the same recordings. It is not a test of generalization to new players.

| Penalty | Total held-out score | Gap to best different signed map |
| --- | ---: | ---: |
| 0.12 | 8.919205 | 0.043063 |
| 0.23 | 8.934345 | 0.050746 |
| 0.30 | 8.924614 | 0.054092 |
| 0.50 | 8.867507 | 0.042379 |
| 0.70 | 8.794881 | 0.025007 |

A solver with the text and recorder alone can calculate every possible
sticker triple, but the log order has no relationship to playback order.
Under independent uniform shuffles and reversals the chance of guessing
the entire signed map is 1 / (28! × 2^28). Repeated colors do not merge
answers because source, interval and direction are scored too. The three
legal no-video baselines in `text_only.py` replay the supplied logs and
all score zero.

## Frontier trials

Two independent Codex CLI sessions with GPT-6.3 Astra at xhigh reasoning
effort each returned a valid answer with reward 0. The first took
1,267.91 s and the second 1,168.58 s. Both finished normally within the
7,200 s limit. Both matched all 28 logs and intervals. Both reversed
only the sign of clip 23 relative to the key. They returned 27/28
complete rows and 136/140 integers correctly. With their own signed
choices, the sticker replay is correct for every single row in both
runs. Thus one visual direction error accounts for all four wrong
integers in each run.

The two tool workspaces were new and isolated. The model received
the same instruction and only `input.mp4` and `recorder.json`. The tool
sandbox denied network and access to the authoring workspace. Web
search, memory and subagents were disabled. No corrections were supplied.
The final submissions and run summaries with input and output hashes
are in `frontier/`. Re-run `audit.py` to compare them with the reference.

Codex (GPT-6) assisted with task design, source analysis, code,
verification and documentation. The two frontier runs were separate
from this preparation.

The two possible readings of clip 23 have a particularly small but
reproducible difference. Source indices 3603 down to 517 come from the
early interval of log 5. There are 78 turns, so playback ends at nominal
state 2. Forward playback would end at state 37. The forward and reverse
motion scores on the excluded-log test are 0.074271 and 0.128874. This is
a difficult local match. Its assigned edge ranks seventh out of the 56
signed candidates for this interval, making a joint comparison important.

As a post hoc direction check, keep the inferred correspondences fixed
and omit the entire target solve. Additionally exclude every subset of
zero through three other solves before fitting. All 378 such fits favor
reverse playback for clip 23. The smallest score separation is 0.010913.
These highly overlapping fits are sensitivity checks.

A separate diagnostic uses ten other recordings from the same player,
with their real pairings. For penalty 0.30, it recovers 23/28 full links
and 28/28 directions given the correct pairings. The direction margin on
clip 23 is 0.020149. A smaller six-record subset gets 20 full links and
27 directions and slightly favors the wrong direction on that clip.
These extra data are restricted to the optional author-side analysis.
The player, cube and camera family are shared. Results should not be
generalized beyond the supplied evidence.

## Grading audit

The original runs used a strict integer-table comparison. Their original
score records and answer files are unchanged. The submission grader also
checks the bijection between clips and signed log intervals and rejects
physically impossible or reflected corners. Each entry carries the
signed clip index and the ordered U, R and F colors. Equality of the
inverted maps is equivalent to exact equality of all 140 integers.
The question, input files and reference answer remain unchanged.
Both answers are valid physical assignments and score zero under both
graders. See `grading.json` for both hashes. The replay in `check.py`
also changes the sign, interval, chirality and cyclic orientation on
each of the 28 clips individually.

## Reproduction

From the task root with Python 3.11 or later, NumPy, SciPy and OpenCV,
run the following. The first four commands use only files included here.

```sh
python3 authoring/check.py
python3 authoring/stability.py environment/assets tests/gt.json
python3 authoring/direction.py
python3 authoring/audit.py
python3 authoring/verify.py /path/to/cubed-data-v1
python3 authoring/verify.py /path/to/cubed-data-v1 --render /tmp/rebuilt.mp4
python3 authoring/controls.py /path/to/cubed-data-v1
```

The last three commands are optional source audits. They expect the
pinned snapshot with LFS files materialized. The first source audit
needs only the manifest, session logs and scrambles. The render checks
source hashes and pre-mask pixel hashes before encoding. Byte-identical
re-encoding was verified with OpenCV 5.1.0 and FFmpeg 8.0.1. Decoder
rounding or encoder builds may affect byte identities on other machines.
The controls audit needs the ten extra recordings listed in the manifest.
