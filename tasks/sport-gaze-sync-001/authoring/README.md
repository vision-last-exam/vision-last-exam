# Finding a rally from 5.5 seconds of eye motion

Find the start of the eye clip in the match and the apex of the last service toss in that interval. Both videos are silent. The eye crop has screen reflections suppressed. Frames are numbered from zero.

## Label derivation

**Eye recording.** The contributor identifies 8.72 s as the playback position exported by the web matcher for frame 0 of the original eye recording. The released crop contains eye frames 313–477 at 30 fps. Frame 313 starts 939174 ticks into the original recording on a 90 kHz clock. Adding that elapsed time to 8.72 s gives 19.155267 s in the viewing edit.

**Match registration.** After spatial alignment with SIFT, `register_edits.py` compares each viewing-edit frame from 568 through 746 with 180 nearby match frames. For all 179 edit frames `i`, match frame `i + 102` has the smallest mean absolute pixel difference. `registration.csv` records these matches. The frame rates differ, so the offset applies locally.

**Reference timeline.** VLE Matcher converts the crop start to the full match timeline using the local frame offset and the frame rate of each video. `timing.json` records the inputs and the resulting interval.

```text
edit_frame = (8.72 + 939174 / 90000) × 30
start_s    = (edit_frame + 102) × 1001 / 30000 = 22.577822
window     = [22.577822, 28.077822) s
```

**Toss apex.** For the server on the right, measure the ball centre in frames 816–833 within x = 551–691 and y = 105–191. Its y coordinates at frames 824–826 are 132.29, 131.73 and 132.17 pixels. All 17 brightness thresholds from 120 to 200 select frame 825, or **27.5275 s**. A quadratic fit gives frame 825.28.

**Scoring.** The grading tolerances are ±1.10 s for the start and ±0.10 s for the apex. The reported interval must also contain the reported apex. At 27.5275 s, the apex lies 0.550322 s before the nominal end, so shifting the interval that far earlier would exclude it.

## Finding the interval from the two inputs

`replay_evidence.py` stabilizes the eye region using the two inner corners. The fastest rightward sweep occurs at frame 4. The horizontal signal stays near its rightmost value during frames 32–62. The vertical signal has downward peaks near 32 and 95 and an upward peak at 156.

The search assumes the viewer followed the ball and then looked at the server. It scans 23,376 reference frames and allows 0.30 s for the viewer to redirect their gaze after a cut. The selected sequence has a rightward crossing just before the crop, a bounce at frames 700–701, a cut at 757 and a toss apex at 825. The detector picks up the low ball at frame 705 on that bounce.

At a timing width of 0.45 s, nine candidate tosses match the crossing and cut. Requiring a low ball track around the expected bounce with support in at least 8 of 11 frames leaves only frame 825. In `search_result.json`, compare `controls["no_floor_gate_0.45"]` with the search entry for width 0.45 and support 8. Run `python replay_evidence.py` to regenerate both results from the released videos.

Averaging the offsets from the crossing and the toss gives **22.36461 s**. The search returns the same apex in all 12 combinations of timing width (0.35, 0.45, 0.55 or 0.65 s) and floor support (7, 8 or 9 of 11 frames).

## Comparing other rallies

Align the final crossing of each rally to eye frame 4. For a match event at frame `f`, its position in eye frames is `4 + (f − crossing) × 1.001`. The table uses manually inspected contacts and cuts, without a reaction-time correction.

| Match apex frame | Final direction | Floor contact | Cut | Apex |
| ---: | --- | ---: | ---: | ---: |
| Eye movement landmarks | Right | 32 | 95 | 156 |
| 825 | Right | 28.7 | 85.3 | 153.3 |
| 11063 | Right | 16.5 | 109.1 | 155.2 |
| 8146 | Left | — | 111.5 | 160.6 |
| 17024 | Right | 26.4 | 70.5 | 115.5 |

The toss at frame 11063 is closer to the upward gaze peak than the target (0.028 s versus 0.088 s). Its bounce, missed by the detector but visible on inspection, precedes the first downward peak by 0.516 s, compared with 0.109 s for the target. Its cut follows the second downward peak by 0.47 s. For frame 825 the cut precedes that movement by 0.32 s. Run `python compare_points.py` to reproduce these time differences.

At a 1.5 s search width, frame 17024 also survives using an earlier crossing. Using the final crossing places that apex 1.35 s before the upward gaze peak.

## Blind trial

We developed the search on this recording and tested several crops. Astra xhigh solved a six-second variant. On the released clip, one fresh GPT-6.3 Astra xhigh session used the prompt and both videos listed in `manifest.json` with local tools and zero web searches. It chose the toss at frame 11063. Its valid answer (364.130433 s, 369.135433 s) scored 0. The media search scored 1 and the regraded text-only control scored 0. See `baseline.json`.

## Reproduction

From `authoring/` with Python 3.11, NumPy, SciPy and OpenCV, run `python recheck.py` to check the saved frame pairs, recalculate the start in `tests/gt.json`, remeasure the apex and grade the saved predictions. Regenerating `registration.csv` requires the two original match files.

For the verifier tests, rally comparison and full search on the released videos, run

```sh
python test_predictions.py
python compare_points.py
python recheck.py --scan
```

`replay_evidence.py` searches the two released videos. Harbor’s `solution/solve.sh` uses a fixed annotation to test the verifier.
