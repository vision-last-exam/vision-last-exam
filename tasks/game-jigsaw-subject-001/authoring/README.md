# Hidden subjects in four jigsaw paintings

## Frontier self-evaluation on the submitted task (§2.2)

**One of two code-enabled visual runs failed.** On the same four-image prompt, `gpt-6.2-sol` high answered A–C correctly but chose sheep for D (3/4, reward 0). The [recorded second view at 9 s](https://dangeng.github.io/visual_anagrams/static/videos/jigsaw/00.mp4#t=9) says puppy, which maps to dog. The other visual run, `gpt-6.3-astra` high, passed (4/4, reward 1). These results were both recorded in the original submission.

Each trial used a fresh Codex CLI 0.166.0 session with code execution and image inspection enabled in an airgapped Docker workspace, network mode none and web_search=0. The no-image row is a leakage control. The four passing single-image trials below were a separate earlier experiment.

### Submitted 48-name prompt

| Run | A | B | C | D | Hits | Reward | Run / show calls | Seconds |
|---|---|---|---|---|---:|---:|---:|---:|
| gpt-6.3-astra high | rabbit | Marilyn Monroe | Albert Einstein | dog | 4/4 | 1 | 9 / 6 | 117.1 |
| gpt-6.2-sol high | rabbit | Marilyn Monroe | Albert Einstein | sheep | 3/4 | 0 | 30 / 15 | 225.5 |
| gpt-6.2-sol high, no images | Albert Einstein | lion | Marilyn Monroe | elephant | 0/4 | 0 | 1 / 0 | 15.7 |

### Failure analysis and replay

The solver has to distinguish a complete depicted subject from a second one assembled across cell boundaries. In D the dark eye, nose and muzzle are separated in the first view. Approximating interlocking pieces with squares can move fragments of those contours across the cut. Sol inspected candidate reconstructions and returned a valid but incorrect species. Its answer alone cannot tell us whether the mistake was geometric or semantic. With only one run per model and one shared transform, neither the pass nor the failure estimates a general success rate.

The following replays the recorded Sol submission from the task root against the unchanged verifier. It checks the grade independently of the hosted inference service.

```sh
ws=$(mktemp -d)
log=$(mktemp -d)
printf '%s\n' '{"A":"rabbit","B":"Marilyn Monroe","C":"Albert Einstein","D":"sheep"}' > "$ws/answer.json"
VLE_WORKSPACE_DIR="$ws" VLE_LOG_DIR="$log" bash tests/test.sh
cat "$log/report.json"
```

## Solvability reason

Each source is already a coherent painting, but contours in its interior and edge cells can join into a different subject after rotation. The four boards share one placement rule, so candidate joins can be checked against all four paintings while rejecting any contact that preserves the same two original sides. The source-only audit below finds a single minimum of a specified boundary cost up to global rotation and independently matches the recorded motion. The solver reads the resulting upright subjects against the shared vocabulary, and the four archived reveal captions determine the scored names.

## Ground truth provenance

These are published Visual Anagrams examples by Daniel Geng, Inbum Park and Andrew Owens (CVPR 2024). We selected four recognizable examples sharing a transformation before the source-only search and frontier trials. The images were not sampled at random. The [gallery](https://dangeng.github.io/visual_anagrams/jigsaw.html) pairs each numeric source PNG with a same-number MP4. **Inspect the bottom caption of the full 1536 × 1536 frame at 9 seconds**, outside the central painting. The filenames alone do not supply the labels.

| File | Author video | At 0 s | Caption at 9 s | Scored name | RGB MAE at 9 s |
|---|---|---|---|---|---:|
| A | [13](https://dangeng.github.io/visual_anagrams/static/videos/jigsaw/13.mp4#t=9) | duck | a watercolor of a rabbit | rabbit | 2.3084 |
| B | [19](https://dangeng.github.io/visual_anagrams/static/videos/jigsaw/19.mp4#t=9) | houseplants | an oil painting of marilyn monroe | Marilyn Monroe | 2.4132 |
| C | [04](https://dangeng.github.io/visual_anagrams/static/videos/jigsaw/04.mp4#t=9) | Marilyn Monroe | a watercolor of albert einstein | Albert Einstein | 2.5132 |
| D | [00](https://dangeng.github.io/visual_anagrams/static/videos/jigsaw/00.mp4#t=9) | kitten | a watercolor of a puppy | dog | 1.9551 |

D follows the age-independent animal rule. The vocabulary contains dog and no puppy entry. C's visible portrait is the starting subject. B's second view depicts the same individual as C's first view. Neither the source captions nor the animations are in the solver environment.

### Reproduce from the public records

From this task directory, use Python 3 with NumPy, Pillow and imageio-ffmpeg. Only the author downloads need network access. The upstream revision pins both the source artwork and the complete reveal animations.

```sh
set -eu
d=$(mktemp -d)
base=https://raw.githubusercontent.com/dangeng/visual_anagrams/5bcd2be5e90f285f70c8a22571b39ff9650ede0f/static
for pair in A-13 B-19 C-04 D-00; do
    letter=${pair%-*}
    id=${pair#*-}
    curl -fsSL "$base/images/jigsaw/$id.png" -o "$d/$letter.png"
    cmp "$d/$letter.png" "environment/assets/$letter.png"
    curl -fsSL "$base/videos/jigsaw/$id.mp4" -o "$d/$id.mp4"
done
python3 -I -B authoring/verify.py "$d"
python3 -I -B authoring/verify.py --search
```

The first check pins eight SHA-256 digests, checks that only four clean RGB PNGs are in the input folder, verifies the vocabulary and checks the answer key against transcribed caption subjects. The script does not perform OCR. Review the caption transcription in the original recordings. The script applies the recorded moves, checks the physical join constraint, exact silhouette fit and full pixel coverage, and compares each board with the 1024 × 1024 central crop at 0 and 9 seconds. The diagnostic limit of 4 RGB levels accounts for video compression and has no role in scoring.

The hidden template uses the upstream corner, inner and first edge masks. A 256 px translation of the first edge fills the single-pixel omission in the upstream second edge before generating each orientation. The moves record destinations and counterclockwise turns in source row-major order. See NOTICE for credits and licenses.

## Source-only search and its limitations

The second command computes its candidates from the four PNGs alone. It approximates interlocking pieces by 256 px square cells, compares RGB values across all 24 internal boundaries, and sums absolute differences across images. Global rotation preserves the score, so the search fixes the first corner and tests 5,806,080 rotational classes. For each edge assignment, the corner and center choices contribute independent cost terms, allowing exact minimization. The recorded motion is consulted only after minimization to check the result.

The no-retained-join condition was identified during author analysis of the recorded motion and is stated in the submitted prompt. Without it, 63,752 rotation classes have lower cost than the reference. With it, 134,131 classes remain. The best and next-best joint scores are 2,246,612 and 2,349,168. Turning the winner 90° counterclockwise reproduces all recorded moves. Allowing independent turns of the four center squares yields the same two best scores. Each single image also recovers the same winner in the restricted search. Joint evidence improves the separation but is not necessary on these samples.

This establishes a unique optimum under this cost, not a proof that no other painting can look meaningful. The task grades the authors' recorded second views, not arbitrary alternative artworks or the exact permutation. The search is a concrete geometry shortcut, and naming the resulting images still requires recognition. Code-enabled models can exploit both steps. Generalization to other permutations and resistance to prior exposure to the public gallery remain untested.

## Evaluation protocol and controls

The examples are a single puzzle family with one shared transform. The visible source labels are not the targets. All 48 names are available to every key, repetitions are permitted, and uniform independent guessing has probability 1/48^4 = 1/5,308,416. The order was shuffled using Python Random(20270101) from the original 20-person and 28-animal lists. There are no non-image sidecars in the workspace.

Codex CLI 0.166.0 ran each joint trial in a new ephemeral session with high reasoning effort, web search disabled (web_search=0), host shell and memories disabled, and code execution enabled through two local tools for shell commands and image inspection. The hosted inference service was separate from an airgapped Docker workspace (network none, loopback only, no host mounts, 4 CPUs, 8 GiB). The solver received the task text and the four input images as attachments and workspace files. The zero-image control received the same question, an instruction to guess without images and an empty workspace. Only the submitted JSON was graded, after each session ended.

The SHA-256 of the submitted instruction is `790bd66e36d4fff530499351e68a2d41e39b40541b8ccc6833b3a4ae74b7ea33`. In row order, the session SHA-256 prefixes are `73bcca94ae728ab5`, `6f7d711a3de2b6a5`, `256aca9626b407af`.

### Earlier joint prompt without a vocabulary

With the join constraint but open names, gpt-6.2-sol high gave rabbit, Marilyn Monroe, Albert Einstein and dog (4/4, reward 1). The corresponding no-image control gave Albert Einstein, Marilyn Monroe, lion and tiger (1/4, reward 0). Both used the same isolated code-enabled protocol in fresh sessions. The difference between the two Sol visual runs does not establish an effect of providing the vocabulary.

## Reviewer checks

- Inspect the four complete recordings before cropping. Confirm each caption, the age convention for D and the two distinct portraits in B and C.
- Check the separation between the solver workspace and the author-only motion, masks and provenance. The reference oracle simply writes the recorded labels.
- Compare solving by visual recognition of fragments with reconstructing a common arrangement. Four correct names do not prove a model reconstructed every piece.
- Review the public-video exception for the visible synthetic portrait in C. Its features are part of the puzzle. The inputs are paintings published alongside the videos, not recordings of private people.

## Earlier single-image ablation

These historical trials used an earlier, open-answer prompt without the additional join constraint. They are reported separately from the final four-image evaluation.

GPT-6.3 Astra (`gpt-6.3-astra`, high), Codex CLI 0.166.0. Each row used
a fresh ephemeral session and a new Docker container, 4 CPUs, 8 GiB,
no host mounts, network mode none. The hosted model received the images
as attachments and could run shell commands and view files inside its own
container. Host shell, web search, memory and subagents were disabled.
No author files, examples, grading feedback or other trials were provided.
Each of the four cases was scored once. The images share a transformation,
so these results cover four paintings but only one underlying motion.
Initial setup sessions with unavailable tool access produced no submission
and were excluded before grading. Counts include attempted commands and
image inspections. Elapsed time includes inference and tool overhead.

This is the single-image variant requested for the blind test. Each
model saw only one image named `source.png`. It received no information
about a shared transformation across paintings. For each local answer
the verifier used its original parser, label normalization and scoring
function, restricted to that one item under key A. The names were subsequently checked against the full video captions.

| Case | Submitted name | Reference | Reward | Run / show calls | Seconds |
|---|---|---|---:|---:|---:|
| A | "rabbit" | rabbit | 1 | 14 / 30 | 173.2 |
| B | "Marilyn Monroe" | Marilyn Monroe | 1 | 18 / 12 | 264.3 |
| C | "Albert Einstein" | Albert Einstein | 1 | 39 / 41 | 546.2 |
| D | "dog" | dog | 1 | 15 / 14 | 155.6 |

The model passed 4/4 trials with no web searches.
