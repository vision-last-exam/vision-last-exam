# Checking the 17 turnouts against the synchronized journeys

Each of the 49 original photographs matched exactly one decoded RGB frame in the 140-frame comparison pool. Grouping the matches by presentation frame reproduced all 17 groups in the key. The 98 neighboring keyframes, five seconds earlier or later, all differed from the originals. Their mean absolute channel differences ranged from 11.52 to 78.52 on a 0–255 scale.

## What each source establishes

| Evidence | What it supports | Limit |
| --- | --- | --- |
| [NRK's GPS synchronization](https://nrkbeta.no/2013/01/15/nordlandsbanen-minute-by-minute-season-by-season/) and decoded video samples | The selected photographs come from corresponding times on four journeys synchronized to summer. | Approaches can contain several switches. A shared time alone cannot establish which one is in question. The audit has no raw GPS logs, surveyed asset IDs or estimate of absolute positioning accuracy. |
| [L4R_NLB v1.0](https://doi.org/10.5281/zenodo.14260575) images, [switch records](switches.json) and [rail controls](../validation/rail_points.json) | The original exposure and recorded crops establish each pair. The selected facing fork has a known active direction. Centerline control points support the [numerical reconstruction](../validation/README.md). | The source reports route direction. It provides neither switch-machine telemetry nor a direct survey of the blade gap. |
| Visual inspection of the approach, blade tips, adjoining tracks and later frames | Identifies the first facing fork on the incoming track and checks whether the visible gap agrees with the direction label. | Snow and darkness can obscure an individual tip. The check uses multiple passes and introduces no replacement labels. |

For the selected facing forks, a free left blade and a seated right blade guide the train to the left route, with the reverse configuration for the right route. The grading key uses the published fork direction for this mapping. All 49 selected directions are known and consistent within groups. Agreement with the copied direction field checks the conversion only. The [annotation specification, §§4.3.1–4.3.2](https://www.mdpi.com/2306-5729/10/12/210) distinguishes the route drawn through an uncertain switch from the switch's own direction field, which can be unknown.

## Reproduce the checks

Run from the task root with Python 3.11 and Pillow. The scripts run offline.

```sh
python -I -B authoring/gps_sync/verify_sites.py
python -I -B authoring/gps_sync/verify_sites.py --source /path/to/extracted
python -I -B authoring/validation/replay.py --source /path/to/extracted
```

The first command checks the archived hashes, frame assignments, partitions, directions and switch boxes. The second also hashes the decoded source PNGs and compares all 81 switch records and the selected rail records with the original JSON. The third rebuilds the public crops, rows and scoring key. The source root contains the four extracted L4R_NLB season folders. The grader and solver never read this directory.

### Frame matching

The [candidate table](candidates.csv) records the original MP4 URL, zero-based byte offset, byte count, compressed sample SHA-256 and decoded RGB SHA-256. The [match table](frame_matches.csv) adds the source path, panel identifiers, switch ID and neighboring-frame errors. The source image number narrowed the search to one keyframe and its two neighbors per season and image. Removing duplicates left 140 candidates from 147 selections. Each full image was matched by hash across that pool, then checked channel by channel. Every matched pixel agreed. Uniqueness applies to this pool.

For an independent video check, use the original synchronized recordings for [summer](https://archive.org/details/nordlandsbanen.summer.sync.1920x1080.h264.nrk), [winter](https://archive.org/details/nordlandsbanen.winter.sync.1920x1080.h264.nrk), [fall](https://archive.org/details/nordlandsbanen.fall.sync.1920x1080.h264.nrk) and [spring](https://archive.org/details/nordlandsbanen.spring.sync.1920x1080.h264.nrk). The recorded audit used the MP4 video sample tables and edit lists, then decoded keyframes with PyAV 18.1.1 as 1920 × 1080 RGB24 in row-major order. Frame numbers count from zero in presentation order at 25 fps. For the selected images only, source number n matched frame 125 × (n − 1), or 5 × (n − 1) seconds. The package includes the tables, not the video cache. The offline commands above do not re-decode the movies. Only the selected samples and video indices were checked. The route map has a 749-second gap near source 4305 and supplied no grading information.

### Which switch was selected?

The manifest records the chosen fork, ego track and alternate track. Seven source switch records link directly to the two tracks. The other 42 have empty track ID lists, including 16 photographs with multiple facing forks. As a consistency check, place the reconstructed crossing x back in the original image. Require that x to fall within the fork box's horizontal span and the lower edge of that box to fall within the vertical extent of the near crop. Exactly one facing fork satisfies both checks in each photograph. This uses the existing crossing estimate and cannot independently derive the track pair.

In F28 the source labels track 1 as a right neighbor. Its coordinates place it to the left of the ego track beyond the X, as in F16 and F44. At F28 row 149 the two pairs of centers are (137, 173) and (202, 239). The reconstruction orders routes by the selected direction and checks their geometry. It does not use that neighbor tag to assign left and right.

### Visual checks across passes

The review followed each approach at 0, 0.32, 0.64, 1, 1.48 and 2 seconds after the matched frame. These later frames support author verification only. The [worked solution](../validation/derivation.md) lists cues visible in the supplied panels alone.

| Source | Frame | Far views | Gap | Landmark or distinction |
| ---: | ---: | --- | --- | --- |
| 76 | 9375 | F14, F15, F30, F40 | Right | Overhead steelwork, successive forks beyond the left signal, equipment on the right. |
| 108 | 13375 | F01, F37, F41 | Right | Bridge walkways on both sides, factory on the right. |
| 200 | 24875 | F16, F28, F44 | Right | Fenced right bank, left siding by the signal and cabinet. |
| 243 | 30250 | F36, F38, F49 | Left | Follow the approach past the extra near X before the low signals. |
| 244 | 30375 | F08, F23, F32 | Right | Five seconds later the near X is behind the train. The left tracks fan out. |
| 362 | 45125 | F10, F24 | Right | Short check rails and a small round sign to the left of the approach. |
| 490 | 61125 | F20, F43 | Right | Broad signal base, pipe under the tracks, another junction ahead. |
| 672 | 83875 | F17, F18, F21 | Right | Road by the water on the left, signals on both sides. |
| 675 | 84250 | F07, F09, F47 | Left | Fifteen seconds later a short bridge and a rising path distinguish the approach. |
| 2005 | 250500 | F11, F42, F45 | Left | Pass the trailing merge toward the platform by the rock face. |
| 3810 | 476125 | F12, F13, F31, F34 | Left | Cabinet and striped posts in the same order across snowy and clear views. |
| 4305 | 538000 | F02, F05, F26, F48 | Right | Row of signals and cabinets, transverse boards and a gentle right bank. |
| 4555 | 569250 | F04, F19, F22, F35 | Right | Triangular sign and signal on the left, dark hut on the right. |
| 6471 | 808750 | F06, F29 | Left | The train approaches the left of two adjacent switches. |
| 6883 | 860250 | F27, F39 | Left | Gabled shed, upright marker and S-shaped siding. |
| 7109 | 888500 | F25, F46 | Left | Low lamp on the right in a dense terminal yard. Compare the night view with spring. |
| 7111 | 888750 | F03, F33 | Right | Ten seconds further on, the crossing leads directly past a platform end. |

Source attribution and adaptation details are in [NOTICE](../../NOTICE).
