# Granular shear reconstruction, version 2

## Recording and attribution

Cecilio Tapia Ignacio, Ruben Fossion, Donato Valdez-Perez, Martha Galaz Larios and Francisco López González (2026). *Experimental data on the structural order of soft particles for vibrated granular systems subjected to cyclic shear (shear frequency of 0.1 Hz and vibrated reference without shear).* [Zenodo, version DOI 10.5281/zenodo.22117193](https://doi.org/10.5281/zenodo.22117193). The recording and this cropped adaptation are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The authors have no implied involvement in or endorsement of this benchmark.

The record links to C. Tapia-Ignacio, R. Y. M. Fossion and F. López-González, [Mechanical annealing in a soft granular layer under cyclic shear at varying frequencies](https://doi.org/10.1038/s41598-026-39600-6), *Scientific Reports* **16**, 9067 (2026). Section 5 of the dataset README identifies the 30 fps recording used for the paper's accelerated supplementary movie. The full-rate recording supplies the identity check. The task clips sample it at 10 Hz. Published particle coordinates and triangulations play no role in the answers.

The source is [MVI_0959_prueba1_cutted.mp4](https://zenodo.org/records/22117193/files/MVI_0959_prueba1_cutted.mp4), 1,935,478,380 bytes. Zenodo lists MD5 `48afc57ef508dc99a0da21d4a21b7f81` for the complete file. This is the catalog checksum. The builder validates the three byte ranges it actually uses by SHA-256.

## Video export

The frame numbers in `recording.py` are zero-based and inclusive. The main interval runs from native frame 60 through 1317, covering about four shear cycles. Keep every third frame, giving 420 samples at 10 Hz. Omit 132 samples in eleven blackouts lasting 9–16 samples each. The 12 remaining clips contain 288 visible samples. Two later clips use native frames 3195–3264 and 4257–4320. They add 46 samples. The manifest duration sums all 14 files.

Each shot takes a 368 × 368 integer crop of the 640 × 480 camera frame. D4 code k reflects left to right if k ≥ 4, then rotates counterclockwise by k mod 4 quarter turns. A global contrast gain around level 128 and an additive brightness offset apply to the three color channels, followed by rounding and clipping. The crops show only the apparatus and grains. There are no people, labels or overlays. The export uses H.264 QP 13, removes source tags, audio, subtitles, data, chapters and SEI, and starts each video at time zero. All public files receive the same modification time. The audit checks decoded counts, dimensions, rate and a strict allowlist of default MP4 tags with ffprobe.

The first-frame patch test recovers all 14 camera orientations from appearance alone. The asymmetric lighting is a real cue. The static and optical-flow comparisons therefore receive the correct chronology, blackout lengths, D4 transformations and translations. The two distractors are inside the main clips' ranges of duration, median detection count, first-frame green-channel mean and standard deviation. These checks concern simple summaries only.

## Full-rate identity check

The source check tracks the original recording directly at 30 Hz, including every hidden frame. It uses a grain template from the native anchor and nearest-center linking. It precedes any crop, reflection, exposure change or temporal censoring. The measurement cohort consists of the tags and other detected grains with maximum steps below 4 pixels and alternative margins above 5 pixels throughout the interval. The 481 retained tracks have minimum pair separation 12.97 pixels and maximum step 3.67 pixels rounded up. The radius-4 successor disks are disjoint. The audit also checks every detection outside the cohort when computing the nearest alternative. The smallest margin exceeds 10 pixels. Thus the native tracks are unique under this measured displacement bound.

For each blackout, use all retained grains at least 12 pixels inside both windows. Even permitting the least-squares rigid alignment fitted with the true correspondences, 6–70 grains per gap travel 0.6–1.3 nominal diameters (16 pixels per diameter) relative to that fit. Nearest-center assignments after this alignment make 8–62 errors per gap. The audit also reports the translation-only fit.

The 35 labels favor continuous visibility, large assignment and grid margins, and grains that change position relative to the surrounding packing. The 36 queried pairs include changing and constant states. A pair has a Delaunay edge when a circle through the pair can exclude all other tagged points from its interior. The two maximum inscribed angles in the question give the opposite-angle test for this condition. Skipping sums near 180 degrees avoids unstable edges. All selected pairs give identical collapsed histories at angular margins of 8, 13 and 18 degrees for the source check and for each public detector. There are 45 recorded changes. This graph describes the tagged subset and does not measure physical contact forces.

## Public reconstruction and scope of uniqueness

The standalone solver reads only the exported videos and query file. Its first detector uses normalized template correlation, with rectangular Hungarian assignment. Its second finds smoothed green-channel peaks, estimates the illumination offset and takes independent nearest matches. For each clip boundary the solver estimates velocities over four visible samples and smooths them with short Delaunay neighbors. It advances both endpoint clouds toward the missing interval's midpoint by half the endpoint spacing, which is one greater than the number of missing frames.

For each directed pair the solver computes normalized cross-correlation of the smoothed point maps over all eight symmetries, 12 gap lengths and 129 × 129 integer translations. It retains each pair's highest score. Subset dynamic programming keeps the two best simple paths for each remaining set, current clip and remaining length. This covers all 3,113,510,400 anchored orders. The best path beats the second by over 0.31 in summed correlation with either detector. A separate constrained search scores the best path containing each distractor.

For each selected edge, the audit compares its score to the best other gap with pose free, and to the best other pose at the chosen gap. Every difference is positive. The measured midpoint matches are one-to-one with strictly positive nearest-alternative margins above 6.56 pixels. Both detectors recover every camera transform and all eleven exact counts. They agree with each other and with the full-rate tracks on all 10,080 visible tag observations and all scored fields. The certificate applies to the measured detections and the stated motion and registration model. Small differences between adjacent gap scores motivate the one-frame grading tolerance. The physical timeline is fixed by the deposited recording.

The static Hungarian baseline makes 243 wrong assignments out of 385 when reset to the correct identities before each gap. The kinematic bridge makes zero. With errors carried forward, static Hungarian loses 25 terminal identities, static nearest loses 24 and camera-compensated pyramidal Lucas–Kanade with snapping loses 35. All three receive zero. The Docker Harbor oracle and nop trials returned 1 and 0 respectively, with zero trial exceptions. These measurements do not establish a blind model pass rate.

## Reproduction

Use Python 3.11 with NumPy, SciPy, OpenCV headless, imageio-ffmpeg and ffprobe on PATH. The checked versions and all asset hashes are in `uniqueness_audit.json`. From the task directory, run the public checks offline with

```bash
python3 authoring/build_assets.py --audit-only
python3 -I authoring/reference_solver.py --output /tmp/template.json
python3 -I authoring/reference_solver.py --detector gaussian --output /tmp/gaussian.json
```

The offline audit compares the two public reconstructions to the frozen answers, checks asset hashes and runs the real verifier on the oracle, controls and malformed answers. The native check additionally requires the source. To reproduce the full export and regenerate the audit, use

```bash
python3 authoring/build_assets.py --source /path/to/MVI_0959_prueba1_cutted.mp4 --refresh
```

Omit `--source` to request the three byte ranges from Zenodo. The first range contains the MP4 sample table. The other two retain the original file offsets for seeking, and the builder checks decoded timestamps. The full-rate check supplies the labels. Refresh requires exact agreement with both public reconstructions before writing the labels and self-contained oracle.
