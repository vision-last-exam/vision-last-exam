# Four-gate passage — reviewer notes (contains answers)

## Provenance and release

Sandra González-Villà et al., *DIGI4ECO Underwater Fish Tracking Dataset* (2026), [Zenodo record 20701225](https://doi.org/10.5281/zenodo.20701225), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [record metadata](https://zenodo.org/api/records/20701225) and archive README agree on the license. See `NOTICE` for all creators, credit and changes. This is the **SmartBay2** fixed camera in Galway Bay, Ireland, not a fabricated reef scene or an assertion that these fish inhabit a particular reef. The archive contains the matching `video.mp4` and `annotations.xml` together.

The entire real shot is retained: one H.264 stream, 1920×1080, 30000/1001 fps, 2,101 frames, 70.103367 s. No audio in the source or release, no people, overlays, cuts, retiming, synthetic imagery or re-encoding. Only the container handler name and encoder tag were cleared and the file renamed. The 13,131,162-byte `mdat` payload is identical. The two student assets total 13,141,422 bytes (12.53 MiB). No original names, source IDs, tracks or event labels are mounted; the JSON supplies only one rounded identification box per alias. Neither the file ordering nor the aliases encode passage order.

## Reference independent of the solver

`build.py` verifies the archive, reads only the two named members in a fresh temporary directory and uses the original CVAT identities, not a vision algorithm. The XML job covers 0–2100 at native size: 301 manual Fish tracks, 55,033 active boxes. `outside=1` is **not visible in the image**, not an exit from our window. A CVAT interpolation is not another hand measurement. All 13 cues and **both frames bracketing every scored transition** are manual keyframes. No target is flagged occluded anywhere from crossing frame −4 through +3.

Use the midpoint of the unrounded box in display frame `t` (zero offset). Begin at the start of the inside run containing the cue. Count every change of membership; the unique violated inequality on the outside sample labels the gate. End at 30 consecutive outside samples or disappearance off screen. All selected tracks are contiguous; early terminations reach an image edge. No relinking across a disappearance. `audit.py` independently recovers the identities **without the alias map**, by IoU against every active box at each cue. Minimum winner IoU 0.9881, maximum runner-up 0.0054 (rounded up). Maximal inside runs chained across gaps shorter than 30 reproduce the same **28 ordered events, 14 visits for 13 fish**.

- Visits last 32–144 frames. At frame 210 the two fish D and M have just crossed in projection: D entered first but M gets out first (224 vs 231). The other shared sightings are at 782 and 1822. Sorting sightings or assuming FIFO cannot recover the log.
- B passes behind a larger fish (occlusion flags 573–581). The smaller body and tail continue on the same path while the foreground fish sweeps upward. Its two gate times are clear of the merge. E leaves at 1459, turns still in view and comes back at 1481, a 22-frame gap. The later visit exits through the same gate it entered. Conversely, K and G return too late. Earlier visits are not part of the watch.
- Checked the cue and crossing neighborhoods visually, including the dim tails, close approaches and turn. Minimum clearance from another side at either bracketing sample is 64.41 px. Minimum perpendicular distance on the correct sides at `t−4` and `t+3` is 15.05 px. All 81 combinations of shifting each gate by −10, 0 or +10 px preserve ID, direction, gate and order; the largest frame change is 2. The closest events are 7 frames apart: the ±3-frame windows (about 100 ms each way) do not overlap. The ±4 residence-time limit also rejects large opposing endpoint errors.

## Pixel checks and limitations

`audit.py` decodes every frame, checks presentation times and distinct half-size frames. For a lag check, it subtracts a median background at half resolution, takes maximum absolute BGR difference capped at 60 and compares each box mean to the surrounding ring. On 1,002 unoccluded manual samples from first entry −4 through final exit +3, the unique maximum over offsets −6…+6 is **0** (scores 7.756, 7.893, 7.677 at −1, 0, +1). All 28 event-frame box contrasts are positive; minimum 1.87. This is an aggregate alignment check, not proof of individual identity.

The independent oracle reads only the two student files. In both time directions it combines local signed-color patch motion, an illumination-adjusted foreground silhouette and velocity through short merges. It estimates the visit sequence from smoothed centers. Controls use median pyramidal Lucas–Kanade motion of a moving 3×3 stencil. The linear control extrapolates the local ±5-frame velocity instead of tracking the whole visit.

| Method | Events emitted | Correct direction + gate / 28 | Also within ±3 / 28 | Complete fish / 13 |
|---|---:|---:|---:|---:|
| Local linear | 26 | 18 | 6 | 0 |
| Moving flow stencil | 29 | 18 | 9 | 1 |
| Pixel oracle | 28 | 28 | 28 | 13 |

Controls get a favorable comparison by ordinal **within each fish**, before global ordering and duration checks. Only the full verifier determines reward. Locally the oracle passed on both OpenCV 4.12.0.88 / NumPy 2.2.6 and OpenCV 5.1.0.95 / NumPy 2.4.6: 28/28 ordered crossings, 14/14 durations, frame MAE 0.714, maximum absolute errors 2 frames for both measures. Some individual estimates differ across decoder versions. The solver was developed on this recording and is not a blind pilot. No Docker/Harbor run, model difficulty or human success rate is claimed. Blurred tails and box choices preclude exact subframe truth. These are image-plane visits, not species, physical distance or lifetime identification.

## §2.1 Visual Bottleneck, Tail-Contrast SNR & Seed-Necessity Audit

Running `authoring/contrast_audit.py` on native `1920×1080` `dive.mp4` and the SmartBay2 track set quantifies both the real visual perception bottleneck and the transparent provenance boundaries under `TASK_DESIGN.md` §2.1:

- **Near-threshold tail contrast in turbid water (`|I - median_bg|` on native 1080p grayscale):** Across the 28 scored crossings, **16 / 28** have full-box median pixel contrast `≤ 2.0 / 255` (~1% Weber contrast against murky background water) and **8 / 28** have full-box mean contrast `< 6.0 / 255` (`2.93–5.80 / 255`, lowest `M OUT B f=224` at `2.93`, `L OUT R f=960` at `3.40`, `F IN B f=1982` at `4.35`). Splitting each crossing box into thirds along its major axis, **8 / 28** crossings have dimmest-third (tail) mean contrast `< 3.0 / 255` (minimum **`1.32 / 255`** on `C IN T f=767`, `1.61 / 255` on `L OUT R f=960`, `1.69 / 255` on `M OUT B f=224`; median `3.78 / 255`), and **5 / 28** have tail-third `p90 < 6.0 / 255` (`3.0–5.0 / 255`).
- **Tail-truncation sensitivity under coupled timing & duration bounds:** Because grading requires all **28/28** whole-body bounding-box midpoints within `±3` frames (`±100 ms`) *and* all **14/14** visit durations within `±4` frames (`±133 ms`), truncating just **25%** of the faint tail shifts the geometric center by **`2.5–3.2` frames** on **7 / 28** slower oblique crossings (`H IN L`: `3.21 f`, `E IN R`: `3.18 f`, `B IN B`: `2.92 f`, `E OUT T`: `2.75 f`, `H OUT T`: `2.61 f`, `B OUT T`: `2.60 f`, `C OUT B`: `2.52 f`)—the exact failure mechanism observed in airgapped `gpt-6.3-astra xhigh` (`reward = 0`, 52 turns, `26/28` crossing times, `12/14` durations; locking onto darker anterior trunks on `H` and `I`).
- **Dense unlabeled crowd & overlap:** The recording spans **301** fish tracks (`55,033` boxes; **`7–42`** fish visible simultaneously per frame, median `27`, P90 `35`; `0–14` inside the window, median `7`). **11 / 13** target fish overlap other unlabeled fish boxes during their visits (`10 / 13` at `IoU ≥ 0.075`, max `IoU = 0.347`), including `B`'s 9-frame occlusion behind a larger foreground fish (`f=573–581`), `D`/`M` overtaking (`f=210`), and `E`'s 22-frame out-and-back return during peak crowd density (`38–42` fish/frame) across `951` in-window visit frames (`986` spanned frames plus 30-frame post-exit confirmation per target).
- **Why `census.json` cannot be removed without breaking ground-truth well-posedness:** Across all 301 SmartBay2 tracks, **136** tracks enter the counting window with **365** total crossings, of which **60** involve `< 80 px` distant blurred background silhouettes, **47** fall on non-keyframe CVAT interpolations, and **31** are occluded right at the gate boundary. Removing the 13 sighting cues would create severe inclusion-boundary ambiguity rather than a cleaner ground truth.
- **Transparent provenance note:** Ground truth originates from DIGI4ECO's human CVAT keyframe boxes rather than an independent physical acoustic/tag channel, and `12 / 13` targets have zero occlusion flags. Because `census.json` identifies the 13 targets individually, a trained observer allowed unlimited frame-stepping, magnification, and background-difference visualization can track the targets fish-by-fish; the visual difficulty lies in simultaneously achieving `±3`-frame (`±100 ms`) full-body-including-tail centroid precision and `±4`-frame duration accuracy across all 28 low-SNR underwater crossings and 14 visits without a single tail-truncation slip or identity swap.

## Reproduction

Run from `VLE` with the pinned Python 3.11 environment matching the Dockerfile. Only the `curl` step requires a network connection. Use a fresh directory for each download; neither script executes archive contents. The published ZIP MD5 is `e91d8df3e9f6a18527bcb854f98df962`; `build.py` also pins SHA-256. Released MP4 SHA-256: `35975ec73fd35b357c869f9f3263848d2d06fe2af7b51b0b1ac6056163236122`.

```bash
set -eu
t="$PWD/field/tasks/bio-reef-passage-001"
py="$PWD/work/runtime/bin/python"
mkdir -p "$PWD/work/reef"
w=$(mktemp -d "$PWD/work/reef/check.XXXXXXXX")
z=$(mktemp -d /tmp/reef-download.XXXXXXXX)
curl -q -fsS --proto '=https' -o "$z/data.zip" 'https://zenodo.org/records/20701225/files/DIGI4ECO_tracking_dataset.zip'
"$py" -I "$t/authoring/build.py" "$z/data.zip" "$w/rebuilt"
for f in dive.mp4 census.json; do cmp "$w/rebuilt/assets/$f" "$t/environment/assets/$f"; done
cmp "$w/rebuilt/gt.json" "$t/tests/gt.json"
"$py" -I "$t/authoring/audit.py" "$z/data.zip"
mkdir "$w/workspace"
cp "$t/environment/assets/"* "$w/workspace/"
export VLE_PYTHON="$py" VLE_WORKSPACE_DIR="$w/workspace" VLE_LOG_DIR="$w/log"
bash "$t/solution/solve.sh"
bash "$t/tests/test.sh"
"$py" -I "$t/authoring/check_grader.py" "$w"
```

`reward.txt` must be `1`. `report.json` includes per-occurrence signed frame errors (submitted minus reference), gate and rank checks and each visit's duration error. No fractional reward. The wrapper controls accept four positive boundary cases and reject 36 missing, malformed, mistimed or otherwise incorrect submissions, including duplicate JSON keys and a missing return.
