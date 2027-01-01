# Tracking one process through adjacent tissue sections

The question is whether a profile in the middle section continues into a particular labeled region at each end. A wrong assignment at one membrane can send a trace along a neighboring process for the rest of the stack.

## A census defined by the expert volume

The three 512 × 512 fields start at (x, y, z) = (0, 0, 0), (256, 256, 40) and (512, 512, 81) in the training volume. They have disjoint section ranges. Keep every nonzero expert instance satisfying all of the following conditions.

- It appears on every section without touching the crop boundary.
- It forms one four-connected component per plane, with a maximum Euclidean distance to background of at least five pixels on every plane.
- Adjacent annotated profiles share at least one pixel.

Mark the first maximum of the distance transform in row-major order in section 09. Each endpoint uses its own random bijection onto a subset of nonzero 16-bit labels. Each answer comes from the original instance at the marked position. The sampling function in `build.py` takes only the annotation slab as input.

## Image-only controls

`control.py` compares reading both maps at the middle coordinates with following each point for nine sections in each direction. The latter reuses the five optical flow settings from the previous version and votes independently at each end. A row counts only if both endpoints agree with the source.

| Field | All eligible profiles | Fixed position | Flow vote |
|---|---:|---:|---:|
| Northwest | 27 | 4 | 20 |
| Center | 30 | 4 | 25 |
| Southeast | 16 | 5 | 11 |
| Total | 73 | 13 | 56 |

All 17 profiles missed by the flow vote remain in the task. The oracle uses the recorded expert identities.

## Inspect the evidence

Using the task dependencies, run the commands below from the task root with the original training TIFFs. The audit reconstructs every raw section, landmark, endpoint map and answer in a temporary directory. It independently checks each of the 146 endpoint masks for pixel equality with the indicated source instance. The offline HTML viewer shows the 19 sections in fixed coordinates for each point. Toggle the turquoise contours to inspect the membranes underneath. Orange marks the query.

```sh
python authoring/audit.py train-input.tif train-labels.tif neurites.html
python authoring/control.py
```

## Credit


Ignacio Arganda-Carreras, H. Sebastian Seung, Ashwin Vishwanathan, Daniel R. Berger, *SNEMI3D: 3D Segmentation of neurites in EM images*, [Zenodo DOI 10.5281/zenodo.7142003](https://doi.org/10.5281/zenodo.7142003), [official challenge](https://snemi3d.grand-challenge.org/snemi3d/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mouse cortex image data were created by Lichtman Lab collaborators and manually annotated by Daniel R. Berger. Recommended biological paper: Kasthuri et al., *Saturated Reconstruction of a Volume of Neocortex*, Cell 162(3), 648–661 (2015), DOI 10.1016/j.cell.2015.06.054. Changes: lossless pixel crops, PNG encoding, independently remapped original endpoint IDs, expert-annotated landmark/identity queries. The full dense annotations remain outside agent context. No endorsement implied. Strict zero-face, no audio.
