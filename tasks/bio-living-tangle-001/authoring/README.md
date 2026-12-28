# Living tangles | author notes

## Solvability reason

Track the image patches around each mark in both directions from frame 05 through frames 00–10, checking the return displacement before using a patch. Follow the dark ridge from both ends of a proposed connection, using motion, tangent continuity at crossings and agreement across distinct frames to reject false joins. A separate reconstruction uses local optical flow and the medial graph at four contrast levels, and requires visible separation for nearby marks left single. Exhaustive enumeration under each of two relaxed evidence rules leaves one partition per clip, which agrees with a separate projection onto the published manual centerlines, so the discrete identities can be graded exactly.

## Scope and provenance

D03 Life Sciences & Agri-Food, II. Hyper-Capacity, ordered multi-image input. The primary challenge is resolving the ownership of many indistinguishable moving strands which overlap in projection. A probe is a location inside a body, and two probes on that body may be separated by multiple contacts. Individual bodies may also have only one mark or no marks.

The materials are from Alonso and Kirkegaard, [experimental archive](https://zenodo.org/records/8093305), CC BY 4.0. See the [publication](https://doi.org/10.1038/s42003-023-05098-1) and [attribution and license](../NOTICE). Only `labeled_data.zip` was used. There are no synthetic frames, generated images, model predictions or recovered head/tail labels. The reference is the research group's manual delineation of each individual at frame 05. There is no claim of a separate physical identity sensor or of hand annotation at every time step.

[sections.json](sections.json) identifies the unmodified source frames for each renamed clip. The 36 crops cover 22 recording/time combinations from 4 recordings, so they are not 36 independent experiments. The original publication addresses dense spline detection. Here the output is a partition of sparse marks into pairs and singletons. In `bio-cell-tracking-001` and [PR 317](https://github.com/vision-last-exam/vision-last-exam/pull/317), the solver follows known individuals through time. [PR 345](https://github.com/vision-last-exam/vision-last-exam/pull/345) asks for vessel roots and path lengths from fundus photographs. In Living tangles, the solver uses motion before and after a contact to decide how many different individuals the marks represent at a single instant.

## Construction and exclusions

The source archive has 178 sections with 1,474 polylines. The initial pool contains 43 sections with at least 10 annotated individuals and at least six marked individuals. Marks were sampled near opposite ends of a 19–40 px polyline at fractions 10/120 through 39/120 from each end. Rounding was limited to 0.55 px. The resulting chord is at most 40 × 100/120 + 1.1 < 36 px. The bound is a property of the sampling protocol. It does not estimate the full length of a worm.

Each location had to be locally dark, close to the chosen centerline and away from every other annotated centerline. The independently recomputed maximum distance to its owner was 0.513 px. The minimum distance to any other annotated polyline exceeded 3.50 px. The longest retained chord was 23.346 px or less. The original point memberships determined the targets. Points on a rejected pair were removed together, never reassigned as singles.

| Outcome | Marks |
| --- | ---: |
| Insufficient multi-frame support | 254 |
| Competing continuation involving another pair | 120 |
| Nearby singles without certified separation | 46 |
| Single competing with a retained pair | 13 |
| Otherwise eligible in a section with fewer than two resolved pairs | 25 |
| Retained | 309 |

Seven sections were excluded. The section order and local mark IDs were shuffled before the final replay. The runtime contains just 396 original grayscale PNGs plus the coordinates. No source names, frame annotations, ordering keys or verification evidence are copied into the workspace.

## What establishes uniqueness

The two detectors use different motion estimators and connection tests. Both participated in screening. The replay establishes input-only reproducibility on this selected set. It is not a held-out estimate of performance on arbitrary microscopy sequences.

1. The reciprocal tracer tests five spatial scales and curvature costs. At least three must support a link. The second detector tracks with iterative Lucas–Kanade flow and checks skeletons at four intensity cutoffs. At least two must show an unbranched chain or a crossing with a clear tangent advantage. Motion estimates are checked by following them back.
2. Each of the 121 accepted links has support in at least two distinct frames **per method**, at least one shared frame with positions within 2.25 px, and no contradictory separation. The stringent and permissive settings vary the return-error limit from 1.88 to 2.12 px, the reciprocal threshold from 0.65 to 0.55 and the skeleton distance from 1.65 to 1.85 px. No alternative link receives repeated support from either detector even at the permissive settings.
3. Of 1,326 unordered comparisons, 843 exceed the stated bound. Among the other 483, 220 show a reliable separation, 142 more lack repeated support, and 121 remain. Of 55 comparisons between singletons, 48 exceed the span and the remaining seven have at least two separated frames. Different visible foreground components must agree at two or more of the three lower cutoffs for a separation to count.
4. [partitions.py](partitions.py) branches on every unused mark. It can stand alone or join any admissible unused partner. There is no forced link, target pair count or objective function. A single permissive separation suffices to allow two nearby singletons. A stringent separation rules out a link. One audit allows link support in any two frames, even from different detectors. A second allows one observation per detector, even in the same frame. Each yields exactly one complete partition for each of the 36 clips. This is a finite uniqueness check under the stated image-evidence tests. It cannot prove every physically conceivable occlusion history impossible.

[certificate.json](certificate.json) records frame numbers and partition counts. For example, C10 P01–P08 has stringent ridge support in 04 and 06 and medial support in 03 and 04. Neither method confirms the pair in 05. Discarding the repeated-evidence requirement and accepting a single detection from either method admits several partitions in C01, C02, C11, C25 and C32. This weaker control is intentionally outside the prompt's multiple-frame condition.

## Checks against shortcuts

| Procedure | Entirely correct clips out of 36 | Full score |
| --- | ---: | ---: |
| All marks single | 0 | 0 |
| Mutual nearest marks within span | 10 | 0 |
| Frame 05 only, reciprocal tracer | 26 | 0 |
| Frame 05 only, medial graph | 25 | 0 |
| All frames, reciprocal tracer | 36 | 1 |
| All frames, medial graph | 36 | 1 |

For C13 alone, branching on a single or any unused mate within 36 px yields 35,976 partitions using the coordinates alone. Uniform guessing over those admissible partitions gives at most 1/35,976 for the full task. This calculation makes no independence assumption across clips. It does not bound the success of informed heuristics.

At frame 05, 41 positive links lack an unbranched medial path at two or more cutoffs. Thirteen lack stringent support from at least one method and five lack it from both. No controlled study of human performance was conducted.

### Two checks a reviewer can reproduce

1. **Equal distances, different individuals.** In C07 and C36, compare P04 with P07. The displacements are (3, 19) and (−9, 17) pixels, respectively. Both have squared length 370. In C07 the same body connects the two marks, with both methods supporting the connection in frames 05 and 06. In C36 they are single marks on two different animals, with visible separation in frames 03–06. The local point IDs are shuffled independently in each clip.
2. **Evidence on opposite sides of the query frame.** For C15 P03–P05 the two methods agree in frames 01–04. For C33 P04–P05 they agree in frames 06–08. Neither method confirms either link in frame 05. These examples show why a reviewer should look in both time directions. The per-frame results are under `details` in [certificate.json](certificate.json).

## Offline reproduction

Use Python 3.11 without optimization. The source check uses only the standard library. The full audit also uses NumPy, SciPy, Pillow and scikit-image. The local audit used versions 1.24.2, 1.14.0, 10.2.0 and 0.20.0 respectively. The task image needs only the dependencies of the reciprocal tracer.

Run from the task root. Supply a new output directory outside the task.

```bash
python -I -B authoring/verify_source.py /path/to/labeled_data.zip
python -I -B authoring/audit.py environment/assets /path/to/new-directory
```

The first command verifies the bytes of every image and reconstructs memberships from the nearest segments of the original polylines before comparing them with the grading reference. The second reads only the task inputs and the analysis code. It emits a new partition and certificate. Compare those JSON values with `tests/gt.json` and `authoring/certificate.json` after the run.

## Frontier self-evaluation and AI assistance

GPT-6.3 Astra (xhigh) solved all 36 clips in an airgapped task container. See the [run summary](astra-xhigh/README.md) and [verifier report](astra-xhigh/report.json). Codex assisted with task design, implementation, reference solution development, verification, experimental analysis and documentation. The source images and manual centerlines come from the cited dataset.
