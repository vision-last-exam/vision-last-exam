Source: David Geoffrey Waterman, *Semisynthetic 6-Lattice Diffraction Data Re-binned*, DOI https://doi.org/10.5281/zenodo.5569344, licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Derived from Richard Gildea and Graeme Winter, *Semisynthetic Multi-Lattice Diffraction Data*, Diamond Light Source, DOI https://doi.org/10.5281/zenodo.10820, CC BY 4.0.

The underlying physical measurements were six separate diffraction sweeps of bovine pancreatic trypsin crystals at Diamond Light Source beamline I04. The original authors summed real acquired detector photon counts across six orientations and rebinned groups of four 0.1° exposures into 0.4° frames. "Semisynthetic" refers to combining the real physical measurements, not simulating Bragg spots. The 96 PNG images are exact unmodified 72×72 nonnegative detector pixel crops of source CBF composite exposures. No interpolation, annotations, synthetic distractors or clipping is applied. Calibration JSON extracts actual source instrument geometry from refined.expt. The source indexed reflection table refined.refl is private, and every reference observation is separately matched to exactly one source lattice and Miller index row with spatial centroid within 3 pixels and a source bounding box covering the observed exposure.

The local reference reconstructs from solver-visible PNGs and calibration only: finds physically significant resolved peaks under the specified photometry condition, estimates local background-corrected centroids, calculates the reciprocal scattering vector, searches the complete scan interval using all six scan-dependent orientation matrices, and chooses nearest Miller indices. All 332 observed peak tuples independently matched source indexed rows. The 24 fields have 70 repeated observations of the same Miller reflection in multiple exposures, two simultaneous peak pairs with overlapping source shoebox footprints, and minimum concurrent centroid separation 3.20679 pixels. The minimum runner-up residual margin is 0.02856035 and maximum best residual is 0.07899516. Midpoint-only indexing misassigns three observations. Independent centroid controls using the peak coordinate alone, a 3×3 weighted centroid, and a 7×7 weighted centroid each returned all 332 source-supported tuples.

No target pixel positions, number of qualifying peaks by field, or source-reflection table are present in solver inputs. Only the PNGs, field origins and frame indices, and calibration matrices are stored unpacked under environment/assets/ and copied directly into /workspace; neither source labels nor reference code are copied into the solver environment. The PNG metadata is empty. Source checksums are retained in authoring/source-sha256.txt; solver asset hashes in authoring/asset-sha256.txt.

Reproduction (local task entry-point verification, not an actual Harbor/Docker Oracle run):

    tmp=$(mktemp -d)
    cp -a environment/assets/. "$tmp/"
    VLE_WORKSPACE_DIR="$tmp" bash solution/solve.sh
    VLE_WORKSPACE_DIR="$tmp" VLE_LOG_DIR="$tmp/logs" bash tests/test.sh

The result is 332/332 correct observations, 0 false positives, 24/24 exact fields, binary reward 1.

## Independent difficulty calibration and controls

Three independent GPT-6.2 Sol High blind trials were completed on the frozen solver-visible instruction and assets, with no reference solution or source labels supplied. Final scores (correct observations / 332, false-positive observations, exact fields / 24, binary reward):

| Run | Correct | False positives | Exact fields | Reward |
| --- | ---: | ---: | ---: | ---: |
| 1 | 331 | 1 | 23 | 0 |
| 2 | 332 | 0 | 24 | 1 |
| 3 | 331 | 1 | 23 | 0 |

Observed pass rate 1/3 (33.3%). These are independent local blind runs, not official Harbor evaluation results. Seven rejection controls (missing output, blank, one missing observation, one extra observation, duplicate, noninteger index and entirely empty fields) produced reward 0; order-permutation of every correct observation set produced reward 1.

The packaging change is lossless: every unpacked asset is byte-for-byte identical to its original frozen solver-visible file and no answer is present. The unpacked package is tested again with the same solution/solve.sh and tests/test.sh.

## Source replay

Fetch the 25 CBF archives sum_01.cbf.bz2 through sum_25.cbf.bz2, refined.expt and refined.refl from the source DOI's record, https://zenodo.org/records/5569344, placing them in a local source directory. Validate against authoring/source-sha256.txt. The source decoder scripts are provided; in that source directory, compile source_decode.c to the executable decode and invoke source_decode_frames.py (Python, NumPy). For construction replay use NumPy 2.3.5, SciPy 1.17.0, Pillow, and MessagePack. Use the existing environment/assets/ directory containing the frozen calibration and then run VLE_DIFFRACTION_SOURCE=/absolute/path/to/source python authoring/build.py; confirm image checks against authoring/asset-sha256.txt. This procedure is not required by the solver.
