# Pine disc measurement notes

## Provenance

[UruDendro, release 15110647](https://doi.org/10.5281/zenodo.15110647)
provides real cross sections of loblolly pine and manual delineations.
See [NOTICE](../NOTICE) for attribution and CC BY 4.0 terms.

- The single RGB scan is the unmodified `images_no_background/images/L02b.png`
  member of `images_no_background.zip`. It is 1842 by 1842, with no faces,
  marker graphics or text metadata added. The pith used here is (912, 906)
  in (x, y) coordinates. The supplied values are in image pixels.
- `contours.json` is a reviewer-only subset of `ring_annotations.zip`,
  taken from `ring_annotations/L02b-{M,S,V}.json`. These are three
  individual tracings. The dataset's average contour was excluded from
  the reference. No scoring annotations are included in the Docker image.
- The four probes were chosen inside distinct growth bands. During
  development we screened for agreement, clearance from the traced edges
  and separation of the measured areas. We picked this disc after observing
  failures of automatic delineation on the original, order-only task.
  These results describe one selected instance.

## Reproducing the labels

Run `python3 authoring/rebuild.py` from the task directory. To check the
selected polygons value for value against the original annotations, also
pass `--archive /path/to/ring_annotations.zip`. The optional `--write`
flag regenerates the verifier reference. The original ZIP has Zenodo
checksum `md5:2bec39a5cae0c7dc110cd59dc363271e`.

Sort each annotator's rings by enclosed area, because their names and
numbering conventions differ. Select the two successive boundaries
bracketing each probe. Use polygon areas from the shoelace formula.
For each selected outline, intersect the full pith–probe line with each
edge and require exactly one crossing on each side. A half-open crossing
rule avoids counting a vertex twice. The positive-direction crossings
confirm the label and the two opposite crossings give the midpoint.

| Probe | Whole-band area across annotations (px²) | Opposite midpoint (px) | Accepted integers |
| --- | ---: | ---: | ---: |
| A | 222080–224768 | 570.49–573.55 | 564–580 |
| B | 180218–184948 | 666.60–669.70 | 660–676 |
| C | 97780–102761 | 301.94–305.00 | 296–311 |
| D | 146681–148958 | 438.15–441.46 | 432–448 |

The ranges of areas are disjoint, fixing a unique order. For midpoints
m from the three tracings the integer interval is
[ceil(max(m) − 10), floor(min(m) + 10)]. No displayed rounded value
enters this calculation. Every accepted integer lies inside the band in
all three tracings. Each annotator's own rounded midpoints pass the
intersection rule. These are measurements from the dataset, not three
independent attempts at solving the benchmark.

## Pixel-only oracle

Run `python3 authoring/regression.py` with the environment dependencies
installed. It exercises the shell entry points in a fresh workspace and
checks that permuting the labels moves the oracle predictions with them.

The oracle reads only the image and the public coordinates. It unwraps
the green channel about the pith and normalizes the radial gradient by
local contrast. For area it follows pairs of candidate peaks on 720 rays,
with transition and width penalties to limit switching between rings.
Integrating squared outer minus squared inner radius yields the area.
For the opposite measurement it uses 360 rays and stronger angular
smoothing. It tracks each edge separately, closes the path at the probe,
then averages the two radii half a turn away.

The two passes are tuned to this fixed scan. Either pass alone can drift
to a neighbouring boundary. A correct area ranking alone does not show
that the same growth band was followed through the stain. No manual
traces, precomputed predictions or target radii are read by the oracle.

## Difficulty checks

The simple coordinate-only baseline ranks by distance to the pith and
copies that distance to the opposite side. It misses the order and all
four locations. For a specified null model drawing a uniform permutation
and four independent uniform integers in [0, 1841], the chance of full
credit is 17 × 17 × 16 × 17 / (24 × 1842⁴), about 2.85 × 10⁻¹⁰.
This calculation is not a bound on an informed solver.

Using [CS-TRD](https://github.com/hmarichal93/cstrd/tree/7f167deaac86058c283b579befb9d080570e13fe)
with the supplied pith and 360 rays, we paired consecutive complete
outlines around each probe, compared polygon areas and intersected those
outlines with the opposite rays. No external annotations were supplied
to the detector.

| Input size | Sigma | Order | Radii A, B, C, D in px | Correct radii |
|---:|---:|---|---|---:|
| 1000 | 3 | BCAD | 635, 668, 272, 395 | 1 |
| 1500 | 3 | CADB | 570, 657, 330, 394 | 1 |
| 1500 | 2 | ACBD | 634, 653, 251, 401 | 0 |
| 1900 | 3 | CBAD | 569, 666, 277, 299 | 2 |

These are development checks. In an earlier search over 33 separate-edge
and 15 paired-edge settings, six got the order right and none got all
four positions with it. Subsequent work combined two estimators to
obtain the successful oracle above. The experiments are correlated.

For visual inspection, run `python3 authoring/preview.py /tmp/check-rings --annotator M`
with Pillow installed. Repeat with S or V. Red marks the original probe,
white the pith, green the midpoint on the opposite ray, and the two lines
trace the individual inner and outer boundaries.
## Blind image trials

Run `python3 authoring/replay.py` to verify the input hashes and rescore
the saved final answer text through the same shell verifier. The script
also evaluates the coordinate-only guess. It makes no inference requests.

These were two separate, single-turn image tests run locally through
Claude Code CLI 2.1.341 and DeepSeek Harness 0.3.0-rc.5 (ACP). Each
started in an empty directory with a fresh conversation, high effort
requested, and no execution, file or web tools. Each user message
contained the exact instruction text, the delivery note in
`trials.json`, the path and contents of probes.json, and the original
scan as a PNG attachment. The clients handle image preprocessing.
The model IDs are those reported by the respective services or clients.

| Model | Order | Radii A, B, C, D | Correct locations | Reward |
|---|---|---|---:|---:|
| Claude Opus 5.6 | ADCB | 622, 629, 299, 399 | 1/4 | 0 |
| DeepSeek V4.1 Flash | CDAB | 618, 657, 245, 463 | 0/4 | 0 |

Both final answers were valid JSON. Opus recovered C's opposite
midpoint but reversed several area comparisons. DeepSeek interchanged
the two largest bands and missed C's opposite midpoint by more than
55 pixels. This is consistent with difficulty tracing the same band
across the pith. The answers alone do not establish the cause.

These trials measure direct visual estimation. Tool-enabled agents
can do better, as the executable pixel-based oracle illustrates.
Earlier authentication errors, timeouts and incomplete runs (including
Sonnet) are excluded. Only the two completed responses are scored.
