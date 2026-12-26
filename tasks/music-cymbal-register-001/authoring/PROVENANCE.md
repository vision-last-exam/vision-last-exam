# Cymbal register v0.2.0

## Recordings and rights

Alexander Refsum Jensenius, Rolf Inge Godøy, Arve Voldsund and Bjørn Arne Løken recorded [Cymbal percussion: multimodal motion capture, audio and video](https://zenodo.org/records/21710617) at the University of Oslo fourMs Lab on 12 April 2011. The [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/) covers version 2.1. The task NOTICE credits the creators and identifies the changes. The source pair `zenodo` and `10.5281/zenodo.21710617` is absent from the 122 frozen VLE v0.1 tasks.

The [MP4.zip archive](https://zenodo.org/records/21710617/files/MP4.zip) has a published size of 123,601,640 bytes and MD5 of `6d3f2cdd215f57a1478ef95b273ea8f7`. The screening record in `screening.csv` covers all 72 video entries in the central directory. All 71 technical, reference and test videos were decoded, including the rolls and tremolos. The extracted files passed their ZIP CRC checks. For the separate free improvisation, screening was limited to its archive entry and simultaneous 3D motion data (3,628 frames at 200 Hz, 54 trajectories). Its MP4 was neither fetched nor used. There is no need to obtain the improvisation for replication. The builder accepts the 48 selected files under their original paths.

## Physical trials and edit

The released camera wall uses 27 hand-held trials and 21 suspended cymbal trials. Some contain several contacts in one gesture. Taking only one excerpt per recording rules out reusing even part of a roll in another take. The visual and audible portions of a live take come from the same physical trial. Exactly 20 hand-held and 16 suspended trials also enter the mix. The other 12 trials are silent. Both techniques occur in every sound slot.

Version 0.1.0 reused source waveforms across sections. Affine time alignment could identify copies even under different trims and speeds. Version 0.2.0 enforces **one appearance per recording** across all 48 takes, including mutes. `build_assets.py` checks the 48 distinct member paths, SHA-256 digests and trial keys and rejects reuse. `audit.py` additionally checks distinct decoded camera crops, microphone signals, room responses and the actual source frame timestamps. The audit records the inclusive source indices read for each trim. Audio indices refer to sampling the filtered input before convolution. The whole recording, including any filter context, belongs to that take alone.

All gestures, collisions, resonances and damping movements are real recordings. The nine-way simultaneity is an overdub with simulated room responses. No isolated reference track, stereo pair or additional media stream is supplied. The 5,066,102 bytes of public media have zero stream tags, container tags and chapters.

Each panel in `edits.json` has one delay `d` and four takes in picture order. A take has a destination `slot` (0 for mute) and an event array `[source, start, rate, column, mirror, gain, room_seed]`. Time is local to each two-second cut. In units of 30 fps frames, the source position for direct sound at time `u` is `(start + rate*u)/1000`. The source position for the picture at time `t` is `(start + rate*(t+d))/1000`. Equality gives `u = t+d` for every shared instant. Mutes use a standalone picture trim with shift zero. The editor uses each odd delay in [−11,11] once. Each panel sends its other three takes to three different slots in cyclic order.

* The camera source is 720 × 480 at 30 fps. The renderer crops rows [148,276) and columns [176+column,432+column), interpolates consecutive source frames and mirrors 21 excerpts. Playback factors span 0.982 to 1.018.
* FFmpeg downmixes each camera microphone track to 44.1 kHz mono. The first disjoint 147-sample window with RMS above 10% of peak window RMS sets the initial attack reference. This measurement precedes any filtering or gain. Sorting the projected instants within each destination gives its nine entry ranks. The shortest interval is 75.08 ms and the median is 120.33 ms. The mutes, destinations and delays come directly from the edit.
* Each microphone signal is low-passed at 9.7 kHz and levelled over the initial 46.7 ms. Its trim is resampled to 22.05 kHz with the same playback factor as its picture. Each live signal has a separate four-tap direct response, 14 draws for early reflections and a filtered decaying tail. The leading coefficients fall between 0.76 and 0.92. After convolution, fader gain and short edge fades, only the complete mix is peak-scaled to 30,000 and quantized to signed 16-bit PCM. Re-summing all contributions reproduced every released sample.

## Solvability and uniqueness

Swapping two panels together with their assigned edits leaves the waveform fixed and changes the required answer. Cyclically rotating the four sound slots leaves the entire camera wall fixed and also changes the answer. Both transformations preserve the editing rules. The task therefore calls for evidence from both modalities.

**Source reference.** Strip the trial identities from the original isolated attack times after projecting them into picture and sound cuts. Within one frame, the exact-cover test below finds a single edit using 434 candidate rows and 1,619 search nodes. This separately checks the relation between the physical trials and routing. It uses no onset estimates from the rendered media.

**Public measurements.** `evidence.py` runs in a directory containing only the script, `wall.avi` and `room_mono.wav`. It has no file, panel or take lookup table. Its common image measurements distinguish the two rigs by the amount of bright material in the upper crop. For hand-held cymbals it measures a burst of closing motion and loss of projected brass area. For a suspended cymbal it detects the onset of rim motion above the preceding movement. It interpolates response maxima between frames. Audio observations come from the nine strongest separated peaks of growth in frequency-balanced, compressed STFT magnitudes above the preceding wash. The smallest ratio of ninth to tenth peak score is 1.0647. The maximum absolute error against the isolated timing reference is 0.943 frame across 48 pictures and 0.890 frame across 36 sound observations. The largest measured picture-to-mix residual under the correct shifts is 0.778 frame, rounded up.

**Complete search.** For each panel and delay, choose three picture takes, a set of three sound slots and one of the three legal cyclic rotations. For each resulting connection retain *every* rank within the timing tolerance. Form the Cartesian product of these three rank sets. Each candidate row satisfies five obligations, one panel, one delay and three individual slot/rank entries. The 60 obligations must each occur exactly once. At each search node, branch on every available candidate covering the least-populated remaining obligation and discard all conflicting candidates. An empty column excludes that branch. A complete cover fixes all delays and live entries. Each omitted picture take must be muted. This exhausts every admissible assignment without a prior on the answer.

| Input | Tolerance in frames | Candidate rows | Search nodes | Complete edits |
| --- | ---: | ---: | ---: | ---: |
| Public files | 1.00 | 376 | 493 | 1 |
| Public files | 1.16 | 586 | 13,999 | 1 |
| Isolated time references | 1.00 | 434 | 1,619 | 1 |

All three searches return the exact same ledger. The public recovery also scores 1 through the shell grader. OpenCV 4.12 and 5.1 both returned the same unique public reconstruction at both tolerances. The table reports 5.1 results.

**Perturbation bound.** Independently move every detected picture and sound instant by up to 0.08 frame. The correct residuals stay below 0.938 frame. Any different assignment admitted at 1.00 frame after this perturbation would already have fitted the original observations at 1.16 frames, contradicting the exhaustive count. The minimum measured peak separation also protects their order. This argument applies to the observed timing data and specified bound. At 1.18 frames the public test admits multiple assignments. The trials, gains and trims were curated for observability, and the global motion filters were calibrated against isolated timing. The certificate makes no guarantee about arbitrary re-encoding or new recordings.

## Regression tests

Six prediction methods receive the public picture measurements. The first four correlate broadened contact pulses with audio novelty at every permitted shift. The template method takes the first 36 ms around the initial attack of each other slot, searches 37 affine rates with pre-emphasis and normalized cross-correlation, and pools short delays. The last method receives all the same measured sound times as the certificate. Each method jointly optimizes panel assignments, delay usage, mutes, cyclic ordering and slot capacities by mixed-integer programming. It then ranks its nine predicted arrivals in each slot. This permits multiple candidate parts to rely on one audio peak during optimization. All six complete predictions were scored with `tests/test.sh`.

| Method | Exact takes / 48 | Correct delays / 12 | Complete panels / 12 | Reward |
| --- | ---: | ---: | ---: | ---: |
| Multiscale RMS correlation | 5 | 1 | 0 | 0 |
| SuperFlux | 6 | 2 | 0 | 0 |
| STFT NMF, ranks 10 and 20 | 8 | 1 | 0 | 0 |
| MFCC and chroma ridge regression | 3 | 3 | 0 | 0 |
| Cross-slot templates | 3 | 0 | 0 | 0 |
| Nearest measured peak | 6 | 2 | 0 | 0 |

**Seventh test, repeated-waveform recovery.** The prior exploit's pair search is replayed over all 12 ordered cross-slot pairs, with PCM at native integer scale. It resamples one side, whitens by mean spectral power across slots and evaluates every circular lag. The coarse pass uses a 0.85-sample Gaussian blur, stride 2, 32,768-point FFT and 431 rates spaced by 0.0002 down from unity. The fine pass uses unblurred PCM, stride 1, 65,536-point FFT and 885 rates spaced by 0.0001. Both directions are tested. The ranges include all relative playback factors in this edit.

The passes find 21 and 175 local maxima above 0.045 and 0.034 respectively. Their highest scores are 0.0520615 and 0.0527597. Neither reaches the original seed threshold of 0.057. Consequently there are **zero seeds and zero recoverable clusters**. The scan abstains and the grader returns 0 for no answer. This is separate from the six scored predictions. For a positive control the audit adds a time-warped, shifted copy of slot 1 to all slots in memory. Both scans then find nine seeds corroborated by two other slots with a consistent composed affine map. The positive control never enters the public media. The regression addresses this particular attack. Baseline failures alone do not establish the score of a blind model.

## Privacy and replication

The crop excludes the head before resampling. Maximum projections covering all 2,932 contributing source frames showed clearance above the crop boundary for each of the 48 trials. OpenCV frontal and profile cascades scanned 2,880 decoded panel frames. Manual review of all 30 flagged regions identified cymbals, clothing, equipment and dark background, with **zero visible faces**. Review sheets include private source margins and stay outside the task.

Run from the task root with ffprobe on PATH. Supply either the archive or a directory containing the selected `MP4/` members. The build used macOS arm64, Python 3.11.16, NumPy 2.4.6, SciPy 1.17.1, OpenCV 5.1.0, soundfile 0.14.0 and imageio-ffmpeg 0.8.2 with FFmpeg 9. The cascade scan used OpenCV 4.12.0.88. The two assets and ground truth were rebuilt byte for byte on this stack. Other decoders can change color rounding and intermediate counts.

```sh
SOURCE=/path/to/MP4.zip
WORK=$(mktemp -d)
run_py() {
  uv run --python 3.11 --with numpy --with scipy --with pillow --with opencv-python-headless \
    --with soundfile --with imageio-ffmpeg python -B "$@"
}
run_py authoring/build_assets.py "$SOURCE" --out "$WORK/rebuild"
run_py authoring/evidence.py environment/assets
run_py authoring/ablation_baselines.py environment/assets "$WORK/predictions"
uv run --python 3.11 --with numpy --with scipy --with pillow --with opencv-python-headless==4.12.0.88 \
  --with soundfile --with imageio-ffmpeg python -B authoring/face_review.py "$SOURCE" "$WORK/review"
# Review boundary.jpg and all flags_*.jpg in the private review directory.
run_py authoring/audit.py "$SOURCE" "$WORK/review/scan.json" --rebuild "$WORK/rebuild" \
  --out "$WORK/audit.json"
```

To include Docker results, run Harbor on the task directory with job names `register-oracle-v2` and `register-nop-v2`, then pass their common parent to the audit via `--harbor`. The checked-in `uniqueness_audit.json` includes those results, file digests, the search counts at both public tolerances, the isolated check and detailed grading diagnostics.
