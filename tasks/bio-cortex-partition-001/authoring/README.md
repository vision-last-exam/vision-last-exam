# Serial reconstruction in mouse cortex

## Solvability reason

The probes in s02 and s38 lie inside distinct profiles. Trace each membrane using its contours, enclosed organelles and neighboring profiles, checking for splits and joins as the section changes. Across the missing view use s01, s02, s04 and s05. In the expert reconstruction, all 111 groups retain an in-volume path with at least five pixels of in-plane clearance when index 3 is omitted and matching cores in s02 and s04 are joined at shared pixel coordinates.

## Repeat and gap

The source images at zero-based indices 33 and 34 (s03 and s04) show the same section with slight differences in alignment and intensity. There is no distinct intermediate view after s02. The task preserves the source file indices and the expert annotations. The check above skips index 3 only for the additional connectivity test. It does not change the key or the reference solution.

Codex inspected crops around all 126 s02 probes using optical-flow suggestions. It recorded the proposed s04 points before comparing them with cached expert contours. Of these points, 123 fell inside the corresponding process. Probe 18 required a wider view. For 147 and 166, reference overlays were needed to confirm the shaft beyond the receding tip near (140, 530) and (670, 817), respectively.

The [probe table](gap-check.tsv) separates the first s04 prediction from a later check using the expert labels. `initial_label_hit` measures only local point placement. The coordinates `shared_x` and `shared_y` identify a pixel shared by the probe's s02 core and a same-process s04 core with a path to s38. These checks used the stored expert annotations for the selected processes.

Compare these fields on s01, s02, s04 and s05 using zero-based (x, y) coordinates.

- **15 and 50.** From 50 at (589, 347), follow the narrow profile upward along the right edge of the pale compartment. Near (602, 239) its upper end overlaps a downward extension of 15 in s04. The lower end shrinks to a short remnant.
- **76 and 109.** Two profiles near the right edge of s02 form one diagonal profile in s04 and s05. Compare (921, 346) and (997, 485) in the same field.
- **108 and its neighbor.** Near (201, 621) the small profile moves down and left into a notch in the larger process. Only four pixels overlap after applying the five-pixel clearance criterion. Following the outline across neighboring views matters here.

To reproduce the connectivity check from the source archive, run this from the task directory with the dependencies in [Reproduction](#reproduction). The temporary volume omits index 3, so s38 moves to index 37. The original probe IDs and groups stay fixed.

```sh
python -B - /path/to/snemi.zip <<'PYTHON'
import json
import sys
from pathlib import Path

import numpy as np
from authoring.rebuild import clearance, components, interior, read_volume

images, labels = read_volume(Path(sys.argv[1]))
labels = np.delete(labels, 3, axis=0)
depth2 = np.stack([clearance(interior(layer)) for layer in labels])
cc = components(labels, depth2)
points = json.loads(Path("environment/assets/probes.json").read_text())
expected = json.loads(Path("tests/gt.json").read_text())["groups"]
found = {}
for i, (x, y, z) in enumerate(points, 1):
    component = int(cc[z - (z > 3), y, x])
    assert component != 0
    found.setdefault(component, []).append(i)
assert sorted(found.values()) == sorted(expected)
print(len(found), "groups preserved without s03")
PYTHON
```

## Source and selection

[SNEMI3D](https://doi.org/10.5281/zenodo.7142003) credits Daniel R. Berger with the manual delineations. The original training TIFFs supply both the grayscale EM sections and independently recorded expert IDs. The 41 image files correspond to zero-based source indices 30 through 70. The public PNGs preserve all intensities. The central task is to reconstruct the topology of packed cell processes from this registered stack. Motion tracking, static segmentation of the two query planes and one-to-one matching each miss an aspect of this problem.

Remove background, frame pixels and any pixel with a different four-neighbor ID. Use Euclidean distance to the excluded pixels on each section. Retain a core at distances of at least five pixels, about the thickness of one section. Join neighboring core pixels in three dimensions across shared faces only when source IDs agree. On each query plane place one probe at the deepest pixel of each connected core profile reaching nine pixels of clearance, breaking ties in raster order. Retain every component with probes on both planes. Shuffle all probes together and derive the key directly from the source IDs at their locations. No image score, model run or solver error enters selection.

There are 97 two-probe groups, seven triples, three groups of four, three of five and one of ten. Even with all multi-probe groups given, a uniform bijection among the remaining two sets of 97 probes would have a 1/97! chance of success. The coordinates alone put a correct counterpart first for 22 of 126 probes from section 2 and 24 of 126 from section 38. The median rank is six in either direction. The median projected distances to a nearest correct counterpart are 121 and 133 pixels.

## Expert reference and checks

The reference uses private local annotations. It is an expert oracle, not an automatic segmenter. Each binary interior plane in the solution has lost all process IDs. The 651 barriers each flag one pair of projected profiles that overlap in adjacent sections but lie on opposite sides of a membrane according to the expert. No positive associations or probe groups are stored in the solution. The oracle builds its graph from overlapping interiors, removes these false contacts and groups public probes by graph connectivity. It uses the probe list and the private annotations. It does not read the answer key or need to segment raw images again.

The separate audit compares every public image to its source and independently checks all paths by direct morphological erosion and 3D connected components per ID. To check registration against the raw signal, it measures darkness at the one-pixel inner expert contours of each process on sections reached by its core. The score is the difference between Gaussian smoothings at five and one pixels divided by section standard deviation. On 110 of 111 processes the true contour scores higher than all eight translations by ten pixels along one or both axes. The mean across processes is 0.263 at the true contour and negative at each shifted position. This is evidence for alignment, not a proof of each local link.

The exception, probes 86 and 125, is particularly easy to see. In s02, s10, s20, s30 and s38 the light oval near the lower right is surrounded by a thick black sheath. The expert traced the inner edge, so a shifted contour can sample more of the dark material. The review command below renders every raw section beside its expert contour in yellow, connected core in blue and probes in magenta. Choose probe 69 to examine the most highly branched assignment.

## Reproduction

Use Python 3.11 or newer, the packages pinned by the Dockerfile and tifffile (tested with 2026.12.12). Download [snemi.zip](https://zenodo.org/records/7142003/files/snemi.zip) into a separate working directory. Both programs check the archive SHA-256. Run from the task directory, replacing the archive path.

```sh
archive=/path/to/snemi.zip
out=$(mktemp -d)
python -B authoring/rebuild.py "$archive" "$out"
diff -qr environment/assets "$out/environment/assets"
diff -qr solution/interiors "$out/solution/interiors"
cmp solution/barriers.json "$out/solution/barriers.json"
cmp tests/gt.json "$out/tests/gt.json"
python -B authoring/audit.py "$archive" --probe 86 --output "$out/review"
```

## Related SNEMI3D tasks

This instance uses the full 1,024 × 1,024 field at zero-based source planes 30–70 inclusive. The two probe planes are 32 and 68. There are 42,991,616 input pixels. The following comparisons concern source voxels before any recoding.

| Related work | Shared source voxels | Difference in the decision |
| --- | ---: | --- |
| [#4](https://github.com/vision-last-exam/vision-last-exam/pull/4) | 19 × 512 × 512, about 11.59% of this volume | The central crop (planes 40–58) overlaps. Neither probe plane overlaps. #4 maps middle landmarks to two independently labelled endpoint profiles. Here both ends are unlabelled and all probe memberships have to be inferred jointly. |
| [#229](https://github.com/vision-last-exam/vision-last-exam/pull/229) | 1 × 640 × 640, about 0.95% | Only context plane 30 overlaps. #229 asks for one seeded correction on plane 11. This task includes processes with several marked profiles at either end. |
| [#300](https://github.com/vision-last-exam/vision-last-exam/pull/300) | 0 | Its ten sections are from planes 0–9. It requests island contours for three seeded processes with a mask overlap threshold. |

A one-to-one permutation cannot describe the 14 multi-probe groups. In particular the ten-probe component contains three sites on one query plane and seven on the other. Swapping any two endpoints of distinct processes changes the labelled partition even when the individual outlines are unchanged. The additional decision is which distant profiles share one connected volume, including links between probes on the same plane. All four tasks share the underlying source dataset. The maintainers decide novelty and attribution.

## Coordinate controls

A legal answer based on probe order alone joins the first 111 IDs to the next 111 and assigns the remaining 30 in order to those first 30 groups. It recovers 1 of 111 groups. A spatial alternative pairs the two planes by minimizing total Euclidean distance, retains the 111 shortest pairs and attaches each of the remaining 30 probes to the group with the closest opposite-plane anchor. It recovers 14 of 111 groups and 25 of 211 true links. Squared distance recovers 14 groups and 24 links. None of these controls passes.

## Optical flow controls

Run `python -B authoring/controls.py` in this task directory. Track each endpoint forward or backward through every intervening plane with pyramidal Lucas–Kanade flow. Use the mean of forward and reverse endpoint discrepancy as the cost in the spatial assignment above. Compare windows of 15, 31 and 63 pixels both directly and with two-pixel Gaussian smoothing. These six controls recover 10–28 complete groups and 25–45 true links out of 211. The strongest by complete groups has 135 false joins. Following local image displacement still leaves the branching and merging of profiles unresolved.

## Inspecting a proposed link

Run `python -B authoring/routes.py /path/to/snemi.zip /tmp/paths.json` to generate one set of witnesses. Each record is indexed by the smallest probe number in its group. The script independently labels planar cores and connects profiles only across a shared pixel in successive sections of the same expert process. A crossing [x, y, z] stays inside the eroded process at the same column x and row y in both s(z) and s(z+1). Trace between these crossing points inside each connected planar profile. The union of the paths from the first probe to the others contains 4,324 crossings across all groups.

Increasing the required in-plane clearance from five pixels to six, seven, eight and nine leaves 111, 92, 78, 60 and 45 entire groups connected, respectively. This stress test holds all probe locations fixed. A group that fails a stronger erosion contains a real narrow passage in the annotation and deserves closer inspection. The five-pixel rule used in construction did not change.
