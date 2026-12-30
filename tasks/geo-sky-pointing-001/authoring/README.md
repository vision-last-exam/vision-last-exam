# Provenance and checks

**Source.** Eight test photos of the ESA tetra3 star tracker software, taken on 2019-07-29 (credit ESA/Gustav Pettersson, CC BY-SA 3.0 IGO). `source_map.json` links the shuffled names to the original files.

**Ground truth.** The elevation and azimuth of the mount, recorded in the original file names (`Alt40_Azi-135` and so on). It was not derived from the stars.

**Independent check.** `solve_from_images.py` uses only the PNG files and `stars.csv`. It identifies the stars, fits the attitude of each photo, and finds the zenith as the one direction that is "up" in all eight photos.

| photo | recorded elevation / azimuth | from the stars |
|---|---|---|
| sky_1 | 60 / 135 | 61.25 / 134.72 |
| sky_2 | 40 / 45 | 41.33 / 44.61 |
| sky_3 | 40 / 225 | 41.15 / 224.88 |
| sky_4 | 60 / 45 | 61.38 / 45.06 |
| sky_5 | 60 / 315 | 61.38 / 314.89 |
| sky_6 | 40 / 315 | 41.33 / 314.56 |
| sky_7 | 40 / 135 | 41.16 / 134.33 |
| sky_8 | 60 / 225 | 61.25 / 225.27 |

**Why 3.0 deg.** The camera sat about 1.3 deg above the mount direction and was rolled by about 1.5 deg. The tolerance is about twice the largest difference.

**Plausibility.** The zenith declination gives latitude 52.1 deg N. With the time in the file names read as UTC, the longitude is 4.5 deg E. That is close to ESA's site at Noordwijk, though the source does not state the place.

## Blind run

Claude Opus 5.6, run as a Claude Code subagent with default effort, on 2026-12-28. It got only `instruction.md`, the images and `stars.csv`, with local Python (numpy, scipy, scikit-image, OpenCV) and no plate-solving package. Web use was forbidden by instruction. The run was not in an airgapped container.

Result: **solved, reward 1**, in about 20 minutes and 16 tool calls. It wrote its own star matcher and fitted one zenith to all photos.

A version with a catalogue cut at magnitude 5.0 was also tried and dropped: one photo then holds only one close pair of listed stars, too little to fix its direction from the images.
