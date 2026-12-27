# Data Provenance (`bio-zebrafish-school-001`)

- **Dataset:** Benchmark Data Set of *"epiTracker — A framework for highly-reliable particle tracking for large-scale behavioural studies"*.
- **Repository & DOI:** [Zenodo 3885775](https://doi.org/10.5281/zenodo.3885775)
- **License:** Creative Commons Attribution 4.0 International (`CC-BY-4.0`)
- **Source Files:** `Zebrafisch/10_Fische/10_zebrafish_190314_top.mp4` + `tracksGT.mat` and `Zebrafisch/4_Fische/4_zebrafish_190320_top.mp4` + `tracksGT.mat`.
- **Processing:** Extracted five strictly non-overlapping high-crossing windows sequentially (zero seek jitter), re-encoded as full-range grayscale silent H.264 (`-crf 16`, `-color_range pc`, `-an`, `-map_metadata -1`, `0` audio streams), and verified that the pure-pixel `p92` tracklet-stitching oracle achieves `0 / 44` swaps (`max_err = 10.65 px <= 18.0 px`) on the delivered `.mp4` assets.
