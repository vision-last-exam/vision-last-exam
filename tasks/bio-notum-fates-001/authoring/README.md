# Authoring Notes: `bio-notum-fates-001`

## Source Provenance

- **Dataset:** *Epithelium movies with curated segmentation and tracks - Dataset for EpiCure*, Institut Pasteur, [Zenodo 20607705](https://doi.org/10.5281/zenodo.20607705), CC BY 4.0.
- **Source sequence:** 60-frame 700x700 spatial crop (`t = 0..59`, `y = 1150..1850`, `x = 1150..1850`) of `notumMovie/Ecad.tif` paired with expert-curated segmentation labels (`Ecad_labels.tif`) and division graph (`Ecad_epidata.pkl`).

## Design & Anti-Shortcut Verification

- Distinct from `bio-cell-tracking-001` (6 sparse isolated U373 cells): tracks 32 area-matched polygonal cells (`341–1133 px` at frame 0) embedded in a confluent flowing *Drosophila* notum epithelium (`722 -> 860` packed cells with zero background gaps and `20–50 px` coherent tissue flow), requiring three-way fate classification (`13` mitotic divisions, `7` apical extrusions, `12` persisting cells) plus exact event frame, division axis, and displaced coordinates.
- Standard thresholding/watershed fails under confocal shot noise (`8.6%` IoU recall); multi-scale 2D Hessian ridge filtering (`-lambda_2`) + area-capped weak-seam merging + Farneback tissue-flow tracking + new-wall-birth temporal persistence cleanly recovers all 32 cells.
- Total asset size: `18.81 MiB` (`0` audio streams, metadata stripped).
