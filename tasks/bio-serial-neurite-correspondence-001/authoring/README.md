# Serial-section neurite correspondence

Three true serial-section EM fields from independently expert-annotated mouse neocortex. Each field consists of 19 real consecutive sections, only the first and last supplied with independently relabeled instance maps. The task requires reconstructing 3D neurite identity across unannotated intermediate raw sections. Sixty landmarks at five intermediate depths plus 48 balanced same/different-neurite pairs are scored against original expert instance annotations. No synthetic motion, distortion, segmentation or generated detector values. This assesses individual neurite instance continuity, not synaptic connectivity.

## Ground truth and design

Source pixel pitch is 6×6 nm and section thickness is 30 nm. Source expert-labeled instance IDs are the objective truth; label values at each endpoint are independently anonymized. Query points have a physical interior margin of at least 6 native pixels (36 nm) from in-plane source instance boundaries, and their true instance appears at both endpoints. Pre-blind construction excludes trivial vertical pixel-projection cases: unchanged XY lookup is incorrect at one or both endpoint masks. It retains anatomically identifiable cases where an image-only correspondence ensemble agrees with the independent source labels, including disagreement of local propagation methods. Distinct neurites and spatially separated points across prescribed depths are selected. This ensures solvability and visual nontriviality, without changing the source truth or calibrating thresholds after blind evaluation.

All 120 endpoint identities and 48 structural relations must exactly match the source annotations. No arbitrary numerical precision threshold. Independent CPU reference: multiscale local optical correspondences through actual EM sections, two-direction propagation to the independently relabeled endpoint masks, robust cross-method voting and topology from predicted endpoint identities. The reference sees only input raw images and endpoint labels.

```bash
harbor trial start -p tasks/bio-serial-neurite-correspondence-001 -a oracle
```

Local reference/scorer:
```bash
python solution/reference.py --workspace environment/assets --output authoring/validation/local-replay-answer.json
python tests/evaluate.py --gt tests/gt.json --pred authoring/validation/local-replay-answer.json --reward authoring/validation/local-replay-reward.txt --report authoring/validation/local-replay-report.json
```

## Source and rights

Ignacio Arganda-Carreras, H. Sebastian Seung, Ashwin Vishwanathan, Daniel R. Berger, *SNEMI3D: 3D Segmentation of neurites in EM images*, [Zenodo DOI 10.5281/zenodo.7142003](https://doi.org/10.5281/zenodo.7142003), [official challenge](https://snemi3d.grand-challenge.org/snemi3d/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mouse cortex image data were created by Lichtman Lab collaborators and manually annotated by Daniel R. Berger. Recommended biological paper: Kasthuri et al., *Saturated Reconstruction of a Volume of Neocortex*, Cell 162(3), 648–661 (2015), DOI 10.1016/j.cell.2015.06.054. Changes: lossless pixel crops, PNG encoding, independently remapped original endpoint IDs, expert-annotated landmark/identity queries. The full dense annotations remain outside agent context. No endorsement implied. Strict zero-face, no audio.
